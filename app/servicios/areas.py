"""Lógica del módulo áreas (M3)."""
import psycopg
from fastapi import HTTPException, status

from app.servicios import auditoria

NOMBRE_REPETIDO = "Ya existe un área con ese nombre"


def listar_areas(conn: psycopg.Connection, incluir_inactivas: bool) -> list[dict]:
    # Si incluir_inactivas es true, la condición vale para todas las filas.
    return conn.execute(
        "SELECT id, nombre, activa FROM area WHERE activa OR %s ORDER BY nombre",
        (incluir_inactivas,),
    ).fetchall()


def buscar_area(conn: psycopg.Connection, area_id: int) -> dict:
    area = conn.execute("SELECT id, nombre, activa FROM area WHERE id = %s", (area_id,)).fetchone()
    if area is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El área no existe")
    return area


def crear_area(conn: psycopg.Connection, admin: dict, nombre: str) -> dict:
    try:
        area = conn.execute(
            "INSERT INTO area (nombre) VALUES (%s) RETURNING id, nombre, activa",
            (nombre,),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        # El índice uq_area_nombre compara en minúsculas.
        raise HTTPException(status.HTTP_409_CONFLICT, NOMBRE_REPETIDO)
    auditoria.registrar(conn, admin["id"], "crear_area", "area", area["id"])
    return area


def modificar_area(conn: psycopg.Connection, admin: dict, area_id: int, cambios: dict) -> dict:
    """`cambios` trae solo los campos enviados (nombre y/o activa)."""
    antes = buscar_area(conn, area_id)
    nueva = {**antes, **cambios}
    try:
        area = conn.execute(
            "UPDATE area SET nombre = %s, activa = %s WHERE id = %s RETURNING id, nombre, activa",
            (nueva["nombre"], nueva["activa"], area_id),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, NOMBRE_REPETIDO)
    detalle = auditoria.describir_cambios(antes, cambios, {"nombre": "Nombre", "activa": "Activa"})
    if detalle:
        auditoria.registrar(conn, admin["id"], "modificar_area", "area", area_id, detalle)
    return area


def eliminar_area(conn: psycopg.Connection, admin: dict, area_id: int) -> None:
    """Solo se elimina un área sin usuarios ni reservas. Si se usó, se
    conserva por trazabilidad y hay que desactivarla."""
    area = buscar_area(conn, area_id)
    usada = conn.execute(
        "SELECT 1 FROM usuario WHERE area_id = %s "
        "UNION ALL SELECT 1 FROM reserva WHERE area_id = %s LIMIT 1",
        (area_id, area_id),
    ).fetchone()
    if usada:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "El área tiene usuarios o reservas registradas y no se puede eliminar, para no perder "
            "el historial. Podés desactivarla: deja de ofrecerse al registrarse.",
        )
    conn.execute("DELETE FROM area WHERE id = %s", (area_id,))
    auditoria.registrar(conn, admin["id"], "eliminar_area", "area", area_id, f"Área «{area['nombre']}»")
