"""Registro de acciones administrativas (tabla auditoria)."""
import psycopg


def registrar(conn: psycopg.Connection, usuario_id: int, accion: str, entidad: str,
              entidad_id: int, detalle: str | None = None) -> None:
    conn.execute(
        "INSERT INTO auditoria (usuario_id, accion, entidad, entidad_id, detalle) "
        "VALUES (%s, %s, %s, %s, %s)",
        (usuario_id, accion, entidad, entidad_id, detalle[:255] if detalle else None),
    )


def _texto(valor) -> str:
    if valor is True:
        return "Sí"
    if valor is False:
        return "No"
    if valor is None or valor == "":
        return "(vacío)"
    return str(valor)


def describir_cambios(antes: dict, cambios: dict, etiquetas: dict) -> str:
    """Arma un detalle legible: "Capacidad: 8 → 10; Activa: Sí → No".
    Solo incluye los campos que realmente cambiaron."""
    partes = []
    for campo, nuevo in cambios.items():
        if antes.get(campo) != nuevo:
            partes.append(f"{etiquetas[campo]}: {_texto(antes.get(campo))} → {_texto(nuevo)}")
    return "; ".join(partes)
