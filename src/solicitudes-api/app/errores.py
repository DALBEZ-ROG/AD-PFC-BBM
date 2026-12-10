from datetime import datetime

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import ZONA_ECUADOR


class ErrorApi(Exception):
    def __init__(self, estado, codigo, mensaje, detalles=None):
        self.estado = estado
        self.codigo = codigo
        self.mensaje = mensaje
        self.detalles = detalles or []


def respuesta_error(request, estado, codigo, mensaje, detalles=None):
    cuerpo = {
        "codigo": codigo,
        "mensaje": mensaje,
        "estado": estado,
        "ruta": request.url.path,
        "fecha": datetime.now(ZONA_ECUADOR).isoformat(timespec="seconds"),
        "detalles": detalles or [],
    }
    return JSONResponse(status_code=estado, content=cuerpo)


def traducir(error):
    tipo = error["type"]
    campo = str(error["loc"][-1])
    contexto = error.get("ctx", {})
    if tipo == "missing":
        return "es obligatorio"
    if tipo == "string_too_short":
        return f"debe tener al menos {contexto['min_length']} caracteres"
    if tipo == "string_too_long":
        return f"debe tener como máximo {contexto['max_length']} caracteres"
    if tipo == "string_pattern_mismatch":
        if campo == "id":
            return f"{error['input']} no cumple el formato SOL-AAAA-NNN"
        return "no es un correo válido"
    if tipo == "greater_than_equal":
        return f"debe ser mayor o igual que {contexto['ge']}"
    if tipo == "less_than_equal":
        return f"debe ser menor o igual que {contexto['le']}"
    if tipo in ("int_parsing", "int_type"):
        return "debe ser un número entero"
    if tipo in ("float_parsing", "float_type"):
        return "debe ser un número"
    if tipo == "enum":
        return "no es un estado válido"
    return error["msg"]


def codigo_validacion(request, errores):
    if any(e["loc"][0] == "path" for e in errores):
        return "ID_INVALIDO", "El identificador debe tener el formato SOL-AAAA-NNN"
    if request.url.path.endswith("/reporte-urkund"):
        return "REPORTE_INVALIDO", "El reporte de URKUND tiene datos incompletos o fuera de rango"
    if request.method == "POST":
        return "SOLICITUD_INVALIDA", "La solicitud tiene datos incompletos"
    return "PARAMETRO_INVALIDO", "Algún parámetro de la consulta no es válido"


def registrar_manejadores(app):
    @app.exception_handler(ErrorApi)
    async def error_api(request: Request, exc: ErrorApi):
        return respuesta_error(request, exc.estado, exc.codigo, exc.mensaje, exc.detalles)

    @app.exception_handler(StarletteHTTPException)
    async def error_http(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return respuesta_error(request, 404, "RUTA_NO_ENCONTRADA", "La ruta no existe")
        if exc.status_code == 405:
            return respuesta_error(request, 405, "METODO_NO_PERMITIDO", "La ruta no acepta ese método")
        return respuesta_error(request, exc.status_code, "ERROR_HTTP", str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def error_validacion(request: Request, exc: RequestValidationError):
        errores = exc.errors()
        codigo, mensaje = codigo_validacion(request, errores)
        detalles = [{"campo": str(e["loc"][-1]), "problema": traducir(e)} for e in errores]
        return respuesta_error(request, 400, codigo, mensaje, detalles)

    @app.exception_handler(OperationalError)
    @app.exception_handler(PoolTimeout)
    async def error_base(request: Request, exc: Exception):
        return respuesta_error(
            request, 500, "ERROR_INTERNO",
            "La base de datos no responde. Intente de nuevo en unos minutos",
        )

    @app.exception_handler(Exception)
    async def error_inesperado(request: Request, exc: Exception):
        return respuesta_error(
            request, 500, "ERROR_INTERNO",
            "Ocurrió un error inesperado. Intente de nuevo en unos minutos",
        )
