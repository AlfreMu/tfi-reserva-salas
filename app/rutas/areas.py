"""Rutas del módulo áreas. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
import psycopg
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field

from app.datos.db import obtener_conexion
from app.dependencias import requiere_admin, usuario_actual
from app.servicios import areas

router = APIRouter(prefix="/api/areas", tags=["áreas"])


class AreaNueva(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=80)


class AreaCambios(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str | None = Field(None, min_length=1, max_length=80)
    activa: bool | None = None


@router.get("")
def listar(todas: bool = False, usuario: dict = Depends(usuario_actual),
           conn: psycopg.Connection = Depends(obtener_conexion)):
    # Solo el admin puede ver las áreas inactivas.
    incluir_inactivas = todas and usuario["rol"] == "admin"
    return areas.listar_areas(conn, incluir_inactivas)


@router.post("", status_code=status.HTTP_201_CREATED)
def crear(datos: AreaNueva, admin: dict = Depends(requiere_admin),
          conn: psycopg.Connection = Depends(obtener_conexion)):
    return areas.crear_area(conn, admin, datos.nombre)


@router.patch("/{area_id}")
def modificar(area_id: int, datos: AreaCambios, admin: dict = Depends(requiere_admin),
              conn: psycopg.Connection = Depends(obtener_conexion)):
    # exclude_none: solo se cambian los campos que llegaron con valor.
    return areas.modificar_area(conn, admin, area_id, datos.model_dump(exclude_none=True))


@router.delete("/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar(area_id: int, admin: dict = Depends(requiere_admin),
             conn: psycopg.Connection = Depends(obtener_conexion)):
    # Solo si el área no tiene usuarios ni reservas; si no, 409 (ver servicio).
    areas.eliminar_area(conn, admin, area_id)
