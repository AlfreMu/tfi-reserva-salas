"""Rutas del módulo autenticación. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
from fastapi import APIRouter

router = APIRouter(prefix="/api/auth", tags=["autenticación"])
