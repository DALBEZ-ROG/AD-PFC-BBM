import math
from contextlib import asynccontextmanager
from datetime import datetime
from enum import Enum
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Path, Query, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import config
from .db import pool
from .errores import ErrorApi, registrar_manejadores
from .seguridad import usuario_actual
from .version import VERSION

PATRON_ID = r"^SOL-[0-9]{4}-[0-9]{3}$"
PATRON_CORREO = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


@asynccontextmanager
async def ciclo_de_vida(app):
    pool.open(wait=False)
    yield
    pool.close()


app = FastAPI(title="API de Solicitudes y documentos", version=VERSION, lifespan=ciclo_de_vida)
registrar_manejadores(app)

Usuario = Annotated[dict, Depends(usuario_actual)]
IdSolicitud = Annotated[str, Path(pattern=PATRON_ID)]


class EstadoSolicitud(str, Enum):
    BORRADOR = "BORRADOR"
    ENVIADA = "ENVIADA"
    EN_REVISION = "EN_REVISION"
    LISTA_PARA_PREDEFENSA = "LISTA_PARA_PREDEFENSA"
    PROGRAMADA = "PROGRAMADA"
    CON_OBSERVACIONES = "CON_OBSERVACIONES"
    APROBADA = "APROBADA"


class NuevaSolicitud(BaseModel):
    periodo: str = Field(min_length=1)
    titulo: str = Field(min_length=10, max_length=250)
    tutorCorreo: str = Field(pattern=PATRON_CORREO)


CONSULTA_SOLICITUD = """
    SELECT s.*, d.nombre AS tutor_nombre, r.porcentaje
    FROM solicitud s
    JOIN docente d ON d.correo = s.tutor_correo
    LEFT JOIN reporte_urkund r ON r.solicitud_id = s.id
"""


def fecha(valor):
    return valor.astimezone(config.ZONA_ECUADOR).isoformat(timespec="seconds")


def a_json(fila):
    porcentaje = fila["porcentaje"]
    return {
        "id": fila["id"],
        "periodo": fila["periodo"],
        "titulo": fila["titulo"],
        "estudiante": {"nombre": fila["estudiante_nombre"], "correo": fila["estudiante_correo"]},
        "tutor": {"nombre": fila["tutor_nombre"], "correo": fila["tutor_correo"]},
        "estado": fila["estado"],
        "informeCargado": fila["informe_cargado"],
        "reporteUrkundCargado": porcentaje is not None,
        "porcentajeUrkund": float(porcentaje) if porcentaje is not None else None,
        "fechaRegistro": fecha(fila["fecha_registro"]),
        "fechaActualizacion": fecha(fila["fecha_actualizacion"]),
    }


def buscar_solicitud(cur, id):
    cur.execute(CONSULTA_SOLICITUD + " WHERE s.id = %s", (id,))
    fila = cur.fetchone()
    if fila is None:
        raise ErrorApi(404, "SOLICITUD_NO_ENCONTRADA", f"No existe la solicitud {id}")
    return fila


@app.get("/salud", include_in_schema=False)
def salud():
    try:
        with pool.connection(timeout=2) as con:
            con.execute("SELECT 1")
        return {"estado": "ok"}
    except Exception:
        return JSONResponse(status_code=503, content={"estado": "sin base de datos"})


@app.post("/api/v1/solicitudes", status_code=201)
def registrar_solicitud(datos: NuevaSolicitud, usuario: Usuario):
    with pool.connection() as con, con.cursor() as cur:
        cur.execute("SELECT 1 FROM periodo WHERE codigo = %s", (datos.periodo,))
        if cur.fetchone() is None:
            raise ErrorApi(404, "PERIODO_NO_ENCONTRADO", f"No existe el período {datos.periodo}")
        cur.execute("SELECT 1 FROM docente WHERE correo = %s", (datos.tutorCorreo,))
        if cur.fetchone() is None:
            raise ErrorApi(
                404, "TUTOR_NO_ENCONTRADO", f"No existe un docente con el correo {datos.tutorCorreo}"
            )
        cur.execute("SELECT nextval('solicitud_numero') AS n")
        id = f"SOL-{datetime.now(config.ZONA_ECUADOR).year}-{cur.fetchone()['n']:03d}"
        cur.execute(
            """INSERT INTO solicitud (id, periodo, titulo, estudiante_nombre, estudiante_correo, tutor_correo)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (id, datos.periodo, datos.titulo, usuario["nombre"], usuario["correo"], datos.tutorCorreo),
        )
        fila = buscar_solicitud(cur, id)
    return JSONResponse(
        status_code=201, content=a_json(fila), headers={"Location": f"/api/v1/solicitudes/{id}"}
    )


@app.get("/api/v1/solicitudes")
def listar_solicitudes(
    usuario: Usuario,
    periodo: Annotated[str, Query()],
    estado: Annotated[EstadoSolicitud | None, Query()] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamano: Annotated[int, Query(ge=1, le=100)] = 20,
):
    filtros = ["s.periodo = %s"]
    valores = [periodo]
    if estado is not None:
        filtros.append("s.estado = %s")
        valores.append(estado.value)
    if usuario["rol"] == "ESTUDIANTE":
        filtros.append("s.estudiante_correo = %s")
        valores.append(usuario["correo"])
    elif usuario["rol"] != "COORDINADOR":
        filtros.append("s.tutor_correo = %s")
        valores.append(usuario["correo"])
    donde = " WHERE " + " AND ".join(filtros)

    with pool.connection() as con, con.cursor() as cur:
        cur.execute("SELECT 1 FROM periodo WHERE codigo = %s", (periodo,))
        if cur.fetchone() is None:
            raise ErrorApi(404, "PERIODO_NO_ENCONTRADO", f"No existe el período {periodo}")
        cur.execute("SELECT count(*) AS total FROM solicitud s" + donde, valores)
        total = cur.fetchone()["total"]
        cur.execute(
            CONSULTA_SOLICITUD + donde + " ORDER BY s.fecha_registro DESC, s.id LIMIT %s OFFSET %s",
            valores + [tamano, (pagina - 1) * tamano],
        )
        filas = cur.fetchall()
    return {
        "contenido": [a_json(f) for f in filas],
        "pagina": pagina,
        "tamano": tamano,
        "totalElementos": total,
        "totalPaginas": math.ceil(total / tamano),
    }


@app.get("/api/v1/solicitudes/{id}")
def consultar_solicitud(id: IdSolicitud, usuario: Usuario):
    with pool.connection() as con, con.cursor() as cur:
        fila = buscar_solicitud(cur, id)
    rol, correo = usuario["rol"], usuario["correo"]
    if rol == "ESTUDIANTE" and fila["estudiante_correo"] != correo:
        raise ErrorApi(403, "SIN_PERMISO", "No tiene permiso para ver esta solicitud")
    if rol == "DOCENTE" and fila["tutor_correo"] != correo:
        raise ErrorApi(403, "SIN_PERMISO", "No tiene permiso para ver esta solicitud")
    return a_json(fila)


@app.put("/api/v1/solicitudes/{id}/reporte-urkund")
def registrar_reporte_urkund(
    id: IdSolicitud,
    usuario: Usuario,
    porcentaje: Annotated[float, Form(ge=0, le=100)],
    reporte: Annotated[UploadFile, File()],
):
    with pool.connection() as con, con.cursor() as cur:
        fila = buscar_solicitud(cur, id)
        if usuario["rol"] != "DOCENTE" or fila["tutor_correo"] != usuario["correo"]:
            raise ErrorApi(
                403, "SIN_PERMISO", "Solo el director de esta solicitud puede registrar el reporte de URKUND"
            )
        contenido = reporte.file.read(config.MAX_BYTES_PDF + 1)
        if not contenido.startswith(b"%PDF") or len(contenido) > config.MAX_BYTES_PDF:
            raise ErrorApi(
                400, "REPORTE_INVALIDO", "El reporte de URKUND debe ser un PDF de hasta 20 MB",
                [{"campo": "reporte", "problema": "no es un PDF o pesa más de 20 MB"}],
            )
        cur.execute(
            """INSERT INTO reporte_urkund (solicitud_id, porcentaje, nombre_archivo, archivo, registrado_por)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (solicitud_id) DO UPDATE SET
                   porcentaje = EXCLUDED.porcentaje,
                   nombre_archivo = EXCLUDED.nombre_archivo,
                   archivo = EXCLUDED.archivo,
                   registrado_por = EXCLUDED.registrado_por,
                   fecha_registro = now()
               RETURNING porcentaje, nombre_archivo, registrado_por, fecha_registro""",
            (id, porcentaje, reporte.filename, contenido, usuario["correo"]),
        )
        guardado = cur.fetchone()
        cur.execute("UPDATE solicitud SET fecha_actualizacion = now() WHERE id = %s", (id,))
    return {
        "porcentaje": float(guardado["porcentaje"]),
        "superaUmbral": float(guardado["porcentaje"]) > config.UMBRAL_URKUND,
        "nombreArchivo": guardado["nombre_archivo"],
        "registradoPor": guardado["registrado_por"],
        "fechaRegistro": fecha(guardado["fecha_registro"]),
    }
