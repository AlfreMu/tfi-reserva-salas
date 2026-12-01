"""Lógica de disponibilidad (M5) y reservas (M6).

Las fechas y horas que llegan del frontend son hora de Argentina
(config.TZ_NEGOCIO). La base guarda TIMESTAMPTZ (un instante, sin zona) y al
devolverlas las convertimos otra vez a hora de Argentina.
"""
from datetime import date, datetime, time, timedelta

import psycopg
from fastapi import HTTPException, status

from app import config
from app.servicios import auditoria

SQL_RESERVAS = """
    SELECT r.id, r.sala_id, s.nombre AS sala, r.usuario_id,
           u.nombre || ' ' || u.apellido AS responsable, a.nombre AS area,
           r.titulo, r.participantes, r.inicio, r.fin, r.estado, r.creada_en,
           r.cancelada_en, r.cancelada_por, r.motivo_cancelacion
    FROM reserva r
    JOIN sala s    ON s.id = r.sala_id
    JOIN usuario u ON u.id = r.usuario_id
    JOIN area a    ON a.id = r.area_id
"""


# --- Fechas y horas --------------------------------------------------------

def ahora() -> datetime:
    return datetime.now(config.TZ_NEGOCIO)


def fecha_hora_argentina(fecha: date, hora: time) -> datetime:
    """Une una fecha y una hora de Argentina en un datetime con zona."""
    return datetime.combine(fecha, hora, tzinfo=config.TZ_NEGOCIO)


def pasar_a_hora_argentina(reserva: dict) -> dict:
    for campo in ("inicio", "fin", "creada_en", "cancelada_en"):
        if reserva[campo] is not None:
            reserva[campo] = reserva[campo].astimezone(config.TZ_NEGOCIO)
    return reserva


def tramos_del_dia() -> list[str]:
    """Horas de inicio de cada tramo: ["09:00", "09:30", ..., "17:30"]."""
    tramos = []
    hora = datetime.combine(date.today(), config.HORA_APERTURA)
    cierre = datetime.combine(date.today(), config.HORA_CIERRE)
    while hora < cierre:
        tramos.append(hora.strftime("%H:%M"))
        hora += timedelta(minutes=config.TRAMO_MINUTOS)
    return tramos


# --- Disponibilidad (M5) ---------------------------------------------------

def consultar_disponibilidad(conn: psycopg.Connection, usuario: dict, fecha: date,
                             capacidad_min: int) -> dict:
    salas = conn.execute(
        "SELECT id, nombre, capacidad, ubicacion, equipamiento FROM sala "
        "WHERE activa AND capacidad >= %s ORDER BY nombre",
        (capacidad_min,),
    ).fetchall()

    # Reservas confirmadas que empiezan ese día (de 00:00 a 00:00 del día
    # siguiente, hora de Argentina).
    desde = fecha_hora_argentina(fecha, time(0, 0))
    hasta = fecha_hora_argentina(fecha + timedelta(days=1), time(0, 0))
    reservas = conn.execute(
        "SELECT r.id, r.sala_id, r.usuario_id, r.titulo, r.inicio, r.fin, "
        "       u.nombre || ' ' || u.apellido AS responsable, a.nombre AS area "
        "FROM reserva r "
        "JOIN usuario u ON u.id = r.usuario_id "
        "JOIN area a    ON a.id = r.area_id "
        "WHERE r.estado = 'confirmada' AND r.inicio >= %s AND r.inicio < %s "
        "ORDER BY r.inicio, r.id",
        (desde, hasta),
    ).fetchall()

    for sala in salas:
        sala["reservas"] = []
        for r in reservas:
            if r["sala_id"] == sala["id"]:
                sala["reservas"].append({
                    "id": r["id"],
                    "hora_inicio": r["inicio"].astimezone(config.TZ_NEGOCIO).strftime("%H:%M"),
                    "hora_fin": r["fin"].astimezone(config.TZ_NEGOCIO).strftime("%H:%M"),
                    "titulo": r["titulo"],
                    "responsable": r["responsable"],
                    "area": r["area"],
                    "propia": r["usuario_id"] == usuario["id"],
                })

    return {
        "fecha": fecha.isoformat(),
        "apertura": config.HORA_APERTURA.strftime("%H:%M"),
        "cierre": config.HORA_CIERRE.strftime("%H:%M"),
        "tramos": tramos_del_dia(),
        "salas": salas,
    }


# --- Crear reserva (M6) ----------------------------------------------------

def error_400(mensaje: str) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, mensaje)


def es_tramo_valido(hora: time) -> bool:
    return hora.minute % config.TRAMO_MINUTOS == 0 and hora.second == 0 and hora.microsecond == 0


def validar_horario(fecha: date, hora_inicio: time, hora_fin: time) -> None:
    """Reglas 10, 11 y 12: tramos de 30 minutos, dentro del horario de uso,
    no en el pasado y no más allá de la anticipación máxima."""
    if hora_fin <= hora_inicio:
        raise error_400("La hora de fin debe ser posterior a la de inicio")
    if not es_tramo_valido(hora_inicio) or not es_tramo_valido(hora_fin):
        raise error_400("Los horarios deben ser en tramos de 30 minutos (por ejemplo 09:00 o 09:30)")
    # Comparar las horas del mismo día también obliga a terminar el mismo día.
    if hora_inicio < config.HORA_APERTURA or hora_fin > config.HORA_CIERRE:
        raise error_400(
            f"La reserva debe estar dentro del horario de uso "
            f"({config.HORA_APERTURA:%H:%M} a {config.HORA_CIERRE:%H:%M})"
        )
    if fecha_hora_argentina(fecha, hora_inicio) <= ahora():
        raise error_400("No se puede reservar en el pasado")
    if fecha > ahora().date() + timedelta(days=config.ANTICIPACION_MAX_DIAS):
        raise error_400(f"Solo se puede reservar hasta {config.ANTICIPACION_MAX_DIAS} días adelante")


def buscar_reserva(conn: psycopg.Connection, reserva_id: int) -> dict:
    reserva = conn.execute(SQL_RESERVAS + " WHERE r.id = %s", (reserva_id,)).fetchone()
    if reserva is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La reserva no existe")
    return pasar_a_hora_argentina(reserva)


def crear_reserva(conn: psycopg.Connection, usuario: dict, datos: dict) -> dict:
    sala = conn.execute("SELECT capacidad, activa FROM sala WHERE id = %s", (datos["sala_id"],)).fetchone()
    if sala is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La sala no existe")
    if not sala["activa"]:
        raise error_400("La sala no está disponible")
    validar_horario(datos["fecha"], datos["hora_inicio"], datos["hora_fin"])
    if datos["participantes"] > sala["capacidad"]:
        raise error_400(f"La sala tiene capacidad para {sala['capacidad']} personas")

    inicio = fecha_hora_argentina(datos["fecha"], datos["hora_inicio"])
    fin = fecha_hora_argentina(datos["fecha"], datos["hora_fin"])
    try:
        # El área se copia del usuario (regla 14): si después cambia de
        # área, la reserva conserva la que tenía al reservar.
        fila = conn.execute(
            "INSERT INTO reserva (sala_id, usuario_id, area_id, titulo, inicio, fin, participantes) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (datos["sala_id"], usuario["id"], usuario["area_id"], datos["titulo"],
             inicio, fin, datos["participantes"]),
        ).fetchone()
    except (psycopg.errors.ExclusionViolation, psycopg.errors.DeadlockDetected):
        # La superposición la controla la base (ex_reserva_sin_superposicion),
        # así funciona aunque dos pedidos lleguen al mismo tiempo. Si los dos
        # insertan a la vez, cada uno espera al otro para revisar el EXCLUDE:
        # PostgreSQL lo detecta como "deadlock", cancela uno y deja pasar al
        # otro. Para el usuario es lo mismo: la sala ya está ocupada.
        raise HTTPException(status.HTTP_409_CONFLICT, "La sala ya está reservada en ese horario")
    return buscar_reserva(conn, fila["id"])


# --- Listados (M6) ---------------------------------------------------------

def listar_mis_reservas(conn: psycopg.Connection, usuario: dict, incluir_pasadas: bool) -> list[dict]:
    # Si incluir_pasadas es false, solo las que todavía no terminaron.
    reservas = conn.execute(
        SQL_RESERVAS + " WHERE r.usuario_id = %s AND (%s OR r.fin > now()) ORDER BY r.inicio, r.id",
        (usuario["id"], incluir_pasadas),
    ).fetchall()
    return [pasar_a_hora_argentina(r) for r in reservas]


def listar_reservas(conn: psycopg.Connection, filtros: dict) -> list[dict]:
    """Listado del admin. Cada filtro que llega en None no se aplica
    ("%s IS NULL" da true y la condición no filtra nada)."""
    desde = None
    hasta = None
    if filtros["desde"] is not None:
        desde = fecha_hora_argentina(filtros["desde"], time(0, 0))
    if filtros["hasta"] is not None:
        # "hasta" incluye ese día entero: hasta las 00:00 del día siguiente.
        hasta = fecha_hora_argentina(filtros["hasta"] + timedelta(days=1), time(0, 0))
    reservas = conn.execute(
        SQL_RESERVAS + """
        WHERE (%(desde)s::timestamptz IS NULL OR r.inicio >= %(desde)s)
          AND (%(hasta)s::timestamptz IS NULL OR r.inicio < %(hasta)s)
          AND (%(sala_id)s::int IS NULL OR r.sala_id = %(sala_id)s)
          AND (%(usuario_id)s::int IS NULL OR r.usuario_id = %(usuario_id)s)
          AND (%(estado)s::varchar IS NULL OR r.estado = %(estado)s)
        ORDER BY r.inicio, r.id
        """,
        {"desde": desde, "hasta": hasta, "sala_id": filtros["sala_id"],
         "usuario_id": filtros["usuario_id"], "estado": filtros["estado"]},
    ).fetchall()
    return [pasar_a_hora_argentina(r) for r in reservas]


# --- Cancelar (M6) ---------------------------------------------------------

def cancelar_reserva(conn: psycopg.Connection, usuario: dict, reserva_id: int, motivo: str) -> dict:
    """Regla 15: el dueño cancela las propias y el admin cualquiera, con
    motivo y solo antes de que empiece."""
    # FOR UPDATE bloquea la fila hasta terminar, por si llegan dos
    # cancelaciones a la vez.
    reserva = conn.execute(
        "SELECT usuario_id, inicio, estado FROM reserva WHERE id = %s FOR UPDATE",
        (reserva_id,),
    ).fetchone()
    if reserva is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La reserva no existe")
    es_dueno = reserva["usuario_id"] == usuario["id"]
    es_admin = usuario["rol"] == "admin"
    if not es_dueno and not es_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo podés cancelar tus propias reservas")
    if reserva["estado"] == "cancelada":
        raise error_400("La reserva ya está cancelada")
    if reserva["inicio"] <= ahora():
        raise error_400("No se puede cancelar una reserva que ya empezó")

    conn.execute(
        "UPDATE reserva SET estado = 'cancelada', cancelada_en = now(), "
        "cancelada_por = %s, motivo_cancelacion = %s WHERE id = %s",
        (usuario["id"], motivo, reserva_id),
    )
    if not es_dueno:
        auditoria.registrar(conn, usuario["id"], "cancelar_reserva", "reserva", reserva_id, motivo[:255])
    return buscar_reserva(conn, reserva_id)
