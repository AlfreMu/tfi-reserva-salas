"""Dependencias comunes de las rutas: usuario de la sesión y permisos."""
import psycopg
from fastapi import Depends, HTTPException, Request, status

from app.datos.db import obtener_conexion
from app.seguridad import cerrar_sesion

SQL_USUARIO = """
    SELECT u.id, u.nombre, u.apellido, u.email, u.rol, u.activo,
           u.debe_cambiar_password, u.sesion_version, u.area_id,
           a.nombre AS area
    FROM usuario u JOIN area a ON a.id = u.area_id
    WHERE u.id = %s
"""


def _usuario_de_sesion(request: Request, conn: psycopg.Connection) -> dict:
    uid = request.session.get("uid")
    if uid is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "No hay una sesión iniciada")
    usuario = conn.execute(SQL_USUARIO, (uid,)).fetchone()
    # La sesión deja de valer si la cuenta se desactivó o si cambió la
    # versión (contraseña restablecida, cambio de rol, desactivación).
    if usuario is None or not usuario["activo"] or usuario["sesion_version"] != request.session.get("v"):
        cerrar_sesion(request)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "La sesión ya no es válida")
    return usuario


def usuario_sin_restriccion(request: Request, conn: psycopg.Connection = Depends(obtener_conexion)) -> dict:
    """Usuario logueado, aunque deba cambiar la contraseña.
    Solo para /api/auth/yo, /api/auth/logout y /api/auth/cambiar-password."""
    return _usuario_de_sesion(request, conn)


def usuario_actual(request: Request, conn: psycopg.Connection = Depends(obtener_conexion)) -> dict:
    """Usuario logueado y habilitado para operar."""
    usuario = _usuario_de_sesion(request, conn)
    if usuario["debe_cambiar_password"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Debe cambiar la contraseña antes de continuar")
    return usuario


def requiere_admin(usuario: dict = Depends(usuario_actual)) -> dict:
    if usuario["rol"] != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo un administrador puede hacer esto")
    return usuario
