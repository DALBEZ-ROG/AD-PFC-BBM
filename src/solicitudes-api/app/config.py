import os
from datetime import timedelta, timezone

BD_HOST = os.environ["BD_HOST"]
BD_PUERTO = os.environ.get("BD_PUERTO", "5432")
BD_NOMBRE = os.environ["BD_NOMBRE"]
BD_USUARIO = os.environ["BD_USUARIO"]
BD_CLAVE = os.environ["BD_CLAVE"]

JWT_SECRETO = os.environ["JWT_SECRETO"]
JWT_ALGORITMO = "HS256"

ZONA_ECUADOR = timezone(timedelta(hours=-5))
UMBRAL_URKUND = 20
MAX_BYTES_PDF = 20 * 1024 * 1024
