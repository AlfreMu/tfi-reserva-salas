"""Tests de M3 Áreas y M4 Salas."""
from datetime import datetime, timedelta

from app import config
from tests.conftest import abrir_sesion, crear_usuario


def pasado_manana() -> str:
    hoy = datetime.now(config.TZ_NEGOCIO).date()
    return (hoy + timedelta(days=2)).isoformat()


def reservar(client, sala_id: int, participantes: int, hora_inicio="09:00", hora_fin="10:00"):
    return client.post("/api/reservas", json={
        "sala_id": sala_id, "fecha": pasado_manana(), "hora_inicio": hora_inicio,
        "hora_fin": hora_fin, "titulo": "Reunión", "participantes": participantes,
    })


def ultima_auditoria(conn) -> dict:
    return conn.execute("SELECT * FROM auditoria ORDER BY id DESC LIMIT 1").fetchone()


# --- Áreas -----------------------------------------------------------------

def test_listar_areas_sin_sesion_da_401(client):
    assert client.get("/api/areas").status_code == 401


def test_listar_areas_devuelve_las_activas(client, usuario_logueado):
    r = client.get("/api/areas")
    assert r.status_code == 200
    assert len(r.json()) == 4
    assert {"id", "nombre", "activa"} == set(r.json()[0])


def test_admin_crea_area_y_queda_auditada(client, admin_logueado, conn):
    r = client.post("/api/areas", json={"nombre": "  Recursos Humanos  "})
    assert r.status_code == 201
    assert r.json()["nombre"] == "Recursos Humanos"
    assert r.json()["activa"] is True
    fila = ultima_auditoria(conn)
    assert fila["accion"] == "crear_area" and fila["usuario_id"] == admin_logueado["id"]


def test_area_con_nombre_repetido_sin_importar_mayusculas_da_409(client, admin_logueado):
    r = client.post("/api/areas", json={"nombre": "COMUNICACIÓN"})
    assert r.status_code == 409


def test_usuario_comun_no_puede_crear_area(client, usuario_logueado):
    assert client.post("/api/areas", json={"nombre": "Nueva"}).status_code == 403


def test_admin_desactiva_area_y_solo_la_ve_con_todas(client, admin_logueado, conn):
    r = client.patch("/api/areas/4", json={"activa": False})
    assert r.status_code == 200
    assert r.json() == {"id": 4, "nombre": "Técnica", "activa": False}
    assert ultima_auditoria(conn)["accion"] == "modificar_area"
    assert len(client.get("/api/areas").json()) == 3
    assert len(client.get("/api/areas?todas=true").json()) == 4


def test_usuario_comun_no_ve_areas_inactivas_aunque_pida_todas(client, admin_logueado):
    client.patch("/api/areas/4", json={"activa": False})
    abrir_sesion(client, crear_usuario("pepe@crea.org.ar"))
    assert len(client.get("/api/areas?todas=true").json()) == 3


def test_renombrar_area_a_un_nombre_existente_da_409(client, admin_logueado):
    assert client.patch("/api/areas/1", json={"nombre": "sistemas"}).status_code == 409


def test_modificar_area_inexistente_da_404(client, admin_logueado):
    assert client.patch("/api/areas/999", json={"nombre": "X"}).status_code == 404


# --- Salas -----------------------------------------------------------------

def test_listar_salas_filtra_por_capacidad(client, usuario_logueado):
    r = client.get("/api/salas?capacidad_min=20")
    assert r.status_code == 200
    assert sorted(s["nombre"] for s in r.json()) == ["Pablo Hary", "Sala 510"]


def test_admin_crea_sala(client, admin_logueado, conn):
    r = client.post("/api/salas", json={"nombre": "Sala Nueva", "capacidad": 6, "ubicacion": "2.º piso"})
    assert r.status_code == 201
    assert r.json() == {"id": r.json()["id"], "nombre": "Sala Nueva", "capacidad": 6,
                        "ubicacion": "2.º piso", "equipamiento": None, "activa": True}
    assert ultima_auditoria(conn)["accion"] == "crear_sala"


def test_sala_con_nombre_repetido_sin_importar_mayusculas_da_409(client, admin_logueado):
    r = client.post("/api/salas", json={"nombre": "pablo hary", "capacidad": 6})
    assert r.status_code == 409


def test_sala_con_capacidad_cero_da_422(client, admin_logueado):
    assert client.post("/api/salas", json={"nombre": "X", "capacidad": 0}).status_code == 422


def test_usuario_comun_no_puede_crear_ni_modificar_salas(client, usuario_logueado):
    assert client.post("/api/salas", json={"nombre": "X", "capacidad": 4}).status_code == 403
    assert client.patch("/api/salas/1", json={"capacidad": 4}).status_code == 403


def test_modificar_sala(client, admin_logueado, conn):
    r = client.patch("/api/salas/3", json={"capacidad": 14, "equipamiento": "TV"})
    assert r.status_code == 200
    assert r.json()["capacidad"] == 14
    assert r.json()["equipamiento"] == "TV"
    assert r.json()["nombre"] == "301 Marcelo Foulon"  # lo que no se envía no cambia
    assert ultima_auditoria(conn)["accion"] == "modificar_sala"


def test_modificar_sala_inexistente_da_404(client, admin_logueado):
    assert client.patch("/api/salas/999", json={"capacidad": 4}).status_code == 404


def test_renombrar_sala_a_un_nombre_existente_da_409(client, admin_logueado):
    assert client.patch("/api/salas/1", json={"nombre": "SALA 510"}).status_code == 409


def test_bajar_capacidad_debajo_de_una_reserva_futura_se_rechaza(client, admin_logueado, conn):
    # Sala 3 tiene capacidad 12: se reserva para 10 personas.
    assert reservar(client, 3, participantes=10).status_code == 201
    r = client.patch("/api/salas/3", json={"capacidad": 8})
    assert r.status_code == 400
    assert conn.execute("SELECT capacidad FROM sala WHERE id = 3").fetchone()["capacidad"] == 12
    # Bajarla hasta los participantes de la reserva sí se puede.
    assert client.patch("/api/salas/3", json={"capacidad": 10}).status_code == 200


def test_desactivar_sala_cancela_sus_reservas_futuras(client, admin_logueado, conn):
    reserva = reservar(client, 3, participantes=4).json()
    otra_sala = reservar(client, 4, participantes=4).json()

    r = client.patch("/api/salas/3", json={"activa": False})
    assert r.status_code == 200
    assert r.json()["activa"] is False

    cancelada = conn.execute("SELECT * FROM reserva WHERE id = %s", (reserva["id"],)).fetchone()
    assert cancelada["estado"] == "cancelada"
    assert cancelada["motivo_cancelacion"] == "Sala dada de baja"
    assert cancelada["cancelada_por"] == admin_logueado["id"]
    intacta = conn.execute("SELECT estado FROM reserva WHERE id = %s", (otra_sala["id"],)).fetchone()
    assert intacta["estado"] == "confirmada"
    assert "reservas futuras canceladas: 1" in ultima_auditoria(conn)["detalle"]


def test_sala_inactiva_solo_la_ve_el_admin_con_todas(client, admin_logueado):
    client.patch("/api/salas/3", json={"activa": False})
    assert len(client.get("/api/salas").json()) == 11
    assert len(client.get("/api/salas?todas=true").json()) == 12
    abrir_sesion(client, crear_usuario("pepe@crea.org.ar"))
    assert len(client.get("/api/salas?todas=true").json()) == 11
