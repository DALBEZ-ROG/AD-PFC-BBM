import jwt
from fastapi import Request

from . import config
from .errores import ErrorApi


def usuario_actual(request: Request):
    cabecera = request.headers.get("Authorization", "")
    if not cabecera.startswith("Bearer "):
        raise ErrorApi(401, "NO_AUTENTICADO", "Inicie sesión para continuar")
    token = cabecera.removeprefix("Bearer ").strip()
    try:
        datos = jwt.decode(
            token,
            config.JWT_SECRETO,
            algorithms=[config.JWT_ALGORITMO],
            options={"require": ["sub", "rol", "exp"]},
        )
    except jwt.ExpiredSignatureError:
        raise ErrorApi(401, "NO_AUTENTICADO", "La sesión venció. Inicie sesión otra vez")
    except jwt.InvalidTokenError:
        raise ErrorApi(401, "NO_AUTENTICADO", "Inicie sesión para continuar")
    return {
        "correo": datos["sub"],
        "nombre": datos.get("nombre", datos["sub"]),
        "rol": datos["rol"],
    }
