import csv
import hashlib
import json
import re
import subprocess
import time
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
ARCHIVO = DATOS / "b3_escalado.csv"
IMAGEN_AB = "httpd:2.4.72-alpine3.25"
RED = "pfc-bbm_frontend"
RUTA = "/api/v1/solicitudes?periodo=SPA-2026-2027&tamano=20"
SOLICITUDES = 1000
CONCURRENCIA = 20
REPETICIONES = 3
REPLICAS = [1, 3]


def docker(*args):
    return subprocess.run(["docker", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()


def token(*args):
    return docker("compose", "exec", "-T", "solicitudes", "python", "-m", "app.token", *args)


def sembrar(estudiante, coordinador):
    req = urllib.request.Request("http://localhost:8080" + RUTA,
                                 headers={"Authorization": f"Bearer {coordinador}"})
    with urllib.request.urlopen(req) as r:
        total = json.loads(r.read())["totalElementos"]
    for n in range(total, 20):
        cuerpo = json.dumps({"periodo": "SPA-2026-2027", "titulo": f"Trabajo de titulación de prueba número {n + 1}",
                             "tutorCorreo": "candrade@uteq.edu.ec"}).encode()
        req = urllib.request.Request("http://localhost:8080/api/v1/solicitudes", data=cuerpo, method="POST",
                                     headers={"Authorization": f"Bearer {estudiante}",
                                              "Content-Type": "application/json"})
        urllib.request.urlopen(req).read()


def escalar(replicas):
    docker("compose", "up", "-d", "--scale", f"solicitudes={replicas}", "--no-recreate")
    inicio = time.time()
    while time.time() - inicio < 180:
        ids = docker("compose", "ps", "-q", "solicitudes").splitlines()
        estados = [docker("inspect", "-f", "{{.State.Health.Status}}", i) for i in ids]
        if len(ids) == replicas and all(e == "healthy" for e in estados):
            break
        time.sleep(1)
    docker("compose", "restart", "gateway")
    time.sleep(3)


def carga(token_coordinador, solicitudes):
    salida = docker("run", "--rm", "--network", RED, IMAGEN_AB, "ab", "-l", "-n", str(solicitudes),
                    "-c", str(CONCURRENCIA), "-H", f"Authorization: Bearer {token_coordinador}",
                    f"http://gateway{RUTA}")
    return salida


def leer(patron, texto, defecto=None):
    m = re.search(patron, texto)
    return float(m.group(1)) if m else defecto


def actualizar_sumas():
    lineas = []
    for archivo in sorted(DATOS.glob("*.csv")):
        lineas.append(f"{hashlib.sha256(archivo.read_bytes()).hexdigest()}  {archivo.name}\n")
    (DATOS / "SHA256SUMS").write_text("".join(lineas), encoding="utf-8", newline="\n")


def main():
    DATOS.mkdir(exist_ok=True)
    estudiante = token()
    coordinador = token("--rol", "COORDINADOR", "--correo", "coordinacion@uteq.edu.ec", "--nombre", "Coordinación")
    sembrar(estudiante, coordinador)
    filas = []
    for replicas in REPLICAS:
        print(f"Escalando a {replicas} réplica(s)")
        escalar(replicas)
        carga(coordinador, 100)
        for rep in range(1, REPETICIONES + 1):
            texto = carga(coordinador, SOLICITUDES)
            completas = leer(r"Complete requests:\s+(\d+)", texto, 0)
            fallidas = leer(r"Failed requests:\s+(\d+)", texto, 0)
            no_2xx = leer(r"Non-2xx responses:\s+(\d+)", texto, 0)
            filas.append({
                "replicas": replicas,
                "repeticion": rep,
                "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                "solicitudes": SOLICITUDES,
                "concurrencia": CONCURRENCIA,
                "latencia_media_ms": leer(r"Time per request:\s+([\d.]+) \[ms\] \(mean\)", texto),
                "p95_ms": leer(r"\n\s+95%\s+(\d+)", texto),
                "solicitudes_por_segundo": leer(r"Requests per second:\s+([\d.]+)", texto),
                "errores_pct": round(100 * (fallidas + no_2xx) / max(completas, 1), 2),
            })
            print(filas[-1])
            time.sleep(5)
    escalar(1)
    with ARCHIVO.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    actualizar_sumas()
    print(f"Guardado en {ARCHIVO}")


if __name__ == "__main__":
    main()
