"""Rutas del módulo usuarios. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
from fastapi import APIRouter

router = APIRouter(prefix="/api/usuarios", tags=["usuarios"])
