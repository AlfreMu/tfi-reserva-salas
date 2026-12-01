"""Rutas del módulo salas. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
from fastapi import APIRouter

router = APIRouter(prefix="/api/salas", tags=["salas"])
