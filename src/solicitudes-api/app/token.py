import argparse
from datetime import datetime, timedelta, timezone

import jwt

from . import config

parser = argparse.ArgumentParser(description="Emite un JWT de prueba firmado con JWT_SECRETO")
parser.add_argument("--correo", default="avera@uteq.edu.ec")
parser.add_argument("--nombre", default="Ana Lucía Vera Mora")
parser.add_argument("--rol", default="ESTUDIANTE", choices=["ESTUDIANTE", "DOCENTE", "COORDINADOR"])
parser.add_argument("--horas", type=int, default=8)
args = parser.parse_args()

ahora = datetime.now(timezone.utc)
datos = {
    "sub": args.correo,
    "nombre": args.nombre,
    "rol": args.rol,
    "iat": ahora,
    "exp": ahora + timedelta(hours=args.horas),
}
print(jwt.encode(datos, config.JWT_SECRETO, algorithm=config.JWT_ALGORITMO))
