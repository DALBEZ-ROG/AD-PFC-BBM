import csv
import hashlib
import subprocess
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SERVICIO = RAIZ / "src" / "solicitudes-api"
VERSION = SERVICIO / "app" / "version.py"
DATOS = RAIZ / "data"
ARCHIVO = DATOS / "b1_multietapa.csv"
RED = "pfc-bbm_backend"
REPETICIONES = 3
VARIANTES = [("una-etapa", "Dockerfile.una-etapa"), ("multietapa", "Dockerfile")]


def docker(*args):
    resultado = subprocess.run(["docker", *args], cwd=RAIZ, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", check=True)
    return resultado.stdout.strip()


def medir(*args):
    inicio = time.perf_counter()
    docker(*args)
    return round(time.perf_counter() - inicio, 2)


def leer_env():
    valores = {}
    for linea in (RAIZ / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.startswith("#"):
            clave, valor = linea.split("=", 1)
            valores[clave.strip()] = valor.strip()
    return valores


def arranque(imagen, env):
    inicio = time.perf_counter()
    id = docker("run", "-d", "--network", RED,
                "-e", "BD_HOST=bd-solicitudes", "-e", f"BD_NOMBRE={env['POSTGRES_DB']}",
                "-e", f"BD_USUARIO={env['POSTGRES_USER']}", "-e", f"BD_CLAVE={env['POSTGRES_PASSWORD']}",
                "-e", f"JWT_SECRETO={env['JWT_SECRETO']}", imagen)
    try:
        while time.perf_counter() - inicio < 120:
            if docker("inspect", "-f", "{{.State.Health.Status}}", id) == "healthy":
                return round(time.perf_counter() - inicio, 2)
            time.sleep(0.2)
        return None
    finally:
        docker("rm", "-f", id)


def actualizar_sumas():
    lineas = []
    for archivo in sorted(DATOS.glob("*.csv")):
        lineas.append(f"{hashlib.sha256(archivo.read_bytes()).hexdigest()}  {archivo.name}\n")
    (DATOS / "SHA256SUMS").write_text("".join(lineas), encoding="utf-8", newline="\n")


def main():
    DATOS.mkdir(exist_ok=True)
    env = leer_env()
    docker("compose", "up", "-d", "--wait", "bd-solicitudes")
    original = VERSION.read_text(encoding="utf-8")
    filas = []
    try:
        for rep in range(1, REPETICIONES + 1):
            for variante, dockerfile in VARIANTES:
                imagen = f"pfc-bbm/b1-{variante}:{rep}"
                print(f"Repetición {rep}, {variante}: construcción sin caché")
                sin_cache = medir("build", "--no-cache", "-f", str(SERVICIO / dockerfile), "-t", imagen, str(SERVICIO))
                VERSION.write_text(f'VERSION = "1.0.{rep}-b1"\n', encoding="utf-8")
                print(f"Repetición {rep}, {variante}: construcción con caché tras cambiar una línea")
                con_cache = medir("build", "-f", str(SERVICIO / dockerfile), "-t", imagen, str(SERVICIO))
                VERSION.write_text(original, encoding="utf-8")
                tamano = int(docker("image", "inspect", "-f", "{{.Size}}", imagen)) / 1_000_000
                filas.append({
                    "variante": variante,
                    "repeticion": rep,
                    "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                    "tamano_mb": round(tamano, 1),
                    "construccion_sin_cache_s": sin_cache,
                    "construccion_con_cache_s": con_cache,
                    "arranque_hasta_healthy_s": arranque(imagen, env),
                })
                print(filas[-1])
    finally:
        VERSION.write_text(original, encoding="utf-8")
    with ARCHIVO.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    actualizar_sumas()
    print(f"Guardado en {ARCHIVO}")


if __name__ == "__main__":
    main()
