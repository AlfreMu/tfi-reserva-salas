"""Tests de M5 Disponibilidad y M6 Reservas.

Cubren los "Casos de prueba obligatorios de reservas" de docs/decisiones.md.
Las fechas se calculan desde hoy para que los tests no envejezcan.
"""
import threading
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import config
from tests.conftest import abrir_sesion, crear_usuario

SALA = 3  # "301 Marcelo Foulon", capacidad 12


def hoy():
    return datetime.now(config.TZ_NEGOCIO).date()


def dentro_de(dias: int) -> str:
    return (hoy() + timedelta(days=dias)).isoformat()


def reservar(client, hora_inicio="09:00", hora_fin="10:00", fecha=None, sala_id=SALA, participantes=4):
    return client.post("/api/reservas", json={
        "sala_id": sala_id, "fecha": fecha or dentro_de(2), "hora_inicio": hora_inicio,
        "hora_fin": hora_fin, "titulo": "Reunión de equipo", "participantes": participantes,
    })


def insertar_reserva(conn, usuario_id: int, inicio: datetime, fin: datetime, sala_id=SALA) -> int:
    """Inserta directo en la base (sirve para reservas pasadas o en curso,
    que la API no permite crear)."""
    fila = conn.execute(
        "INSERT INTO reserva (sala_id, usuario_id, area_id, titulo, inicio, fin, participantes) "
        "VALUES (%s, %s, 1, 'Reunión anterior', %s, %s, 2) RETURNING id",
        (sala_id, usuario_id, inicio, fin),
    ).fetchone()
    conn.commit()
    return fila["id"]


def cancelar(client, reserva_id: int, motivo="Se suspendió la reunión"):
    return client.post(f"/api/reservas/{reserva_id}/cancelar", json={"motivo": motivo})


def confirmadas(conn) -> int:
    return conn.execute("SELECT count(*) AS n FROM reserva WHERE estado = 'confirmada'").fetchone()["n"]


# --- Crear reservas ----------------------------------------------------------

def test_reserva_valida(client, usuario_logueado):
    r = reservar(client, "09:00", "10:30")
    assert r.status_code == 201
    reserva = r.json()
    assert reserva["estado"] == "confirmada"
    assert reserva["sala"] == "301 Marcelo Foulon"
    assert reserva["usuario_id"] == usuario_logueado["id"]
    assert reserva["responsable"] == "Nombre Apellido"
    assert reserva["area"] == "Administración"
    assert reserva["inicio"] == f"{dentro_de(2)}T09:00:00-03:00"
    assert reserva["fin"] == f"{dentro_de(2)}T10:30:00-03:00"
    assert reserva["cancelada_en"] is None


def test_reserva_sin_sesion_da_401(client):
    assert reservar(client).status_code == 401


def test_reserva_superpuesta_se_rechaza(client, usuario_logueado, conn):
    assert reservar(client, "09:00", "10:30").status_code == 201
    abrir_sesion(client, crear_usuario("pepe@crea.org.ar"))
    r = reservar(client, "10:00", "11:00")
    assert r.status_code == 409
    assert r.json()["detail"] == "La sala ya está reservada en ese horario"
    assert confirmadas(conn) == 1


def test_reserva_contigua_se_acepta(client, usuario_logueado):
    assert reservar(client, "09:00", "10:00").status_code == 201
    assert reservar(client, "10:00", "11:00").status_code == 201


def test_mismo_horario_en_otra_sala_se_acepta(client, usuario_logueado):
    assert reservar(client, "09:00", "10:00", sala_id=3).status_code == 201
    assert reservar(client, "09:00", "10:00", sala_id=4).status_code == 201


def test_se_puede_reservar_un_horario_que_quedo_libre_por_cancelacion(client, usuario_logueado):
    reserva = reservar(client).json()
    assert cancelar(client, reserva["id"]).status_code == 200
    assert reservar(client).status_code == 201


def test_dos_reservas_simultaneas_solo_una_queda_confirmada(conn):
    """Dos usuarios, cada uno con su cliente (y su conexión a la base),
    piden la misma sala y horario a la vez. La barrera hace que los dos
    hilos envíen el pedido al mismo tiempo. Se repite en varios horarios."""
    from app.main import app
    usuarios = [crear_usuario("uno@crea.org.ar"), crear_usuario("dos@crea.org.ar")]

    for hora in ["09:00", "10:00", "11:00", "12:00", "13:00"]:
        hora_fin = f"{int(hora[:2]) + 1:02d}:00"
        barrera = threading.Barrier(2)
        codigos = []

        def pedir_reserva(usuario):
            with TestClient(app) as cliente:
                abrir_sesion(cliente, usuario)
                barrera.wait()
                codigos.append(reservar(cliente, hora, hora_fin).status_code)

        hilos = [threading.Thread(target=pedir_reserva, args=(u,)) for u in usuarios]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join()

        assert sorted(codigos) == [201, 409]

    assert confirmadas(conn) == 5


def test_fuera_del_horario_de_uso_se_rechaza(client, usuario_logueado):
    assert reservar(client, "08:30", "09:30").status_code == 400
    assert reservar(client, "17:30", "18:30").status_code == 400
    # Los bordes del horario sí se aceptan.
    assert reservar(client, "17:00", "18:00").status_code == 201


def test_en_el_pasado_se_rechaza(client, usuario_logueado):
    r = reservar(client, fecha=dentro_de(-1))
    assert r.status_code == 400
    assert r.json()["detail"] == "No se puede reservar en el pasado"


def test_mas_alla_de_la_anticipacion_maxima_se_rechaza(client, usuario_logueado):
    assert reservar(client, fecha=dentro_de(config.ANTICIPACION_MAX_DIAS + 1)).status_code == 400
    assert reservar(client, fecha=dentro_de(config.ANTICIPACION_MAX_DIAS)).status_code == 201


def test_tramo_invalido_se_rechaza(client, usuario_logueado):
    assert reservar(client, "09:15", "10:00").status_code == 400
    assert reservar(client, "09:00", "09:45").status_code == 400


def test_fin_antes_del_inicio_se_rechaza(client, usuario_logueado):
    assert reservar(client, "10:00", "09:00").status_code == 400
    assert reservar(client, "10:00", "10:00").status_code == 400


def test_hora_con_formato_invalido_da_422(client, usuario_logueado):
    assert reservar(client, "nueve", "10:00").status_code == 422


def test_participantes_sobre_la_capacidad_se_rechaza(client, usuario_logueado):
    assert reservar(client, participantes=13).status_code == 400
    assert reservar(client, participantes=12).status_code == 201


def test_sala_inactiva_se_rechaza(client, usuario_logueado, conn):
    conn.execute("UPDATE sala SET activa = false WHERE id = %s", (SALA,))
    conn.commit()
    r = reservar(client)
    assert r.status_code == 400
    assert r.json()["detail"] == "La sala no está disponible"


def test_sala_inexistente_da_404(client, usuario_logueado):
    assert reservar(client, sala_id=999).status_code == 404


def test_el_area_de_la_reserva_se_copia_del_usuario(client, usuario_logueado, conn):
    reserva = reservar(client).json()
    # Si después el usuario cambia de área, la reserva conserva la anterior.
    conn.execute("UPDATE usuario SET area_id = 2 WHERE id = %s", (usuario_logueado["id"],))
    conn.commit()
    fila = conn.execute("SELECT area_id FROM reserva WHERE id = %s", (reserva["id"],)).fetchone()
    assert fila["area_id"] == 1


def test_zona_horaria_las_9_de_argentina_se_guardan_como_12_utc(client, usuario_logueado, conn):
    reserva = reservar(client, "09:00", "10:00").json()
    fila = conn.execute(
        "SELECT to_char(inicio AT TIME ZONE 'UTC', 'HH24:MI') AS hora_utc FROM reserva WHERE id = %s",
        (reserva["id"],),
    ).fetchone()
    assert fila["hora_utc"] == "12:00"
    assert reserva["inicio"].endswith("T09:00:00-03:00")


# --- Cancelar ----------------------------------------------------------------

def test_cancelar_reserva_propia_futura(client, usuario_logueado):
    reserva = reservar(client).json()
    r = cancelar(client, reserva["id"])
    assert r.status_code == 200
    assert r.json()["estado"] == "cancelada"
    assert r.json()["cancelada_por"] == usuario_logueado["id"]
    assert r.json()["motivo_cancelacion"] == "Se suspendió la reunión"
    assert r.json()["cancelada_en"].endswith("-03:00")


def test_cancelar_reserva_ajena_se_rechaza(client, usuario_logueado, conn):
    reserva = reservar(client).json()
    abrir_sesion(client, crear_usuario("pepe@crea.org.ar"))
    assert cancelar(client, reserva["id"]).status_code == 403
    assert confirmadas(conn) == 1


def test_admin_puede_cancelar_reserva_ajena_y_queda_auditado(client, usuario_logueado, conn):
    reserva = reservar(client).json()
    admin = crear_usuario("admin@crea.org.ar", rol="admin")
    abrir_sesion(client, admin)
    r = cancelar(client, reserva["id"], "Evento institucional")
    assert r.status_code == 200
    assert r.json()["cancelada_por"] == admin["id"]
    fila = conn.execute("SELECT * FROM auditoria ORDER BY id DESC LIMIT 1").fetchone()
    assert fila["accion"] == "cancelar_reserva" and fila["entidad_id"] == reserva["id"]


def test_cancelar_reserva_pasada_se_rechaza(client, usuario_logueado, conn):
    ayer = datetime.combine(hoy() - timedelta(days=1), datetime.min.time(), config.TZ_NEGOCIO)
    reserva_id = insertar_reserva(conn, usuario_logueado["id"],
                                  ayer.replace(hour=10), ayer.replace(hour=11))
    assert cancelar(client, reserva_id).status_code == 400


def test_cancelar_reserva_en_curso_se_rechaza(client, usuario_logueado, conn):
    ahora = datetime.now(config.TZ_NEGOCIO)
    # Comienzo del tramo de 30 minutos actual: la reserva ya empezó.
    inicio = ahora.replace(minute=ahora.minute // 30 * 30, second=0, microsecond=0)
    reserva_id = insertar_reserva(conn, usuario_logueado["id"], inicio, inicio + timedelta(hours=1))
    r = cancelar(client, reserva_id)
    assert r.status_code == 400
    assert r.json()["detail"] == "No se puede cancelar una reserva que ya empezó"


def test_cancelar_reserva_ya_cancelada_se_rechaza(client, usuario_logueado):
    reserva = reservar(client).json()
    assert cancelar(client, reserva["id"]).status_code == 200
    assert cancelar(client, reserva["id"]).status_code == 400


def test_cancelar_sin_motivo_da_422(client, usuario_logueado):
    reserva = reservar(client).json()
    assert cancelar(client, reserva["id"], "   ").status_code == 422


def test_cancelar_reserva_inexistente_da_404(client, usuario_logueado):
    assert cancelar(client, 999).status_code == 404


def test_desactivar_usuario_cancela_sus_reservas_futuras(client, usuario_logueado, conn):
    reserva = reservar(client).json()
    abrir_sesion(client, crear_usuario("admin@crea.org.ar", rol="admin"))
    r = client.patch(f"/api/usuarios/{usuario_logueado['id']}", json={"activo": False})
    if r.status_code in (404, 405):
        pytest.skip("PATCH /api/usuarios/{id} todavía no está implementado (módulo M2)")
    assert r.status_code == 200
    fila = conn.execute("SELECT estado, motivo_cancelacion FROM reserva WHERE id = %s",
                        (reserva["id"],)).fetchone()
    assert fila["estado"] == "cancelada"
    assert fila["motivo_cancelacion"] == "Usuario dado de baja"


# --- Disponibilidad ------------------------------------------------------------

def test_disponibilidad_muestra_tramos_salas_y_reservas(client, usuario_logueado):
    de_ana = reservar(client, "09:00", "10:30").json()
    abrir_sesion(client, crear_usuario("pepe@crea.org.ar"))
    de_pepe = reservar(client, "11:00", "12:00").json()  # ahora consulta pepe

    r = client.get(f"/api/disponibilidad?fecha={dentro_de(2)}")
    assert r.status_code == 200
    datos = r.json()
    assert datos["fecha"] == dentro_de(2)
    assert datos["apertura"] == "09:00" and datos["cierre"] == "18:00"
    assert len(datos["tramos"]) == 18
    assert datos["tramos"][0] == "09:00" and datos["tramos"][-1] == "17:30"
    assert len(datos["salas"]) == 12

    sala = next(s for s in datos["salas"] if s["id"] == SALA)
    assert sala["reservas"] == [
        {"id": de_ana["id"], "hora_inicio": "09:00", "hora_fin": "10:30",
         "titulo": "Reunión de equipo", "responsable": "Nombre Apellido",
         "area": "Administración", "propia": False},
        {"id": de_pepe["id"], "hora_inicio": "11:00", "hora_fin": "12:00",
         "titulo": "Reunión de equipo", "responsable": "Nombre Apellido",
         "area": "Administración", "propia": True},
    ]


def test_disponibilidad_no_muestra_canceladas_ni_salas_inactivas_ni_otros_dias(client, usuario_logueado, conn):
    reserva = reservar(client, "09:00", "10:00").json()
    cancelar(client, reserva["id"])
    reservar(client, "09:00", "10:00", fecha=dentro_de(3))
    conn.execute("UPDATE sala SET activa = false WHERE id = 1")
    conn.commit()

    datos = client.get(f"/api/disponibilidad?fecha={dentro_de(2)}").json()
    assert len(datos["salas"]) == 11
    assert all(s["reservas"] == [] for s in datos["salas"])


def test_disponibilidad_filtra_por_capacidad(client, usuario_logueado):
    datos = client.get(f"/api/disponibilidad?fecha={dentro_de(2)}&capacidad_min=20").json()
    assert sorted(s["nombre"] for s in datos["salas"]) == ["Pablo Hary", "Sala 510"]


def test_disponibilidad_sin_fecha_da_422(client, usuario_logueado):
    assert client.get("/api/disponibilidad").status_code == 422


# --- Listados ------------------------------------------------------------------

def test_mis_reservas_ordenadas_y_sin_pasadas(client, usuario_logueado, conn):
    tarde = reservar(client, "15:00", "16:00").json()
    temprano = reservar(client, "09:00", "10:00").json()
    ayer = datetime.combine(hoy() - timedelta(days=1), datetime.min.time(), config.TZ_NEGOCIO)
    pasada = insertar_reserva(conn, usuario_logueado["id"], ayer.replace(hour=10), ayer.replace(hour=11))
    abrir_sesion(client, crear_usuario("pepe@crea.org.ar"))
    reservar(client, "11:00", "12:00")  # de otro usuario: no aparece
    abrir_sesion(client, usuario_logueado)

    ids = [r["id"] for r in client.get("/api/reservas/mias").json()]
    assert ids == [temprano["id"], tarde["id"]]
    ids = [r["id"] for r in client.get("/api/reservas/mias?incluir_pasadas=true").json()]
    assert ids == [pasada, temprano["id"], tarde["id"]]


def test_listado_de_reservas_es_solo_para_admin(client, usuario_logueado):
    assert client.get("/api/reservas").status_code == 403


def test_admin_lista_reservas_con_filtros(client, admin_logueado):
    r1 = reservar(client, "09:00", "10:00", sala_id=3).json()
    r2 = reservar(client, "09:00", "10:00", sala_id=4).json()
    r3 = reservar(client, "09:00", "10:00", sala_id=3, fecha=dentro_de(5)).json()
    cancelar(client, r2["id"])

    def ids(consulta=""):
        return [r["id"] for r in client.get(f"/api/reservas{consulta}").json()]

    assert ids() == [r1["id"], r2["id"], r3["id"]]
    assert ids("?sala_id=3") == [r1["id"], r3["id"]]
    assert ids("?estado=cancelada") == [r2["id"]]
    assert ids(f"?desde={dentro_de(3)}") == [r3["id"]]
    assert ids(f"?hasta={dentro_de(2)}") == [r1["id"], r2["id"]]
    assert ids(f"?usuario_id={admin_logueado['id']}&sala_id=4") == [r2["id"]]
    assert ids("?usuario_id=999") == []
    assert client.get("/api/reservas?estado=otra").status_code == 422
