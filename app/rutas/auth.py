"""Rutas del módulo autenticación. Ver docs/api.md (contrato) y docs/decisiones.md (reglas)."""
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field

from app import config
from app.datos.db import obtener_conexion
from app.dependencias import SQL_USUARIO, usuario_sin_restriccion
from app.seguridad import cerrar_sesion, hashear_password, iniciar_sesion, verificar_password
from app.servicios import auth as intentos

router = APIRouter(prefix="/api/auth", tags=["autenticación"])

PASSWORD_MINIMA = 8


# ---------------------------------------------------------------------
# Modelos (qué recibe y qué devuelve cada ruta)
# ---------------------------------------------------------------------
class Usuario(BaseModel):
    """Usuario tal como lo devuelve la API (sin hash ni sesion_version)."""
    id: int
    nombre: str
    apellido: str
    email: str
    rol: str
    activo: bool
    area_id: int
    area: str
    debe_cambiar_password: bool
    # Solo lo calcula el listado de usuarios del admin (cuenta nunca activada).
    pendiente: bool = False


class Area(BaseModel):
    id: int
    nombre: str
    activa: bool


class Registro(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    apellido: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str
    area_id: int


class Login(BaseModel):
    email: str
    password: str


class CambioPassword(BaseModel):
    actual: str
    nueva: str


# ---------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------
@router.get("/areas", response_model=list[Area])
def areas_para_registro(conn: psycopg.Connection = Depends(obtener_conexion)):
    """Áreas activas, para el desplegable del formulario de registro."""
    return conn.execute(
        "SELECT id, nombre, activa FROM area WHERE activa ORDER BY nombre"
    ).fetchall()


@router.post("/registro", status_code=status.HTTP_201_CREATED)
def registro(datos: Registro, conn: psycopg.Connection = Depends(obtener_conexion)):
    email = datos.email.lower()
    if not datos.nombre.strip() or not datos.apellido.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Completá nombre y apellido")

    dominio = email.split("@")[1]
    if dominio != config.ALLOWED_EMAIL_DOMAIN:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"Solo se permiten emails de @{config.ALLOWED_EMAIL_DOMAIN}")

    if len(datos.password) < PASSWORD_MINIMA:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"La contraseña debe tener al menos {PASSWORD_MINIMA} caracteres")

    area = conn.execute("SELECT id FROM area WHERE id = %s AND activa", (datos.area_id,)).fetchone()
    if area is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El área elegida no existe o no está activa")

    repetido = conn.execute("SELECT id FROM usuario WHERE email = %s", (email,)).fetchone()
    if repetido is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una cuenta con ese email")

    # La cuenta nace inactiva (valor por defecto de la tabla): la activa el admin.
    conn.execute(
        "INSERT INTO usuario (nombre, apellido, email, password_hash, area_id) "
        "VALUES (%s, %s, %s, %s, %s)",
        (datos.nombre.strip(), datos.apellido.strip(), email,
         hashear_password(datos.password), datos.area_id),
    )
    return {"mensaje": "Cuenta creada. Un administrador debe activarla."}


@router.post("/login", response_model=Usuario)
def login(datos: Login, request: Request, conn: psycopg.Connection = Depends(obtener_conexion)):
    email = datos.email.strip().lower()

    if intentos.esta_bloqueado(email):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            "Demasiados intentos fallidos. Probá de nuevo en 15 minutos.")

    fila = conn.execute("SELECT id, password_hash FROM usuario WHERE email = %s", (email,)).fetchone()
    # Mismo mensaje si el email no existe o la contraseña está mal, para no
    # revelar qué emails tienen cuenta.
    if fila is None or not verificar_password(datos.password, fila["password_hash"]):
        intentos.registrar_fallo(email)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email o contraseña incorrectos")

    intentos.limpiar_fallos(email)
    usuario = conn.execute(SQL_USUARIO, (fila["id"],)).fetchone()
    if not usuario["activo"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "La cuenta no está activa. Un administrador debe activarla.")

    iniciar_sesion(request, usuario)
    return usuario


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, usuario: dict = Depends(usuario_sin_restriccion)):
    cerrar_sesion(request)


@router.get("/yo", response_model=Usuario)
def yo(usuario: dict = Depends(usuario_sin_restriccion)):
    return usuario


@router.post("/cambiar-password", status_code=status.HTTP_204_NO_CONTENT)
def cambiar_password(datos: CambioPassword, request: Request,
                     usuario: dict = Depends(usuario_sin_restriccion),
                     conn: psycopg.Connection = Depends(obtener_conexion)):
    fila = conn.execute("SELECT password_hash FROM usuario WHERE id = %s", (usuario["id"],)).fetchone()
    if not verificar_password(datos.actual, fila["password_hash"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "La contraseña actual es incorrecta")

    if len(datos.nueva) < PASSWORD_MINIMA:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"La nueva contraseña debe tener al menos {PASSWORD_MINIMA} caracteres")

    # Subir sesion_version invalida las sesiones abiertas en otros equipos.
    fila = conn.execute(
        "UPDATE usuario SET password_hash = %s, debe_cambiar_password = false, "
        "sesion_version = sesion_version + 1 "
        "WHERE id = %s RETURNING id, sesion_version",
        (hashear_password(datos.nueva), usuario["id"]),
    ).fetchone()

    # Esta sesión sigue abierta, ahora con la versión nueva.
    iniciar_sesion(request, fila)
