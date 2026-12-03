"""Creación del administrador inicial al arrancar la aplicación."""
import logging

import psycopg

from app import config
from app.seguridad import hashear_password

log = logging.getLogger("reservas")


def crear_admin_inicial(conn: psycopg.Connection) -> None:
    """Si no existe ningún admin, crea uno con ADMIN_EMAIL y ADMIN_PASSWORD.
    Queda activo y obligado a cambiar la contraseña en el primer ingreso."""
    if conn.execute("SELECT 1 FROM usuario WHERE rol = 'admin'").fetchone():
        return
    if not config.ADMIN_EMAIL or not config.ADMIN_PASSWORD:
        log.warning("No hay administrador: definí ADMIN_EMAIL y ADMIN_PASSWORD en .env")
        return
    email = config.ADMIN_EMAIL.strip().lower()
    # Misma regla que el registro: ninguna cuenta fuera del dominio (indicador del acta).
    if not email.endswith("@" + config.ALLOWED_EMAIL_DOMAIN):
        log.warning("ADMIN_EMAIL debe ser de @%s: no se crea el administrador", config.ALLOWED_EMAIL_DOMAIN)
        return
    area = conn.execute("SELECT id FROM area ORDER BY id LIMIT 1").fetchone()
    if area is None:
        log.warning("No hay áreas cargadas: no se puede crear el administrador")
        return
    conn.execute(
        "INSERT INTO usuario (nombre, apellido, email, password_hash, area_id, rol, activo, debe_cambiar_password) "
        "VALUES ('Administrador', 'Sistema', %s, %s, %s, 'admin', true, true)",
        (email, hashear_password(config.ADMIN_PASSWORD), area["id"]),
    )
    conn.commit()
    log.info("Administrador inicial creado: %s", email)
