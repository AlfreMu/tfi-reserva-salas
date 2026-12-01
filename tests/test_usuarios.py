"""Tests de M2 Usuarios y auditoría (docs/api.md y reglas 4, 5, 19, 20 y 23)."""
from fastapi.testclient import TestClient

from tests.conftest import TEST_URL, crear_usuario, login
from app.datos.db import conectar


def nuevo_cliente() -> TestClient:
    """Otro navegador: sirve para tener la sesión del usuario y la del admin."""
    from app.main import app
    return TestClient(app)


def insertar_reserva(usuario_id: int, cuando: str, sala_id: int = 1, area_id: int = 1) -> int:
    """Inserta una reserva confirmada de una hora directo en la base.
    `cuando` es un intervalo respecto de ahora, por ejemplo '2 days' o
    '-2 days'. Se redondea a la hora para respetar los tramos de 30 minutos."""
    with conectar(TEST_URL) as c:
        fila = c.execute(
            """
            INSERT INTO reserva (sala_id, usuario_id, area_id, titulo, inicio, fin, participantes)
            VALUES (%s, %s, %s, 'Reunión',
                    date_trunc('hour', now() + %s::interval),
                    date_trunc('hour', now() + %s::interval) + interval '1 hour',
                    3)
            RETURNING id
            """,
            (sala_id, usuario_id, area_id, cuando, cuando),
        ).fetchone()
        c.commit()
    return fila["id"]


def leer_reserva(conn, reserva_id: int) -> dict:
    return conn.execute("SELECT * FROM reserva WHERE id = %s", (reserva_id,)).fetchone()


def acciones_auditadas(conn) -> list[str]:
    filas = conn.execute("SELECT accion FROM auditoria ORDER BY id").fetchall()
    return [f["accion"] for f in filas]


# --- Permisos -----------------------------------------------------------

def test_usuarios_sin_sesion(client):
    assert client.get("/api/usuarios").status_code == 401
    assert client.get("/api/auditoria").status_code == 401


def test_usuario_comun_no_puede_administrar(client, usuario_logueado):
    assert client.get("/api/usuarios").status_code == 403
    assert client.patch(f"/api/usuarios/{usuario_logueado['id']}", json={"rol": "admin"}).status_code == 403
    assert client.post(f"/api/usuarios/{usuario_logueado['id']}/restablecer-password").status_code == 403
    assert client.get("/api/auditoria").status_code == 403


# --- Listar -------------------------------------------------------------

def test_listar_usuarios_y_filtros(client, admin_logueado):
    crear_usuario("ana@crea.org.ar", area_id=2)
    crear_usuario("beto@crea.org.ar", activo=False, area_id=3)

    r = client.get("/api/usuarios")
    assert r.status_code == 200
    assert len(r.json()) == 3
    assert "sesion_version" not in r.json()[0]

    emails = [u["email"] for u in client.get("/api/usuarios?activo=false").json()]
    assert emails == ["beto@crea.org.ar"]

    emails = [u["email"] for u in client.get("/api/usuarios?activo=true").json()]
    assert sorted(emails) == ["admin@crea.org.ar", "ana@crea.org.ar"]

    emails = [u["email"] for u in client.get("/api/usuarios?area_id=2").json()]
    assert emails == ["ana@crea.org.ar"]

    # q busca en nombre, apellido o email, sin distinguir mayúsculas.
    emails = [u["email"] for u in client.get("/api/usuarios?q=BETO").json()]
    assert emails == ["beto@crea.org.ar"]
    assert len(client.get("/api/usuarios?q=apellido").json()) == 3
    assert client.get("/api/usuarios?q=nadie").json() == []


# --- Activar y desactivar -----------------------------------------------

def test_activar_cuenta_nueva(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar", activo=False)
    otro = nuevo_cliente()
    assert login(otro, "ana@crea.org.ar").status_code == 403

    r = client.patch(f"/api/usuarios/{u['id']}", json={"activo": True})
    assert r.status_code == 200
    assert r.json()["activo"] is True
    assert login(otro, "ana@crea.org.ar").status_code == 200
    assert acciones_auditadas(conn) == ["activar_usuario"]


def test_modificar_usuario_inexistente(client, admin_logueado):
    assert client.patch("/api/usuarios/999", json={"activo": True}).status_code == 404


def test_modificar_con_rol_invalido(client, admin_logueado):
    u = crear_usuario("ana@crea.org.ar")
    assert client.patch(f"/api/usuarios/{u['id']}", json={"rol": "jefe"}).status_code == 422


def test_desactivar_invalida_la_sesion(client, admin_logueado):
    u = crear_usuario("ana@crea.org.ar")
    otro = nuevo_cliente()
    assert login(otro, "ana@crea.org.ar").status_code == 200
    assert otro.get("/api/auth/yo").status_code == 200

    r = client.patch(f"/api/usuarios/{u['id']}", json={"activo": False})
    assert r.status_code == 200
    assert r.json()["activo"] is False
    assert otro.get("/api/auth/yo").status_code == 401
    assert login(otro, "ana@crea.org.ar").status_code == 403


def test_desactivar_cancela_reservas_futuras_y_no_las_pasadas(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar")
    futura = insertar_reserva(u["id"], "2 days")
    pasada = insertar_reserva(u["id"], "-2 days")
    # Una reserva futura de otra persona no se toca.
    otra = crear_usuario("beto@crea.org.ar")
    ajena = insertar_reserva(otra["id"], "3 days")

    r = client.patch(f"/api/usuarios/{u['id']}", json={"activo": False})
    assert r.status_code == 200

    fila = leer_reserva(conn, futura)
    assert fila["estado"] == "cancelada"
    assert fila["motivo_cancelacion"] == "Usuario dado de baja"
    assert fila["cancelada_por"] == admin_logueado["id"]
    assert fila["cancelada_en"] is not None

    assert leer_reserva(conn, pasada)["estado"] == "confirmada"
    assert leer_reserva(conn, ajena)["estado"] == "confirmada"

    auditoria = conn.execute("SELECT * FROM auditoria").fetchone()
    assert auditoria["accion"] == "desactivar_usuario"
    assert auditoria["usuario_id"] == admin_logueado["id"]
    assert auditoria["entidad"] == "usuario"
    assert auditoria["entidad_id"] == u["id"]
    assert auditoria["detalle"] == "Reservas futuras canceladas: 1"


def test_desactivar_dos_veces_no_vuelve_a_auditar(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar")
    client.patch(f"/api/usuarios/{u['id']}", json={"activo": False})
    client.patch(f"/api/usuarios/{u['id']}", json={"activo": False})
    assert acciones_auditadas(conn) == ["desactivar_usuario"]


def test_admin_no_puede_desactivarse(client, admin_logueado):
    r = client.patch(f"/api/usuarios/{admin_logueado['id']}", json={"activo": False})
    assert r.status_code == 400
    assert client.get("/api/auth/yo").status_code == 200


def test_admin_no_puede_quitarse_el_rol(client, admin_logueado, conn):
    r = client.patch(f"/api/usuarios/{admin_logueado['id']}", json={"rol": "usuario"})
    assert r.status_code == 400
    assert client.get("/api/auth/yo").json()["rol"] == "admin"
    assert acciones_auditadas(conn) == []


def test_admin_puede_cambiar_su_propia_area(client, admin_logueado):
    r = client.patch(f"/api/usuarios/{admin_logueado['id']}", json={"area_id": 3})
    assert r.status_code == 200
    assert r.json()["area_id"] == 3


# --- Rol y área ---------------------------------------------------------

def test_cambiar_rol_invalida_la_sesion(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar")
    otro = nuevo_cliente()
    login(otro, "ana@crea.org.ar")
    assert otro.get("/api/usuarios").status_code == 403

    r = client.patch(f"/api/usuarios/{u['id']}", json={"rol": "admin"})
    assert r.status_code == 200
    assert r.json()["rol"] == "admin"
    # La sesión vieja dejó de valer; al volver a entrar ya es admin.
    assert otro.get("/api/auth/yo").status_code == 401
    assert login(otro, "ana@crea.org.ar").status_code == 200
    assert otro.get("/api/usuarios").status_code == 200

    auditoria = conn.execute("SELECT * FROM auditoria").fetchone()
    assert auditoria["accion"] == "cambiar_rol"
    assert auditoria["detalle"] == "Usuario → Administrador"


def test_cambiar_area_conserva_el_area_de_las_reservas(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar", area_id=1)
    reserva = insertar_reserva(u["id"], "2 days", area_id=1)
    otro = nuevo_cliente()
    login(otro, "ana@crea.org.ar")

    r = client.patch(f"/api/usuarios/{u['id']}", json={"area_id": 2})
    assert r.status_code == 200
    assert r.json()["area_id"] == 2
    assert r.json()["area"] == "Comunicación"
    assert leer_reserva(conn, reserva)["area_id"] == 1
    # Cambiar el área no cierra la sesión.
    assert otro.get("/api/auth/yo").status_code == 200
    assert acciones_auditadas(conn) == ["cambiar_area"]


def test_cambiar_a_area_inexistente_o_inactiva(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar")
    assert client.patch(f"/api/usuarios/{u['id']}", json={"area_id": 999}).status_code == 400
    conn.execute("UPDATE area SET activa = false WHERE id = 2")
    conn.commit()
    assert client.patch(f"/api/usuarios/{u['id']}", json={"area_id": 2}).status_code == 400


def test_varios_cambios_juntos(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar", activo=False)
    r = client.patch(f"/api/usuarios/{u['id']}", json={"activo": True, "rol": "admin", "area_id": 4})
    assert r.status_code == 200
    assert r.json()["activo"] is True
    assert r.json()["rol"] == "admin"
    assert r.json()["area_id"] == 4
    assert acciones_auditadas(conn) == ["activar_usuario", "cambiar_rol", "cambiar_area"]


# --- Restablecer contraseña ---------------------------------------------

def test_restablecer_password(client, admin_logueado, conn):
    u = crear_usuario("ana@crea.org.ar")
    otro = nuevo_cliente()
    assert login(otro, "ana@crea.org.ar").status_code == 200

    r = client.post(f"/api/usuarios/{u['id']}/restablecer-password")
    assert r.status_code == 200
    temporal = r.json()["password_temporal"]
    assert len(temporal) >= 8

    # La sesión abierta se cerró y la contraseña vieja ya no sirve.
    assert otro.get("/api/auth/yo").status_code == 401
    assert login(otro, "ana@crea.org.ar").status_code == 401

    # Con la temporal entra, pero debe cambiarla.
    r = login(otro, "ana@crea.org.ar", temporal)
    assert r.status_code == 200
    assert r.json()["debe_cambiar_password"] is True
    r = otro.post("/api/auth/cambiar-password", json={"actual": temporal, "nueva": "Propia.Clave1"})
    assert r.status_code == 204
    assert otro.get("/api/auth/yo").json()["debe_cambiar_password"] is False

    assert acciones_auditadas(conn) == ["restablecer_password"]


def test_restablecer_password_usuario_inexistente(client, admin_logueado):
    assert client.post("/api/usuarios/999/restablecer-password").status_code == 404


# --- Auditoría ----------------------------------------------------------

def test_auditoria_lista_las_acciones(client, admin_logueado):
    u = crear_usuario("ana@crea.org.ar", activo=False)
    client.patch(f"/api/usuarios/{u['id']}", json={"activo": True})
    client.post(f"/api/usuarios/{u['id']}/restablecer-password")

    r = client.get("/api/auditoria")
    assert r.status_code == 200
    filas = r.json()
    assert len(filas) == 2
    # La más nueva primero.
    assert filas[0]["accion"] == "restablecer_password"
    assert filas[1]["accion"] == "activar_usuario"
    assert filas[0]["usuario"] == "Nombre Apellido"
    assert filas[0]["entidad"] == "usuario"
    assert filas[0]["entidad_id"] == u["id"]
    assert set(filas[0].keys()) == {"id", "usuario", "accion", "entidad", "entidad_id", "detalle", "objeto", "creado_en"}
    # Fecha en hora de Argentina.
    assert filas[0]["creado_en"].endswith("-03:00")


def test_auditoria_respeta_el_limite(client, admin_logueado):
    u = crear_usuario("ana@crea.org.ar")
    for _ in range(3):
        client.post(f"/api/usuarios/{u['id']}/restablecer-password")
    assert len(client.get("/api/auditoria?limite=2").json()) == 2
    assert client.get("/api/auditoria?limite=0").status_code == 422
