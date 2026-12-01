"""Punto de entrada: una sola aplicación que sirve la API y el frontend."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app import config
from app.datos.db import conectar
from app.rutas import areas, auth, reservas, salas, usuarios
from app.servicios.inicial import crear_admin_inicial


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    with conectar() as conn:
        crear_admin_inicial(conn)
    yield


app = FastAPI(
    title="Reserva de Salas",
    description="API del sistema de reserva de salas de reunión.",
    version="1.0.0",
    lifespan=ciclo_de_vida,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=config.SECRET_KEY,
    session_cookie="sesion",
    max_age=60 * 60 * 12,  # 12 horas
    same_site="lax",
    https_only=config.COOKIE_SEGURA,
)

app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(areas.router)
app.include_router(salas.router)
app.include_router(reservas.router)


@app.get("/health", tags=["sistema"])
def health() -> dict:
    with conectar() as conn:
        conn.execute("SELECT 1")
    return {"estado": "ok"}


# El frontend estático se sirve en la raíz. Va al final para no tapar /api.
app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
