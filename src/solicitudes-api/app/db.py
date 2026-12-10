from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config

conexion = (
    f"host={config.BD_HOST} port={config.BD_PUERTO} dbname={config.BD_NOMBRE} "
    f"user={config.BD_USUARIO} password={config.BD_CLAVE} connect_timeout=3"
)

pool = ConnectionPool(
    conexion,
    min_size=1,
    max_size=10,
    timeout=3,
    open=False,
    check=ConnectionPool.check_connection,
    kwargs={"row_factory": dict_row},
)
