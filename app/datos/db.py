"""Acceso a la base de datos con psycopg 3.

Cada pedido HTTP usa su propia conexión (dependencia `obtener_conexion`).
Las consultas son siempre parametrizadas (%s), nunca con texto concatenado.
Las filas se devuelven como diccionarios.
"""
from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from app import config


def conectar(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or config.DATABASE_URL, row_factory=dict_row)


def obtener_conexion() -> Iterator[psycopg.Connection]:
    """Dependencia de FastAPI: abre una conexión, confirma al terminar bien
    y deshace los cambios si hubo un error."""
    conn = conectar()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
