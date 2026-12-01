// Listado de auditoría (admin-auditoria.html).

async function cargarAuditoria() {
  const limite = document.getElementById("limite").value;
  try {
    const registros = await llamarApi("GET", "/api/auditoria?limite=" + limite);
    dibujarTabla(registros);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(registros) {
  const cuerpo = document.getElementById("tabla-auditoria");
  cuerpo.innerHTML = "";
  if (registros.length === 0) {
    mostrarTablaVacia(cuerpo, 5, "Todavía no hay acciones registradas.");
    return;
  }

  for (const registro of registros) {
    const fila = document.createElement("tr");
    agregarCelda(fila, formatearFechaHora(registro.creado_en));
    agregarCelda(fila, registro.usuario || "Sistema");
    agregarCelda(fila, registro.accion);
    agregarCelda(fila, registro.entidad + " #" + registro.entidad_id);
    agregarCelda(fila, textoDetalle(registro.detalle));
    cuerpo.appendChild(fila);
  }
}

// El detalle puede venir como texto o como objeto: si es objeto lo mostramos como JSON.
function textoDetalle(detalle) {
  if (detalle === null || detalle === undefined) {
    return "";
  }
  if (typeof detalle === "object") {
    return JSON.stringify(detalle);
  }
  return detalle;
}

document.getElementById("formulario-filtros").addEventListener("submit", function (evento) {
  evento.preventDefault();
  ocultarMensaje();
  cargarAuditoria();
});

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (usuario) {
    cargarAuditoria();
  }
}

iniciar();
