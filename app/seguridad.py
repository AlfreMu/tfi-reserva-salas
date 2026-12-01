"""Contraseñas (bcrypt) y datos de la sesión.

La sesión es una cookie firmada (SessionMiddleware) que guarda solo el id del
usuario y su `sesion_version`. Todo lo demás (activo, rol) se lee de la base
en cada pedido.
"""
import secrets

import bcrypt
from fastapi import Request


def hashear_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verificar_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def generar_password_temporal() -> str:
    """Contraseña temporal para cuando el admin restablece una cuenta."""
    return secrets.token_urlsafe(9)


def iniciar_sesion(request: Request, usuario: dict) -> None:
    request.session.clear()
    request.session["uid"] = usuario["id"]
    request.session["v"] = usuario["sesion_version"]


def cerrar_sesion(request: Request) -> None:
    request.session.clear()
