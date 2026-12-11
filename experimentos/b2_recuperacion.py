"""
Experimento B2 de GA-PE-U2: recuperación ante fallos del servicio de solicitudes.

Responsable: Erwin Daniel Bueno Troya.

Objetivo: comprobar qué ve el cliente cuando se cae la base de datos y cuánto tarda
Docker en levantar el microservicio cuando su proceso muere.

Hipótesis, escritas antes de correr el experimento:
- H2a. Con la base detenida, el API responde un error 500 con el código ERROR_INTERNO en
  menos de 5 s, en lugar de quedarse colgado. El HEALTHCHECK pregunta a /salud cada 10 s y
  marca el contenedor después de 3 fallos, así que esperamos verlo unhealthy en menos de 40 s.
- H2b. Cuando muere el proceso del servicio, la política restart: unless-stopped lo vuelve
  a levantar y queda healthy otra vez en menos de 15 s en promedio.

Procedimiento: 5 repeticiones. En cada una se detiene bd-solicitudes, se registra la respuesta
del API y el tiempo hasta unhealthy, se levanta de nuevo la base y luego se mata el proceso 1
del contenedor solicitudes para medir el tiempo hasta healthy.

Uso (con el sistema levantado):  python experimentos/b2_recuperacion.py
Salida: data/b2_recuperacion.csv y data/SHA256SUMS. El CSV no se edita a mano.
"""
import csv
import hashlib
import json
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
ARCHIVO = DATOS / "b2_recuperacion.csv"
URL = "http://localhost:8080/api/v1/solicitudes?periodo=SPA-2026-2027"
REPETICIONES = 5


def docker(*args):
    return subprocess.run(["docker", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()


def contenedor():
    return docker("compose", "ps", "-q", "solicitudes").splitlines()[0]


def salud(id):
    return docker("inspect", "-f", "{{.State.Status}} {{.State.Health.Status}} {{.RestartCount}}", id).split()


def pedir(token):
    inicio = time.perf_counter()
    req = urllib.request.Request(URL, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, {}, time.perf_counter() - inicio
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), time.perf_counter() - inicio
    except Exception as e:
        return 0, {"codigo": type(e).__name__, "mensaje": str(e)}, time.perf_counter() - inicio


def esperar(condicion, limite=120):
    inicio = time.perf_counter()
    while time.perf_counter() - inicio < limite:
        if condicion():
            return round(time.perf_counter() - inicio, 2)
        time.sleep(0.25)
    return None


def actualizar_sumas():
    lineas = []
    for archivo in sorted(DATOS.glob("*.csv")):
        lineas.append(f"{hashlib.sha256(archivo.read_bytes()).hexdigest()}  {archivo.name}\n")
    (DATOS / "SHA256SUMS").write_text("".join(lineas), encoding="utf-8", newline="\n")


def main():
    DATOS.mkdir(exist_ok=True)
    token = docker("compose", "exec", "-T", "solicitudes", "python", "-m", "app.token", "--rol", "COORDINADOR",
                   "--correo", "coordinacion@uteq.edu.ec", "--nombre", "Coordinación")
    filas = []
    for rep in range(1, REPETICIONES + 1):
        id = contenedor()
        print(f"Repetición {rep}: se detiene la base de datos")
        docker("compose", "stop", "bd-solicitudes")
        estado_http, cuerpo, latencia = pedir(token)
        hasta_unhealthy = esperar(lambda: salud(id)[1] == "unhealthy")
        salud_con_base_caida = salud(id)[1]
        docker("compose", "start", "bd-solicitudes")
        api_vuelve = esperar(lambda: pedir(token)[0] == 200)
        esperar(lambda: salud(id)[1] == "healthy")

        print(f"Repetición {rep}: se detiene el microservicio")
        reinicios_antes = int(salud(id)[2])
        docker("exec", id, "python", "-c", "import os, signal; os.kill(1, signal.SIGTERM)")
        caida = time.perf_counter()
        esperar(lambda: salud(id)[0] != "running" or int(salud(id)[2]) > reinicios_antes, limite=30)
        esperar(lambda: salud(id)[0] == "running" and salud(id)[1] == "healthy"
                                and int(salud(id)[2]) > reinicios_antes)
        total = round(time.perf_counter() - caida, 2)

        filas.append({
            "repeticion": rep,
            "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
            "api_estado_http": estado_http,
            "api_codigo": cuerpo.get("codigo", ""),
            "api_mensaje": cuerpo.get("mensaje", ""),
            "api_latencia_s": round(latencia, 3),
            "segundos_hasta_unhealthy": hasta_unhealthy,
            "salud_con_base_caida": salud_con_base_caida,
            "segundos_api_vuelve": api_vuelve,
            "segundos_reinicio_hasta_healthy": total,
            "reinicios_docker": int(salud(id)[2]),
        })
        print(filas[-1])
        time.sleep(5)

    with ARCHIVO.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    actualizar_sumas()
    print(f"Guardado en {ARCHIVO}")


if __name__ == "__main__":
    main()
