"""Rutas de disponibilidad y reservas. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
from datetime import date, time
from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field

from app.datos.db import obtener_conexion
from app.dependencias import requiere_admin, usuario_actual
from app.servicios import reservas

router = APIRouter(prefix="/api", tags=["reservas"])


class ReservaNueva(BaseModel):
    """Fecha y horas en hora de Argentina: "2026-12-02", "09:00"."""
    model_config = ConfigDict(str_strip_whitespace=True)
    sala_id: int
    fecha: date
    hora_inicio: time
    hora_fin: time
    titulo: str = Field(min_length=1, max_length=120)
    participantes: int = Field(gt=0)


class Cancelacion(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    motivo: str = Field(min_length=1, max_length=255)


@router.get("/disponibilidad")
def disponibilidad(fecha: date, capacidad_min: int = 1, usuario: dict = Depends(usuario_actual),
                   conn: psycopg.Connection = Depends(obtener_conexion)):
    return reservas.consultar_disponibilidad(conn, usuario, fecha, capacidad_min)


@router.post("/reservas", status_code=status.HTTP_201_CREATED)
def crear(datos: ReservaNueva, usuario: dict = Depends(usuario_actual),
          conn: psycopg.Connection = Depends(obtener_conexion)):
    return reservas.crear_reserva(conn, usuario, datos.model_dump())


@router.get("/reservas/mias")
def mias(incluir_pasadas: bool = False, usuario: dict = Depends(usuario_actual),
         conn: psycopg.Connection = Depends(obtener_conexion)):
    return reservas.listar_mis_reservas(conn, usuario, incluir_pasadas)


@router.get("/reservas")
def listar(desde: date | None = None, hasta: date | None = None, sala_id: int | None = None,
           usuario_id: int | None = None, estado: Literal["confirmada", "cancelada"] | None = None,
           admin: dict = Depends(requiere_admin), conn: psycopg.Connection = Depends(obtener_conexion)):
    filtros = {"desde": desde, "hasta": hasta, "sala_id": sala_id,
               "usuario_id": usuario_id, "estado": estado}
    return reservas.listar_reservas(conn, filtros)


@router.post("/reservas/{reserva_id}/cancelar")
def cancelar(reserva_id: int, datos: Cancelacion, usuario: dict = Depends(usuario_actual),
             conn: psycopg.Connection = Depends(obtener_conexion)):
    return reservas.cancelar_reserva(conn, usuario, reserva_id, datos.motivo)
