from tests.conftest import crear_usuario


def test_health_responde_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok"}


def test_seed_carga_salas_y_no_crea_admin(conn):
    assert conn.execute("SELECT count(*) AS n FROM sala").fetchone()["n"] == 12
    assert conn.execute("SELECT count(*) AS n FROM usuario WHERE rol = 'admin'").fetchone()["n"] == 0


def test_cuenta_nueva_nace_inactiva(conn):
    conn.execute(
        "INSERT INTO usuario (nombre, apellido, email, password_hash, area_id) "
        "VALUES ('A', 'B', 'nuevo@crea.org.ar', 'x', 1)"
    )
    fila = conn.execute("SELECT activo FROM usuario WHERE email = 'nuevo@crea.org.ar'").fetchone()
    assert fila["activo"] is False


def test_helper_crear_usuario(conn):
    u = crear_usuario("pepe@crea.org.ar")
    assert u["activo"] is True and u["rol"] == "usuario"
