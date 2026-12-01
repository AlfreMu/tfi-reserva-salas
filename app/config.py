"""Configuración leída de variables de entorno (archivo .env)."""
import os
from datetime import time
from zoneinfo import ZoneInfo


def _hora(valor: str) -> time:
    horas, minutos = valor.split(":")
    return time(int(horas), int(minutos))


DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://reservas:reservas@localhost:5432/reservas")
SECRET_KEY = os.environ.get("SECRET_KEY", "solo-para-desarrollo")
COOKIE_SEGURA = os.environ.get("COOKIE_SEGURA", "false").lower() == "true"

ALLOWED_EMAIL_DOMAIN = os.environ.get("ALLOWED_EMAIL_DOMAIN", "crea.org.ar").lower()
TZ_NEGOCIO = ZoneInfo(os.environ.get("TZ_NEGOCIO", "America/Argentina/Buenos_Aires"))
HORA_APERTURA = _hora(os.environ.get("HORA_APERTURA", "09:00"))
HORA_CIERRE = _hora(os.environ.get("HORA_CIERRE", "18:00"))
ANTICIPACION_MAX_DIAS = int(os.environ.get("ANTICIPACION_MAX_DIAS", "60"))
TRAMO_MINUTOS = 30

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "").lower()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
