"""Registro de acciones administrativas (tabla auditoria)."""
import psycopg


def registrar(conn: psycopg.Connection, usuario_id: int, accion: str, entidad: str,
              entidad_id: int, detalle: str | None = None) -> None:
    conn.execute(
        "INSERT INTO auditoria (usuario_id, accion, entidad, entidad_id, detalle) "
        "VALUES (%s, %s, %s, %s, %s)",
        (usuario_id, accion, entidad, entidad_id, detalle),
    )
