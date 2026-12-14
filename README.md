# Sistema de gestión de documentos de pre-sustentaciones de trabajos de titulación

Proyecto Fin de Curso (PFC) de Aplicaciones Distribuidas (ISR-701) · Universidad Técnica Estatal de Quevedo ·
Séptimo nivel, paralelo B · SPA 2026–2027 · Docente: Gleiston Cicerón Guerrero Ulloa, PhD

Este repositorio se usa en las cuatro entregas del PFC: E1 (definición, requisitos y arquitectura base),
E2 (microservicios, API y contenedores), E3 (base de datos distribuida y procesamiento) y E4 (sistema final
y defensa).

## Equipo BBM (desde FORM-TL-02)

Desde la semana 5 el PFC lo continúa el equipo BBM, con el proyecto que Dariem Benites trabajó en E1.
Este repositorio es una copia de [reyshadow0/isr701-pfc](https://github.com/reyshadow0/isr701-pfc) con todo
su historial, así que los commits de E1 siguen a nombre de sus autores.

| Integrante | GitHub | Qué hizo en GA-PE-U2 |
|---|---|---|
| Benites Pérez Dariem Alberto | [@DALBEZ-ROG](https://github.com/DALBEZ-ROG) | Microservicio, Dockerfile, docker-compose, experimento B1 e informe |
| Bueno Troya Erwin Daniel | [@Troyano2004](https://github.com/Troyano2004) | Colección de Postman, experimento B2 y sus resultados y discusión en el informe |
| Mendoza Villarroel Elian Jossue | [@Elianmen123](https://github.com/Elianmen123) | Gateway Nginx, experimento B3 y análisis de datos |

## GA-PE-U2: el servicio de Solicitudes en contenedores

[Video de demostración de GA-PE-U2](https://youtu.be/-n_YaDPGNVw)

El servicio de Solicitudes y documentos corre en Python 3.12 con FastAPI y guarda sus datos en PostgreSQL 17.
Sigue el contrato de la FORM-TL-03 ([`docs/api/openapi.yaml`](docs/api/openapi.yaml)) y tiene cuatro rutas:

| Método y ruta | Qué hace | Quién puede |
|---|---|---|
| `POST /api/v1/solicitudes` | Registra una solicitud de pre-sustentación | Estudiante |
| `GET /api/v1/solicitudes` | Lista las solicitudes con paginación | Cada rol ve las suyas; el coordinador ve todas |
| `GET /api/v1/solicitudes/{id}` | Consulta una solicitud | El estudiante dueño, su tutor o el coordinador |
| `PUT /api/v1/solicitudes/{id}/reporte-urkund` | Registra o reemplaza el reporte de URKUND (PDF) | El docente tutor |

Todas piden un token JWT. Sin token responden 401. `GET /salud` no pide token: Docker la usa para saber
si el servicio está sano.

### Qué levanta el `docker-compose.yml`

| Contenedor | Imagen | Para qué |
|---|---|---|
| `gateway` | `nginx:1.31.11-alpine3.24`, con [`gateway/nginx.conf`](gateway/nginx.conf) | Recibe las peticiones en el puerto `PUERTO_API` (8080 por defecto) y las reparte entre las réplicas del servicio |
| `solicitudes` | `pfc-bbm/solicitudes-api:1.0`, construida con [`src/solicitudes-api/Dockerfile`](src/solicitudes-api/Dockerfile) | El microservicio. No publica puertos: se llega a él por el gateway |
| `bd-solicitudes` | `postgres:17.12-alpine3.25` | La base del servicio. Sus datos quedan en el volumen `datos-solicitudes` |
| `portainer` | `portainer/portainer-ce:2.45.5` | Panel para ver los contenedores, en https://localhost:9443 |

El gateway y el servicio están en la red `frontend`, y el servicio y la base en la red `backend`.
Portainer está en la red `monitoreo`. El servicio arranca cuando la base ya responde y el gateway cuando
el servicio ya responde (`depends_on` con `service_healthy`). Todos se reinician solos si se caen
(`restart: unless-stopped`).

Para correr tres réplicas del servicio:

```powershell
docker compose up -d --scale solicitudes=3
docker compose restart gateway
```

Hay que reiniciar el gateway porque Nginx busca las réplicas solo cuando arranca.

### Requisitos

- Docker Desktop con Docker Compose v2 (probado con Docker Engine 29.10.1 y Compose 5.8.1).
- Git.
- Python 3.10 o más nuevo, para los scripts de los experimentos y del análisis. Los tres experimentos
  usan solo la biblioteca estándar. El análisis necesita `pandas` y `matplotlib`, que se instalan con
  `pip install -r analysis/requirements.txt`. En Windows, si `python` abre la Microsoft Store, usa `py`.
- Los puertos 8080 y 9443 libres. Si están ocupados, cámbialos en el `.env`.

### Levantar el sistema desde cero

En PowerShell:

```powershell
git clone https://github.com/DALBEZ-ROG/AD-PFC-BBM.git
cd AD-PFC-BBM
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
```

Antes de levantarlo, abre `.env` y cambia `POSTGRES_PASSWORD` y `JWT_SECRETO` por valores tuyos.
El `.env` no se sube al repositorio, porque está en `.gitignore`.

Al rato, `docker compose ps` muestra `bd-solicitudes` y `solicitudes` como `(healthy)`. Para revisarlo
a través del gateway:

```powershell
curl.exe http://localhost:8080/salud
```

Para apagar todo sin perder los datos, usa `docker compose down`. Con `docker compose down -v` también se
borran los volúmenes y la base vuelve a empezar vacía.

### Sacar los tokens de prueba

El servicio trae un comando que firma un token con el `JWT_SECRETO` del `.env`. La base ya tiene cargados
el período `SPA-2026-2027` y los docentes `candrade@uteq.edu.ec` y `mparedes@uteq.edu.ec`.

```powershell
docker compose exec solicitudes python -m app.token
docker compose exec solicitudes python -m app.token --rol DOCENTE --correo candrade@uteq.edu.ec --nombre "Carlos Andrade Ruiz"
docker compose exec solicitudes python -m app.token --rol COORDINADOR --correo coordinacion@uteq.edu.ec --nombre "Coordinacion"
```

El primero es de una estudiante, el segundo del docente tutor y el tercero del coordinador. Duran 8 horas.

### Probar con Postman

1. En Postman, usa **Import** con
   [`docs/api/solicitudes.postman_collection.json`](docs/api/solicitudes.postman_collection.json) y
   [`docs/api/pfc-bbm-local.postman_environment.json`](docs/api/pfc-bbm-local.postman_environment.json).
2. Elige el entorno «PFC BBM local» y pega los tres tokens en `tokenEstudiante`, `tokenDocente` y
   `tokenCoordinador`.
3. Abre la colección y dale a **Run**. Son 5 peticiones con 18 pruebas, entre ellas una sin token que
   debe dar 401. La petición del reporte de URKUND sube el archivo
   [`docs/api/urkund-ejemplo.pdf`](docs/api/urkund-ejemplo.pdf). Postman solo lee archivos que estén
   dentro de su carpeta de trabajo: si esa petición responde 400 `REPORTE_INVALIDO`, pon `docs/api` como
   carpeta de trabajo en **Settings > General > Working directory** y vuelve a elegir el PDF en la
   pestaña **Body**.

### Repetir los experimentos

Cada script deja su CSV en `data/` y vuelve a calcular `data/SHA256SUMS`. Los CSV no se editan a mano.
Para comprobar que no cambiaron, en Git Bash: `cd data && sha256sum -c SHA256SUMS`.

| Experimento | Comando, desde la raíz y con el sistema levantado | Qué mide | Tarda |
|---|---|---|---|
| B1: una etapa contra multietapa | `python experimentos/b1_multietapa.py` | Tamaño de la imagen, construcción sin caché, construcción con caché después de cambiar una línea y tiempo hasta `healthy`. 3 repeticiones | Unos 3 min |
| B2: recuperación ante fallos | `python experimentos/b2_recuperacion.py` | Qué responde el API con la base caída, cuánto tarda en verse `unhealthy` y cuánto tarda Docker en levantar el servicio cuando su proceso muere. 5 repeticiones | Unos 5 min |
| B3: una réplica contra tres | `python experimentos/b3_escalado.py` | Latencia media, percentil 95, peticiones por segundo y % de errores con 1000 peticiones y 20 clientes a la vez, contra el gateway. 3 repeticiones con 1 réplica y 3 con 3 réplicas | Unos 3 min |

En Windows puedes cambiar `python` por `py` en los tres comandos.

Las tablas de `docs/ga-pe-u2/tablas/` y los gráficos de `analysis/graficos/` salen de los CSV de `data/`.
Para generarlos otra vez:

```powershell
pip install -r analysis/requirements.txt
python analysis/analizar.py
```

B1 construye sus imágenes con los nombres `pfc-bbm/b1-una-etapa` y `pfc-bbm/b1-multietapa`, y cambia una
línea de `src/solicitudes-api/app/version.py` que deja como estaba al terminar. B2 detiene la base y
reinicia el servicio, así que no lo corras mientras pruebas con Postman. B3 usa ApacheBench desde la imagen
`httpd:2.4.72-alpine3.25`, deja 20 solicitudes de prueba en la base y al terminar vuelve a dejar una sola
réplica.

### Evidencias de GA-PE-U2

| Ruta | Contenido |
|---|---|
| [`data/`](data/) | CSV de cada experimento, `SHA256SUMS` y el entorno de cada máquina donde se midió |
| [`evidencias/capturas/ga-pe-u2/`](evidencias/capturas/ga-pe-u2/) | Capturas con usuario, máquina, fecha y hora, tomadas en el equipo de cada integrante |
| [`BITACORA.md`](BITACORA.md) | Las sesiones de trabajo, con las hipótesis de B1 y B2 |
| [`docs/ga-pe-u2/main.pdf`](docs/ga-pe-u2/main.pdf) | Informe de la práctica |
| [`docs/ga-pe-u2/caratula/`](docs/ga-pe-u2/caratula/) | Carátula para el SGA. Se compila con una pasada de `pdflatex caratula.tex` |

### Compilar el informe de GA-PE-U2

- **Compilador:** `pdflatex`, con `biber` para la bibliografía (`biblatex` con estilo `ieee`).
- **Archivo principal:** `docs/ga-pe-u2/main.tex`. Cada sección está en `docs/ga-pe-u2/secciones/` y las
  referencias en `docs/ga-pe-u2/referencias.bib`.
- **Probado con:** MiKTeX 26.5 en Windows.

```bash
cd docs/ga-pe-u2
pdflatex main.tex
biber main
pdflatex main.tex
pdflatex main.tex
```

El informe toma el Dockerfile y el `docker-compose.yml` directamente de sus carpetas, las capturas de
`evidencias/capturas/ga-pe-u2/` y las tablas de `docs/ga-pe-u2/tablas/`, que genera
`analysis/analizar.py`. Usa los mismos paquetes del documento de E1 (ver [Dependencias](#dependencias)),
más `xltabular`, `float`, `tikz` y `xurl`.

## Entregas anteriores del equipo BBM

### FORM-TL-02: diseño de la arquitectura de microservicios

| Archivo | Contenido |
|---|---|
| [`docs/diagramas/c4-nivel3-componentes.drawio`](docs/diagramas/c4-nivel3-componentes.drawio) | Diagrama C4 nivel 3 editable |
| [`docs/diagramas/c4-nivel3-componentes.pdf`](docs/diagramas/c4-nivel3-componentes.pdf) y [`.png`](docs/diagramas/c4-nivel3-componentes.png) | Su exportación |
| [`docs/form-tl-02/main.pdf`](docs/form-tl-02/main.pdf) | Documento con la tabla de servicios, los canales y la retroalimentación |
| [`docs/adr/`](docs/adr/) | ADR-003 (limitación de solicitudes) y ADR-004 (tabla de salida de eventos) |
| [`evidencias/fotos/`](evidencias/fotos/) | Foto del bosquejo a mano del nivel 3 |

Para compilarlo, dentro de `docs/form-tl-02/`:

```bash
cd docs/form-tl-02
pdflatex main.tex
biber main
pdflatex main.tex
pdflatex main.tex
```

Usa los mismos paquetes del documento de E1 (ver [Dependencias](#dependencias)), más `pdflscape`,
`xltabular` y `xurl`. La carátula del SGA está en `docs/form-tl-02/caratula/` y se compila con una sola
pasada de `pdflatex caratula.tex`.

### FORM-TL-03: contrato OpenAPI del servicio Solicitudes y documentos

| Archivo | Contenido |
|---|---|
| [`docs/api/openapi.yaml`](docs/api/openapi.yaml) | Contrato OpenAPI 3.0.3 con 6 endpoints, JWT y un formato único de errores |
| [`docs/api/solicitudes.postman_collection.json`](docs/api/solicitudes.postman_collection.json) | Colección de Postman. La versión de la TL-03, con los 6 endpoints y sus ejemplos, está en el commit [`cae294c`](https://github.com/DALBEZ-ROG/AD-PFC-BBM/commit/cae294c); en GA-PE-U2 se reemplazó por la de 5 peticiones con 18 pruebas |
| [`docs/api/pfc-bbm-local.postman_environment.json`](docs/api/pfc-bbm-local.postman_environment.json) | Entorno de Postman. En la TL-03 tenía `baseUrl` y `token` (commit [`c624823`](https://github.com/DALBEZ-ROG/AD-PFC-BBM/commit/c624823)); en GA-PE-U2 pasó a tener un token por rol |
| [`docs/form-tl-03/main.pdf`](docs/form-tl-03/main.pdf) | Documento con las decisiones de diseño, la tabla de endpoints, los aportes y la declaración de IA |
| [`docs/figuras/Captura-Evidencia.png`](docs/figuras/Captura-Evidencia.png) | Contrato validado en Swagger Editor, con fecha y hora |
| [`evidencias/capturas/postman/`](evidencias/capturas/postman/) | Capturas de la importación y la exportación en Postman |

Para ver el contrato, pega `docs/api/openapi.yaml` en https://editor.swagger.io. Cómo usar la colección
actual está en [Probar con Postman](#probar-con-postman).

El documento se compila dentro de `docs/form-tl-03/` con dos pasadas de `pdflatex main.tex` (no tiene
bibliografía). La carátula del SGA está en `docs/form-tl-03/caratula/` y se compila con una pasada de
`pdflatex caratula.tex`.

## Integrantes y roles en E1 (equipo BCCP)

| Integrante | Rol | GitHub |
|---|---|---|
| Benites Pérez Dariem Alberto | Arquitecto | [@DALBEZ-ROG](https://github.com/DALBEZ-ROG) |
| Castro Coello Mario Sebastián | Líder de Desarrollo | [@reyshadow0](https://github.com/reyshadow0) |
| Cedeño Intriago Jilmar Jesús | Responsable de Calidad | [@jcedenoi4](https://github.com/jcedenoi4) |
| Pozo Castillo Steven Fernando | Responsable de Documentación | [@Redsito1215](https://github.com/Redsito1215) |

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `src/solicitudes-api/` | Servicio Solicitudes de GA-PE-U2: código en `app/`, esquema en `sql/`, los dos Dockerfile y `.dockerignore` |
| `docker-compose.yml` y `.env.example` | Despliegue de GA-PE-U2 y las variables que hay que poner en `.env` |
| `gateway/` | Configuración de Nginx, el gateway de GA-PE-U2 |
| `experimentos/` | Scripts de los experimentos de GA-PE-U2 |
| `data/` | Datos medidos en GA-PE-U2, con sus hashes |
| `analysis/` | Script que genera las tablas y los gráficos de GA-PE-U2, y los gráficos generados |
| `docs/ga-pe-u2/` | Informe de GA-PE-U2: `main.tex`, secciones, tablas, referencias, PDF y carátula |
| `evidencias/capturas/ga-pe-u2/` | Capturas de GA-PE-U2 tomadas en la computadora de cada integrante |
| `docs/api/` | Contrato OpenAPI y colección de Postman |
| `src/proto/` | Contrato gRPC (`solicitudes.proto`) del esqueleto de E1 y el código generado a partir de él |
| `src/solicitudes/` | Servicio Solicitudes del esqueleto de E1 (servidor gRPC) |
| `src/evaluacion/` | Servicio Evaluación del esqueleto de E1 (consulta a Solicitudes por gRPC) |
| `requirements.txt` | Paquetes de Python del esqueleto de E1, con versión fija |
| `docs/main.tex` | Archivo principal del documento |
| `docs/secciones/` | Una sección del documento por archivo |
| `docs/referencias.bib` | Referencias (BibLaTeX, estilo IEEE) |
| `docs/figuras/` | Figuras del documento |
| `docs/diagramas/` | Diagramas C4 editables y sus exportaciones |
| `docs/adr/` | Registros de decisiones de arquitectura (ADR) |
| `docs/main.pdf` | Documento compilado |
| `evidencias/` | Levantamiento de información, fotografías de las sesiones y capturas del esqueleto |
| `BITACORA.md` | Bitácora de las sesiones de trabajo del equipo |

## Esqueleto gRPC de E1 (equipo BCCP)

Esta parte es de E1 y se deja como historial. Para levantar el servicio actual, ve a
[GA-PE-U2](#ga-pe-u2-el-servicio-de-solicitudes-en-contenedores).

El esqueleto de E1 tiene dos servicios que se hablan por gRPC, como decide el ADR-002.
Evaluación y actas le pregunta a Solicitudes y documentos por una solicitud, y Solicitudes responde con
datos fijos. Todavía no hay base de datos, inicio de sesión ni reglas del trámite: eso llega en E2.

### Requisitos

- Python 3.13 (se probó con 3.13.15). Revisa tu versión con `py --version` en Windows o
  `python3 --version` en Linux y macOS.
- Git, para clonar el repositorio.
- El puerto 50051 libre en tu máquina.

No hace falta generar el código de gRPC: los archivos `src/proto/solicitudes_pb2.py` y
`src/proto/solicitudes_pb2_grpc.py` ya vienen en el repositorio.

### 1. Clonar e instalar (una sola vez)

En PowerShell (Windows):

```powershell
git clone https://github.com/reyshadow0/isr701-pfc.git
cd isr701-pfc
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell no deja ejecutar `Activate.ps1`, corre primero
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (solo afecta a esa ventana) y vuelve a
activar el entorno.

En Linux o macOS cambian dos líneas:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 2. Arrancar Solicitudes (terminal 1)

Todos los comandos se ejecutan desde la raíz del repositorio, con el entorno activado.

```powershell
python -m src.solicitudes.servidor
```

Si funcionó, se ve esto y la terminal se queda esperando:

```text
[Solicitudes] Servidor gRPC escuchando en 127.0.0.1:50051
[Solicitudes] Ctrl+C para detenerlo
```

### 3. Arrancar Evaluación (terminal 2)

Abre otra terminal, entra a la carpeta del repositorio, activa el entorno (`.\.venv\Scripts\Activate.ps1`) y
ejecuta:

```powershell
python -m src.evaluacion.servicio
```

Evaluación hace la consulta, muestra la respuesta y termina:

```text
[Evaluación] Consultando la solicitud SOL-2026-001 en 127.0.0.1:50051
[Evaluación] Respuesta de Solicitudes:
  Solicitud:          SOL-2026-001
  Estado:             ENVIADA
  Informe cargado:    sí
  Reporte de URKUND:  sí
  Coincidencia:       4.5 %
```

Al mismo tiempo, en la terminal 1 aparece la consulta recibida, con la hora:

```text
[Solicitudes 20:35:40] Consulta recibida: SOL-2026-001
```

Para consultar otra solicitud: `python -m src.evaluacion.servicio --solicitud SOL-2026-002`.

### 4. Qué pasa si Solicitudes está apagado

Detén Solicitudes con Ctrl+C y vuelve a ejecutar Evaluación. Como no hay un dato confirmado, Evaluación no
sigue y termina con código 1:

```text
[Evaluación] Solicitudes no respondió: UNAVAILABLE
```

### Si cambias el contrato

Después de editar `src/proto/solicitudes.proto`, vuelve a generar el código desde la raíz del repositorio y
sube los archivos generados junto con el `.proto`:

```powershell
python -m grpc_tools.protoc -I . --python_out=. --grpc_python_out=. src/proto/solicitudes.proto
```

[Video de demostración de E1 (equipo BCCP)](https://youtu.be/9z9n4sfSKrc)

## Compilación del documento de E1

- **Compilador:** `pdflatex`
- **Bibliografía:** `biber` (paquete `biblatex` con estilo `ieee`)
- **Archivo principal:** `docs/main.tex`
- **Distribución usada:** MiKTeX 26.5 en Windows

Orden de comandos, ejecutados dentro de la carpeta `docs/`:

```bash
cd docs
pdflatex main.tex
biber main
pdflatex main.tex
pdflatex main.tex
```

El resultado es `docs/main.pdf`.

### Dependencias

Paquetes de LaTeX: `fontenc`, `inputenc`, `babel` (idioma `spanish`), `lmodern`, `microtype`,
`geometry`, `graphicx`, `booktabs`, `tabularx`, `longtable`, `float`, `xcolor`, `listings`, `csquotes`,
`biblatex` con `biblatex-ieee`, y `hyperref`. Además se necesita el programa `biber`.
MiKTeX instala automáticamente los paquetes que falten; en TeX Live vienen incluidos en el
esquema completo (`scheme-full`).
