"""Lógica del módulo salas (M4)."""
import psycopg
from fastapi import HTTPException, status

from app.servicios import auditoria

NOMBRE_REPETIDO = "Ya existe una sala con ese nombre"


def listar_salas(conn: psycopg.Connection, capacidad_min: int, incluir_inactivas: bool) -> list[dict]:
    # Si incluir_inactivas es true, "activa OR true" vale para todas las filas.
    return conn.execute(
        "SELECT id, nombre, capacidad, ubicacion, equipamiento, activa FROM sala "
        "WHERE capacidad >= %s AND (activa OR %s) ORDER BY nombre",
        (capacidad_min, incluir_inactivas),
    ).fetchall()


def buscar_sala(conn: psycopg.Connection, sala_id: int) -> dict:
    sala = conn.execute(
        "SELECT id, nombre, capacidad, ubicacion, equipamiento, activa FROM sala WHERE id = %s",
        (sala_id,),
    ).fetchone()
    if sala is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La sala no existe")
    return sala


def crear_sala(conn: psycopg.Connection, admin: dict, datos: dict) -> dict:
    try:
        sala = conn.execute(
            "INSERT INTO sala (nombre, capacidad, ubicacion, equipamiento) "
            "VALUES (%s, %s, %s, %s) "
            "RETURNING id, nombre, capacidad, ubicacion, equipamiento, activa",
            (datos["nombre"], datos["capacidad"], datos["ubicacion"], datos["equipamiento"]),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        # El índice uq_sala_nombre compara en minúsculas.
        raise HTTPException(status.HTTP_409_CONFLICT, NOMBRE_REPETIDO)
    auditoria.registrar(conn, admin["id"], "crear_sala", "sala", sala["id"],
                        f"Capacidad: {datos['capacidad']} personas")
    return sala


def validar_capacidad(conn: psycopg.Connection, sala_id: int, capacidad: int) -> None:
    """Regla 17: no se puede bajar la capacidad por debajo de los
    participantes de una reserva futura confirmada."""
    fila = conn.execute(
        "SELECT max(participantes) AS maximo FROM reserva "
        "WHERE sala_id = %s AND estado = 'confirmada' AND inicio > now()",
        (sala_id,),
    ).fetchone()
    if fila["maximo"] is not None and capacidad < fila["maximo"]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Hay una reserva futura de {fila['maximo']} participantes: la capacidad no puede ser menor",
        )


def cancelar_reservas_futuras(conn: psycopg.Connection, sala_id: int, admin_id: int) -> int:
    """Regla 18: al desactivar una sala se cancelan sus reservas futuras
    confirmadas. Devuelve cuántas se cancelaron."""
    cursor = conn.execute(
        "UPDATE reserva SET estado = 'cancelada', cancelada_en = now(), "
        "cancelada_por = %s, motivo_cancelacion = 'Sala dada de baja' "
        "WHERE sala_id = %s AND estado = 'confirmada' AND inicio > now()",
        (admin_id, sala_id),
    )
    return cursor.rowcount


def modificar_sala(conn: psycopg.Connection, admin: dict, sala_id: int, cambios: dict) -> dict:
    """`cambios` trae solo los campos enviados. Todo pasa en la misma
    transacción: si algo falla, no se guarda nada."""
    sala = buscar_sala(conn, sala_id)
    nueva = {**sala, **cambios}
    if "capacidad" in cambios:
        validar_capacidad(conn, sala_id, nueva["capacidad"])
    try:
        sala_modificada = conn.execute(
            "UPDATE sala SET nombre = %s, capacidad = %s, ubicacion = %s, equipamiento = %s, activa = %s "
            "WHERE id = %s RETURNING id, nombre, capacidad, ubicacion, equipamiento, activa",
            (nueva["nombre"], nueva["capacidad"], nueva["ubicacion"], nueva["equipamiento"],
             nueva["activa"], sala_id),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, NOMBRE_REPETIDO)

    detalle = auditoria.describir_cambios(sala, cambios, ETIQUETAS)
    if sala["activa"] and not nueva["activa"]:
        canceladas = cancelar_reservas_futuras(conn, sala_id, admin["id"])
        detalle += f"; reservas futuras canceladas: {canceladas}"
    if detalle:
        auditoria.registrar(conn, admin["id"], "modificar_sala", "sala", sala_id, detalle)
    return sala_modificada


def eliminar_sala(conn: psycopg.Connection, admin: dict, sala_id: int) -> None:
    """Solo se elimina una sala que nunca se reservó (por ejemplo, cargada
    por error). Si tiene reservas, se conserva por trazabilidad: el
    historial nunca se pierde. En ese caso hay que desactivarla."""
    sala = buscar_sala(conn, sala_id)
    usada = conn.execute("SELECT 1 FROM reserva WHERE sala_id = %s LIMIT 1", (sala_id,)).fetchone()
    if usada:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "La sala tiene reservas registradas y no se puede eliminar, para no perder el historial. "
            "Podés desactivarla: deja de aparecer en la grilla.",
        )
    conn.execute("DELETE FROM sala WHERE id = %s", (sala_id,))
    # El nombre se guarda en el detalle porque la sala ya no va a existir.
    auditoria.registrar(conn, admin["id"], "eliminar_sala", "sala", sala_id, f"Sala «{sala['nombre']}»")


ETIQUETAS = {"nombre": "Nombre", "capacidad": "Capacidad", "ubicacion": "Ubicación",
             "equipamiento": "Equipamiento", "activa": "Activa"}
