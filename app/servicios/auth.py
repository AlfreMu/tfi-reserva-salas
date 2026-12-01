"""Límite de intentos de inicio de sesión (regla 7 de docs/decisiones.md).

Se permiten como máximo 5 intentos fallidos por email cada 15 minutos.
Los intentos se guardan en memoria (un diccionario): si la aplicación se
reinicia, el contador vuelve a cero. Alcanza para una sola instancia.
"""
from datetime import datetime, timedelta

MAX_INTENTOS = 5
VENTANA = timedelta(minutes=15)

# email -> lista con el momento de cada intento fallido
intentos_fallidos: dict[str, list[datetime]] = {}


def fallos_recientes(email: str) -> list[datetime]:
    """Devuelve los fallos de los últimos 15 minutos y olvida los más viejos."""
    limite = datetime.now() - VENTANA
    recientes = [momento for momento in intentos_fallidos.get(email, []) if momento > limite]
    intentos_fallidos[email] = recientes
    return recientes


def esta_bloqueado(email: str) -> bool:
    return len(fallos_recientes(email)) >= MAX_INTENTOS


def registrar_fallo(email: str) -> None:
    fallos_recientes(email).append(datetime.now())


def limpiar_fallos(email: str) -> None:
    intentos_fallidos.pop(email, None)
