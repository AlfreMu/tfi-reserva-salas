"""Consultas y cambios sobre usuarios que hace el administrador (M2).

Todas las funciones reciben la conexión del pedido: los cambios quedan en
una sola transacción, que confirma `obtener_conexion` al terminar bien.
"""
import psycopg

from app import config
from app.dependencias import SQL_USUARIO
from app.seguridad import generar_password_temporal, hashear_password
from app.servicios.auditoria import registrar


def listar_usuarios(conn: psycopg.Connection, activo: bool | None,
                    area_id: int | None, q: str | None) -> list[dict]:
    # Cada filtro vale solo si vino en el pedido: "%(x)s IS NULL OR ..."
    # hace que un filtro vacío no descarte ninguna fila.
    patron = f"%{q}%" if q else None
    return conn.execute(
        """
        SELECT u.id, u.nombre, u.apellido, u.email, u.rol, u.activo,
               u.debe_cambiar_password, u.area_id, a.nombre AS area,
               -- Pendiente: cuenta inactiva que el admin nunca activó ni
               -- desactivó (recién registrada). Así se distingue de una
               -- cuenta dada de baja.
               (NOT u.activo AND NOT EXISTS (
                   SELECT 1 FROM auditoria au
                   WHERE au.entidad = 'usuario' AND au.entidad_id = u.id
                     AND au.accion IN ('activar_usuario', 'desactivar_usuario'))) AS pendiente
        FROM usuario u JOIN area a ON a.id = u.area_id
        WHERE (%(activo)s::boolean IS NULL OR u.activo = %(activo)s)
          AND (%(area_id)s::integer IS NULL OR u.area_id = %(area_id)s)
          AND (%(patron)s::text IS NULL
               OR u.nombre ILIKE %(patron)s
               OR u.apellido ILIKE %(patron)s
               OR u.email ILIKE %(patron)s)
        ORDER BY pendiente DESC, u.apellido, u.nombre
        """,
        {"activo": activo, "area_id": area_id, "patron": patron},
    ).fetchall()


def buscar_usuario(conn: psycopg.Connection, usuario_id: int) -> dict | None:
    return conn.execute(SQL_USUARIO, (usuario_id,)).fetchone()


def area_activa(conn: psycopg.Connection, area_id: int) -> bool:
    fila = conn.execute("SELECT id FROM area WHERE id = %s AND activa", (area_id,)).fetchone()
    return fila is not None


def activar(conn: psycopg.Connection, admin_id: int, usuario_id: int) -> None:
    conn.execute("UPDATE usuario SET activo = true WHERE id = %s", (usuario_id,))
    registrar(conn, admin_id, "activar_usuario", "usuario", usuario_id)


def desactivar(conn: psycopg.Connection, admin_id: int, usuario_id: int) -> None:
    # Subir sesion_version cierra las sesiones abiertas del usuario.
    conn.execute(
        "UPDATE usuario SET activo = false, sesion_version = sesion_version + 1 WHERE id = %s",
        (usuario_id,),
    )
    # Regla 19: sus reservas futuras confirmadas se cancelan en la misma
    # transacción. Las pasadas y las que están en curso no se tocan.
    canceladas = conn.execute(
        """
        UPDATE reserva
        SET estado = 'cancelada', cancelada_en = now(), cancelada_por = %s,
            motivo_cancelacion = 'Usuario dado de baja'
        WHERE usuario_id = %s AND estado = 'confirmada' AND inicio > now()
        """,
        (admin_id, usuario_id),
    ).rowcount
    registrar(conn, admin_id, "desactivar_usuario", "usuario", usuario_id,
              f"Reservas futuras canceladas: {canceladas}")


def cambiar_rol(conn: psycopg.Connection, admin_id: int, usuario_id: int,
                rol_anterior: str, rol_nuevo: str) -> None:
    # El rol se lee de la base en cada pedido, pero igual se cierra la
    # sesión para que el usuario vuelva a entrar con sus permisos nuevos.
    conn.execute(
        "UPDATE usuario SET rol = %s, sesion_version = sesion_version + 1 WHERE id = %s",
        (rol_nuevo, usuario_id),
    )
    nombres = {"usuario": "Usuario", "admin": "Administrador"}
    registrar(conn, admin_id, "cambiar_rol", "usuario", usuario_id,
              f"{nombres[rol_anterior]} → {nombres[rol_nuevo]}")


def cambiar_area(conn: psycopg.Connection, admin_id: int, usuario_id: int,
                 area_anterior: int, area_nueva: int) -> None:
    # Las reservas ya hechas conservan su area_id (regla 20).
    conn.execute("UPDATE usuario SET area_id = %s WHERE id = %s", (area_nueva, usuario_id))
    nombres = conn.execute(
        "SELECT (SELECT nombre FROM area WHERE id = %s) AS antes, "
        "(SELECT nombre FROM area WHERE id = %s) AS despues",
        (area_anterior, area_nueva),
    ).fetchone()
    registrar(conn, admin_id, "cambiar_area", "usuario", usuario_id,
              f"{nombres['antes']} → {nombres['despues']}")


def restablecer_password(conn: psycopg.Connection, admin_id: int, usuario_id: int) -> str:
    """Genera una contraseña temporal, obliga a cambiarla y la devuelve
    para que el admin se la pase al usuario (se muestra una sola vez)."""
    temporal = generar_password_temporal()
    conn.execute(
        "UPDATE usuario SET password_hash = %s, debe_cambiar_password = true, "
        "sesion_version = sesion_version + 1 WHERE id = %s",
        (hashear_password(temporal), usuario_id),
    )
    registrar(conn, admin_id, "restablecer_password", "usuario", usuario_id)
    return temporal


def listar_auditoria(conn: psycopg.Connection, limite: int) -> list[dict]:
    filas = conn.execute(
        """
        SELECT au.id, u.nombre || ' ' || u.apellido AS usuario, au.accion,
               au.entidad, au.entidad_id, au.detalle, au.creado_en,
               -- Nombre de lo afectado, para mostrarlo en lugar del id.
               -- Queda vacío si se eliminó (el nombre está en el detalle).
               CASE au.entidad
                   WHEN 'usuario' THEN (SELECT x.nombre || ' ' || x.apellido FROM usuario x WHERE x.id = au.entidad_id)
                   WHEN 'area'    THEN (SELECT x.nombre FROM area x WHERE x.id = au.entidad_id)
                   WHEN 'sala'    THEN (SELECT x.nombre FROM sala x WHERE x.id = au.entidad_id)
                   WHEN 'reserva' THEN (SELECT x.titulo FROM reserva x WHERE x.id = au.entidad_id)
               END AS objeto
        FROM auditoria au JOIN usuario u ON u.id = au.usuario_id
        ORDER BY au.creado_en DESC, au.id DESC
        LIMIT %s
        """,
        (limite,),
    ).fetchall()
    # La fecha se devuelve en hora de Argentina, como pide el contrato.
    for fila in filas:
        fila["creado_en"] = fila["creado_en"].astimezone(config.TZ_NEGOCIO).isoformat()
    return filas
