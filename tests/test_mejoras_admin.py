"""Eliminar salas y áreas sin historial, auditoría legible y cuentas pendientes."""
from datetime import date, timedelta

from tests.conftest import crear_usuario

MANANA = (date.today() + timedelta(days=2)).isoformat()


def _reservar(client, sala_id=1):
    r = client.post("/api/reservas", json={"sala_id": sala_id, "fecha": MANANA, "hora_inicio": "10:00",
                                          "hora_fin": "11:00", "titulo": "Reunión", "participantes": 2})
    assert r.status_code == 201, r.text


def test_eliminar_sala_sin_reservas(client, admin_logueado):
    sala = client.post("/api/salas", json={"nombre": "Sala de prueba", "capacidad": 4}).json()
    assert client.delete(f"/api/salas/{sala['id']}").status_code == 204
    nombres = [s["nombre"] for s in client.get("/api/salas?todas=true").json()]
    assert "Sala de prueba" not in nombres


def test_no_se_elimina_sala_con_reservas(client, admin_logueado):
    _reservar(client, sala_id=1)
    r = client.delete("/api/salas/1")
    assert r.status_code == 409
    assert "historial" in r.json()["detail"]


def test_eliminar_area_sin_uso(client, admin_logueado):
    area = client.post("/api/areas", json={"nombre": "Área nueva"}).json()
    assert client.delete(f"/api/areas/{area['id']}").status_code == 204


def test_no_se_elimina_area_con_usuarios(client, admin_logueado):
    # El admin de la fixture pertenece al área 1.
    r = client.delete("/api/areas/1")
    assert r.status_code == 409
    assert "historial" in r.json()["detail"]


def test_eliminar_requiere_admin(client, usuario_logueado):
    assert client.delete("/api/salas/2").status_code == 403
    assert client.delete("/api/areas/2").status_code == 403


def test_auditoria_muestra_nombres_y_detalle_legible(client, admin_logueado):
    sala = client.post("/api/salas", json={"nombre": "Sala Auditada", "capacidad": 4}).json()
    client.patch(f"/api/salas/{sala['id']}", json={"capacidad": 6, "activa": False})
    registros = client.get("/api/auditoria").json()
    ultimo = registros[0]
    assert ultimo["accion"] == "modificar_sala"
    assert ultimo["objeto"] == "Sala Auditada"
    assert "Capacidad: 4 → 6" in ultimo["detalle"]
    assert "Activa: Sí → No" in ultimo["detalle"]


def test_auditoria_de_sala_eliminada_conserva_el_nombre(client, admin_logueado):
    sala = client.post("/api/salas", json={"nombre": "Sala Efímera", "capacidad": 4}).json()
    client.delete(f"/api/salas/{sala['id']}")
    ultimo = client.get("/api/auditoria").json()[0]
    assert ultimo["accion"] == "eliminar_sala"
    assert ultimo["objeto"] is None
    assert ultimo["detalle"] == "Sala «Sala Efímera»"


def test_modificar_sin_cambios_no_audita(client, admin_logueado):
    client.patch("/api/areas/2", json={"nombre": "Comunicación"})
    assert client.get("/api/auditoria").json() == []


def test_cuenta_nueva_figura_pendiente_y_primera(client, admin_logueado):
    crear_usuario("baja@crea.org.ar", activo=True)
    client.post("/api/auth/registro", json={"nombre": "Nueva", "apellido": "Zeta", "email": "nueva@crea.org.ar",
                                            "password": "Clave.Larga1", "area_id": 2})
    baja = [u for u in client.get("/api/usuarios").json() if u["email"] == "baja@crea.org.ar"][0]
    client.patch(f"/api/usuarios/{baja['id']}", json={"activo": False})

    usuarios = client.get("/api/usuarios").json()
    assert usuarios[0]["email"] == "nueva@crea.org.ar"
    assert usuarios[0]["pendiente"] is True
    dada_de_baja = [u for u in usuarios if u["email"] == "baja@crea.org.ar"][0]
    # Inactiva pero ya activada antes: no es pendiente.
    assert dada_de_baja["activo"] is False and dada_de_baja["pendiente"] is False


def test_cambio_de_area_se_audita_con_nombres(client, admin_logueado):
    u = crear_usuario("pepe@crea.org.ar", area_id=1)
    client.patch(f"/api/usuarios/{u['id']}", json={"area_id": 2})
    ultimo = client.get("/api/auditoria").json()[0]
    assert ultimo["accion"] == "cambiar_area"
    assert ultimo["detalle"] == "Administración → Comunicación"
