"""Rutas del módulo reservas. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["reservas"])
