"""Rutas del módulo salas. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
import psycopg
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field

from app.datos.db import obtener_conexion
from app.dependencias import requiere_admin, usuario_actual
from app.servicios import salas

router = APIRouter(prefix="/api/salas", tags=["salas"])


class SalaNueva(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=80)
    capacidad: int = Field(gt=0)
    ubicacion: str | None = Field(None, max_length=80)
    equipamiento: str | None = Field(None, max_length=255)


class SalaCambios(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str | None = Field(None, min_length=1, max_length=80)
    capacidad: int | None = Field(None, gt=0)
    ubicacion: str | None = Field(None, max_length=80)
    equipamiento: str | None = Field(None, max_length=255)
    activa: bool | None = None


@router.get("")
def listar(capacidad_min: int = 1, todas: bool = False, usuario: dict = Depends(usuario_actual),
           conn: psycopg.Connection = Depends(obtener_conexion)):
    # Solo el admin puede ver las salas inactivas.
    incluir_inactivas = todas and usuario["rol"] == "admin"
    return salas.listar_salas(conn, capacidad_min, incluir_inactivas)


@router.post("", status_code=status.HTTP_201_CREATED)
def crear(datos: SalaNueva, admin: dict = Depends(requiere_admin),
          conn: psycopg.Connection = Depends(obtener_conexion)):
    return salas.crear_sala(conn, admin, datos.model_dump())


@router.patch("/{sala_id}")
def modificar(sala_id: int, datos: SalaCambios, admin: dict = Depends(requiere_admin),
              conn: psycopg.Connection = Depends(obtener_conexion)):
    # exclude_none: solo se cambian los campos que llegaron con valor.
    return salas.modificar_sala(conn, admin, sala_id, datos.model_dump(exclude_none=True))


@router.delete("/{sala_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar(sala_id: int, admin: dict = Depends(requiere_admin),
             conn: psycopg.Connection = Depends(obtener_conexion)):
    # Solo si la sala nunca se reservó; si no, 409 (ver servicio).
    salas.eliminar_sala(conn, admin, sala_id)
