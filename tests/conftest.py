"""Fixtures comunes de los tests.

Los tests corren contra un PostgreSQL real (base `reservas_test`), porque la
regla crítica (no superposición) vive en la base. Antes de cada test se
recrea el esquema desde db/schema.sql y db/seed.sql.

Correr:  docker compose run --rm app pytest
"""
import json
import os
from base64 import b64encode
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner

from app import config
from app.datos.db import conectar
from app.seguridad import hashear_password
from app.servicios.auth import intentos_fallidos

RAIZ = Path(__file__).resolve().parent.parent
TEST_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://reservas:reservas@localhost:5432/reservas_test")
PASSWORD = "Clave.Prueba1"


def _crear_base_si_falta() -> None:
    base, nombre = TEST_URL.rsplit("/", 1)
    with psycopg.connect(f"{base}/postgres", autocommit=True) as admin:
        if not admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", (nombre,)).fetchone():
            admin.execute(f'CREATE DATABASE "{nombre}"')


@pytest.fixture(scope="session", autouse=True)
def _base_de_test():
    _crear_base_si_falta()
    config.DATABASE_URL = TEST_URL
    config.ADMIN_EMAIL = ""  # los tests crean sus propios usuarios
    yield


@pytest.fixture(autouse=True)
def base_limpia():
    with psycopg.connect(TEST_URL, autocommit=True) as c:
        c.execute("DROP SCHEMA public CASCADE")
        c.execute("CREATE SCHEMA public")
        c.execute((RAIZ / "db" / "schema.sql").read_text(encoding="utf-8"))
        c.execute((RAIZ / "db" / "seed.sql").read_text(encoding="utf-8"))
    # El contador de intentos de login vive en memoria: se vacía para que
    # un test no herede los intentos fallidos de otro.
    intentos_fallidos.clear()
    yield


@pytest.fixture
def conn():
    c = conectar(TEST_URL)
    yield c
    c.rollback()
    c.close()


@pytest.fixture
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def crear_usuario(email: str, rol: str = "usuario", activo: bool = True,
                  password: str = PASSWORD, area_id: int = 1,
                  debe_cambiar_password: bool = False) -> dict:
    """Inserta un usuario directo en la base (sin pasar por la API)."""
    with conectar(TEST_URL) as c:
        fila = c.execute(
            "INSERT INTO usuario (nombre, apellido, email, password_hash, area_id, rol, activo, debe_cambiar_password) "
            "VALUES ('Nombre', 'Apellido', %s, %s, %s, %s, %s, %s) RETURNING *",
            (email, hashear_password(password), area_id, rol, activo, debe_cambiar_password),
        ).fetchone()
        c.commit()
    return fila


def login(client: TestClient, email: str, password: str = PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def abrir_sesion(client: TestClient, usuario: dict) -> None:
    """Deja a `client` con la sesión de `usuario` sin pasar por el login.

    Arma la cookie `sesion` igual que SessionMiddleware de Starlette: los datos
    de la sesión en JSON, codificados en base64 y firmados con SECRET_KEY.
    Sirve para probar los demás módulos sin depender de /api/auth/login, y
    para cambiar de usuario dentro de un mismo test."""
    datos = {"uid": usuario["id"], "v": usuario["sesion_version"]}
    firmado = TimestampSigner(config.SECRET_KEY).sign(b64encode(json.dumps(datos).encode()))
    client.cookies.clear()  # borra la sesión anterior, si había
    client.cookies.set("sesion", firmado.decode())


@pytest.fixture
def usuario_logueado(client):
    """Cliente con sesión de un usuario común activo."""
    u = crear_usuario("ana@crea.org.ar")
    abrir_sesion(client, u)
    return u


@pytest.fixture
def admin_logueado(client):
    """Cliente con sesión de un administrador."""
    u = crear_usuario("admin@crea.org.ar", rol="admin")
    abrir_sesion(client, u)
    return u
