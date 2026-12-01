"""Rutas del módulo usuarios. Ver docs/api.md (contrato) y docs/decisiones.md (reglas).

Todas son solo para administradores. El prefijo es /api (y no /api/usuarios)
porque acá también está /api/auditoria.
"""
from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.datos.db import obtener_conexion
from app.dependencias import requiere_admin
from app.rutas.auth import Usuario
from app.servicios import usuarios as servicio

router = APIRouter(prefix="/api", tags=["usuarios"])


class CambiosUsuario(BaseModel):
    """Campos que el admin puede cambiar. Los que no vienen no se tocan."""
    activo: bool | None = None
    rol: Literal["usuario", "admin"] | None = None
    area_id: int | None = None


class Auditoria(BaseModel):
    id: int
    usuario: str
    accion: str
    entidad: str
    entidad_id: int
    detalle: str | None
    objeto: str | None
    creado_en: str


@router.get("/usuarios", response_model=list[Usuario])
def listar_usuarios(activo: bool | None = None, area_id: int | None = None, q: str | None = None,
                    admin: dict = Depends(requiere_admin),
                    conn: psycopg.Connection = Depends(obtener_conexion)):
    return servicio.listar_usuarios(conn, activo, area_id, q)


@router.patch("/usuarios/{usuario_id}", response_model=Usuario)
def modificar_usuario(usuario_id: int, cambios: CambiosUsuario,
                      admin: dict = Depends(requiere_admin),
                      conn: psycopg.Connection = Depends(obtener_conexion)):
    usuario = servicio.buscar_usuario(conn, usuario_id)
    if usuario is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El usuario no existe")

    # Primero se valida todo; recién después se cambia algo.
    # Así el admin no se queda afuera del sistema por error.
    if usuario_id == admin["id"] and (cambios.activo is False or cambios.rol == "usuario"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "No podés desactivar tu cuenta ni quitarte el rol de administrador")
    if cambios.area_id is not None and not servicio.area_activa(conn, cambios.area_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El área elegida no existe o no está activa")

    # Solo se aplica (y se audita) lo que realmente cambia.
    if cambios.activo is True and not usuario["activo"]:
        servicio.activar(conn, admin["id"], usuario_id)
    if cambios.activo is False and usuario["activo"]:
        servicio.desactivar(conn, admin["id"], usuario_id)
    if cambios.rol is not None and cambios.rol != usuario["rol"]:
        servicio.cambiar_rol(conn, admin["id"], usuario_id, usuario["rol"], cambios.rol)
    if cambios.area_id is not None and cambios.area_id != usuario["area_id"]:
        servicio.cambiar_area(conn, admin["id"], usuario_id, usuario["area_id"], cambios.area_id)

    return servicio.buscar_usuario(conn, usuario_id)


@router.post("/usuarios/{usuario_id}/restablecer-password")
def restablecer_password(usuario_id: int,
                         admin: dict = Depends(requiere_admin),
                         conn: psycopg.Connection = Depends(obtener_conexion)):
    if servicio.buscar_usuario(conn, usuario_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El usuario no existe")
    temporal = servicio.restablecer_password(conn, admin["id"], usuario_id)
    return {"password_temporal": temporal}


@router.get("/auditoria", response_model=list[Auditoria])
def listar_auditoria(limite: int = Query(100, ge=1, le=1000),
                     admin: dict = Depends(requiere_admin),
                     conn: psycopg.Connection = Depends(obtener_conexion)):
    return servicio.listar_auditoria(conn, limite)
