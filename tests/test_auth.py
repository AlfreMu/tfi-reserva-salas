"""Tests de M1 Autenticación (docs/api.md y reglas 1 a 8 de docs/decisiones.md)."""
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.servicios.auth import intentos_fallidos
from tests.conftest import PASSWORD, crear_usuario, login

DATOS_REGISTRO = {
    "nombre": "Juan",
    "apellido": "Pérez",
    "email": "juan@crea.org.ar",
    "password": "Clave.Segura1",
    "area_id": 1,
}


def nuevo_cliente() -> TestClient:
    """Otro navegador: sirve para tener dos sesiones a la vez."""
    from app.main import app
    return TestClient(app)


# --- Áreas para el registro --------------------------------------------

def test_areas_publicas_solo_activas(client, conn):
    conn.execute("UPDATE area SET activa = false WHERE nombre = 'Sistemas'")
    conn.commit()
    r = client.get("/api/auth/areas")
    assert r.status_code == 200
    nombres = [a["nombre"] for a in r.json()]
    assert "Sistemas" not in nombres
    assert "Comunicación" in nombres
    assert set(r.json()[0].keys()) == {"id", "nombre", "activa"}


# --- Registro -----------------------------------------------------------

def test_registro_crea_cuenta_inactiva(client, conn):
    r = client.post("/api/auth/registro", json=DATOS_REGISTRO)
    assert r.status_code == 201
    assert r.json() == {"mensaje": "Cuenta creada. Un administrador debe activarla."}
    fila = conn.execute("SELECT * FROM usuario WHERE email = 'juan@crea.org.ar'").fetchone()
    assert fila["activo"] is False
    assert fila["rol"] == "usuario"
    assert fila["password_hash"] != "Clave.Segura1"


def test_registro_normaliza_email_a_minusculas(client, conn):
    datos = dict(DATOS_REGISTRO, email="Juan.Perez@CREA.org.ar")
    assert client.post("/api/auth/registro", json=datos).status_code == 201
    fila = conn.execute("SELECT email FROM usuario").fetchone()
    assert fila["email"] == "juan.perez@crea.org.ar"


def test_registro_email_repetido_aunque_cambien_mayusculas(client):
    assert client.post("/api/auth/registro", json=DATOS_REGISTRO).status_code == 201
    datos = dict(DATOS_REGISTRO, email="JUAN@crea.org.ar")
    r = client.post("/api/auth/registro", json=datos)
    assert r.status_code == 409


def test_registro_rechaza_dominio_ajeno(client, conn):
    datos = dict(DATOS_REGISTRO, email="juan@gmail.com")
    r = client.post("/api/auth/registro", json=datos)
    assert r.status_code == 400
    assert conn.execute("SELECT count(*) AS n FROM usuario").fetchone()["n"] == 0


def test_registro_rechaza_subdominio_parecido(client):
    datos = dict(DATOS_REGISTRO, email="juan@crea.org.ar.falso.com")
    assert client.post("/api/auth/registro", json=datos).status_code == 400


def test_registro_password_corta(client):
    datos = dict(DATOS_REGISTRO, password="1234567")
    assert client.post("/api/auth/registro", json=datos).status_code == 400


def test_registro_area_inexistente_o_inactiva(client, conn):
    assert client.post("/api/auth/registro", json=dict(DATOS_REGISTRO, area_id=999)).status_code == 400
    conn.execute("UPDATE area SET activa = false WHERE id = 2")
    conn.commit()
    assert client.post("/api/auth/registro", json=dict(DATOS_REGISTRO, area_id=2)).status_code == 400


def test_registro_email_mal_formado(client):
    datos = dict(DATOS_REGISTRO, email="no-es-un-email")
    assert client.post("/api/auth/registro", json=datos).status_code == 422


# --- Login --------------------------------------------------------------

def test_login_correcto_devuelve_usuario(client):
    crear_usuario("ana@crea.org.ar", area_id=2)
    r = login(client, "ana@crea.org.ar")
    assert r.status_code == 200
    usuario = r.json()
    assert usuario["email"] == "ana@crea.org.ar"
    assert usuario["area"] == "Comunicación"
    assert usuario["debe_cambiar_password"] is False
    # No se filtran datos internos.
    assert "password_hash" not in usuario
    assert "sesion_version" not in usuario


def test_login_ignora_mayusculas_del_email(client):
    crear_usuario("ana@crea.org.ar")
    assert login(client, "  ANA@Crea.org.ar ").status_code == 200


def test_login_password_incorrecta(client):
    crear_usuario("ana@crea.org.ar")
    assert login(client, "ana@crea.org.ar", "otra-clave").status_code == 401


def test_login_email_inexistente(client):
    assert login(client, "nadie@crea.org.ar").status_code == 401


def test_login_cuenta_inactiva(client):
    assert client.post("/api/auth/registro", json=DATOS_REGISTRO).status_code == 201
    r = login(client, "juan@crea.org.ar", "Clave.Segura1")
    assert r.status_code == 403
    # Y no queda una sesión abierta.
    assert client.get("/api/auth/yo").status_code == 401


def test_login_cuenta_inactiva_con_password_mala_da_401(client):
    crear_usuario("ana@crea.org.ar", activo=False)
    assert login(client, "ana@crea.org.ar", "otra-clave").status_code == 401


def test_limite_de_intentos_bloquea_al_sexto(client):
    crear_usuario("ana@crea.org.ar")
    for _ in range(5):
        assert login(client, "ana@crea.org.ar", "mala").status_code == 401
    # Bloqueado aunque ahora la contraseña sea la correcta.
    assert login(client, "ana@crea.org.ar").status_code == 429
    # El bloqueo es por email: otra cuenta puede entrar.
    crear_usuario("beto@crea.org.ar")
    assert login(client, "beto@crea.org.ar").status_code == 200


def test_limite_de_intentos_cuenta_mayusculas_como_el_mismo_email(client):
    crear_usuario("ana@crea.org.ar")
    for _ in range(5):
        login(client, "ANA@crea.org.ar", "mala")
    assert login(client, "ana@crea.org.ar").status_code == 429


def test_limite_de_intentos_se_libera_a_los_15_minutos(client):
    crear_usuario("ana@crea.org.ar")
    for _ in range(5):
        login(client, "ana@crea.org.ar", "mala")
    # Simulamos que los fallos fueron hace 16 minutos.
    hace_16 = datetime.now() - timedelta(minutes=16)
    intentos_fallidos["ana@crea.org.ar"] = [hace_16] * 5
    assert login(client, "ana@crea.org.ar").status_code == 200


def test_login_correcto_reinicia_el_contador(client):
    crear_usuario("ana@crea.org.ar")
    for _ in range(4):
        login(client, "ana@crea.org.ar", "mala")
    assert login(client, "ana@crea.org.ar").status_code == 200
    for _ in range(4):
        login(client, "ana@crea.org.ar", "mala")
    assert login(client, "ana@crea.org.ar").status_code == 200


# --- Sesión: yo y logout ------------------------------------------------

def test_yo_sin_sesion(client):
    assert client.get("/api/auth/yo").status_code == 401


def test_yo_devuelve_el_usuario_logueado(client, usuario_logueado):
    r = client.get("/api/auth/yo")
    assert r.status_code == 200
    assert r.json()["id"] == usuario_logueado["id"]
    assert "debe_cambiar_password" in r.json()


def test_logout_cierra_la_sesion(client):
    # Usa el login real: la cookie la pone el servidor y el logout la borra.
    crear_usuario("ana@crea.org.ar")
    assert login(client, "ana@crea.org.ar").status_code == 200
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/yo").status_code == 401


def test_logout_sin_sesion(client):
    assert client.post("/api/auth/logout").status_code == 401


def test_cookie_manipulada_no_sirve(client):
    client.cookies.set("sesion", "cualquier-cosa")
    assert client.get("/api/auth/yo").status_code == 401


# --- Cambiar contraseña -------------------------------------------------

def test_cambiar_password_correcto(client, usuario_logueado, conn):
    r = client.post("/api/auth/cambiar-password", json={"actual": PASSWORD, "nueva": "Nueva.Clave9"})
    assert r.status_code == 204
    # La sesión actual sigue abierta con la versión nueva.
    assert client.get("/api/auth/yo").status_code == 200
    fila = conn.execute("SELECT sesion_version FROM usuario WHERE id = %s",
                        (usuario_logueado["id"],)).fetchone()
    assert fila["sesion_version"] == 1
    # La contraseña vieja ya no sirve y la nueva sí.
    otro = nuevo_cliente()
    assert login(otro, "ana@crea.org.ar").status_code == 401
    assert login(otro, "ana@crea.org.ar", "Nueva.Clave9").status_code == 200


def test_cambiar_password_cierra_las_otras_sesiones(client, usuario_logueado):
    otro = nuevo_cliente()
    assert login(otro, "ana@crea.org.ar").status_code == 200
    r = client.post("/api/auth/cambiar-password", json={"actual": PASSWORD, "nueva": "Nueva.Clave9"})
    assert r.status_code == 204
    assert otro.get("/api/auth/yo").status_code == 401


def test_cambiar_password_actual_incorrecta(client, usuario_logueado):
    r = client.post("/api/auth/cambiar-password", json={"actual": "mala", "nueva": "Nueva.Clave9"})
    assert r.status_code == 400


def test_cambiar_password_nueva_debil(client, usuario_logueado):
    r = client.post("/api/auth/cambiar-password", json={"actual": PASSWORD, "nueva": "corta"})
    assert r.status_code == 400


def test_cambiar_password_sin_sesion(client):
    r = client.post("/api/auth/cambiar-password", json={"actual": PASSWORD, "nueva": "Nueva.Clave9"})
    assert r.status_code == 401


# --- Debe cambiar la contraseña -----------------------------------------

def test_debe_cambiar_password_bloquea_las_demas_rutas(client):
    crear_usuario("jefa@crea.org.ar", rol="admin", debe_cambiar_password=True)
    r = login(client, "jefa@crea.org.ar")
    assert r.status_code == 200
    assert r.json()["debe_cambiar_password"] is True

    # Solo yo, logout y cambiar-password: el resto responde 403.
    assert client.get("/api/auth/yo").status_code == 200
    assert client.get("/api/usuarios").status_code == 403
    assert client.get("/api/auditoria").status_code == 403

    r = client.post("/api/auth/cambiar-password", json={"actual": PASSWORD, "nueva": "Nueva.Clave9"})
    assert r.status_code == 204
    assert client.get("/api/auth/yo").json()["debe_cambiar_password"] is False
    assert client.get("/api/usuarios").status_code == 200


def test_debe_cambiar_password_puede_cerrar_sesion(client):
    crear_usuario("ana@crea.org.ar", debe_cambiar_password=True)
    login(client, "ana@crea.org.ar")
    assert client.post("/api/auth/logout").status_code == 204


# --- Revisión final: casos borde ----------------------------------------

def test_registro_nombre_en_blanco(client):
    datos = dict(DATOS_REGISTRO, nombre="   ")
    assert client.post("/api/auth/registro", json=datos).status_code == 400


def test_admin_inicial_normaliza_el_email(conn, monkeypatch):
    from app import config
    from app.servicios.inicial import crear_admin_inicial
    monkeypatch.setattr(config, "ADMIN_EMAIL", " Admin@CREA.org.ar ")
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "Clave.Inicial1")
    crear_admin_inicial(conn)
    fila = conn.execute("SELECT email, rol FROM usuario WHERE rol = 'admin'").fetchone()
    assert fila["email"] == "admin@crea.org.ar"


def test_admin_inicial_fuera_del_dominio_no_se_crea(conn, monkeypatch):
    from app import config
    from app.servicios.inicial import crear_admin_inicial
    monkeypatch.setattr(config, "ADMIN_EMAIL", "admin@gmail.com")
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "Clave.Inicial1")
    crear_admin_inicial(conn)
    assert conn.execute("SELECT 1 FROM usuario WHERE rol = 'admin'").fetchone() is None
