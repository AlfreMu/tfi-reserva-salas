// Pantalla "Mis reservas" (mis-reservas.html): listado de las reservas propias
// y cancelación con motivo (solo si todavía no empezaron).

const casillaPasadas = document.getElementById("incluir-pasadas");
const ventanaCancelar = document.getElementById("ventana-cancelar");

// Reserva que se está por cancelar (la elige el botón "Cancelar").
let reservaACancelar = null;

async function cargarReservas() {
  let ruta = "/api/reservas/mias";
  if (casillaPasadas.checked) {
    ruta = ruta + "?incluir_pasadas=true";
  }

  try {
    const reservas = await llamarApi("GET", ruta);
    dibujarTabla(reservas);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(reservas) {
  const cuerpo = document.getElementById("tabla-reservas");
  cuerpo.innerHTML = "";
  if (reservas.length === 0) {
    mostrarTablaVacia(cuerpo, 7, "No tenés reservas.");
    return;
  }

  for (const reserva of reservas) {
    const fila = document.createElement("tr");
    agregarCelda(fila, formatearFecha(reserva.inicio));
    agregarCelda(fila, formatearHora(reserva.inicio) + " a " + formatearHora(reserva.fin));
    agregarCelda(fila, reserva.sala);
    agregarCelda(fila, reserva.titulo);
    agregarCelda(fila, reserva.participantes);
    agregarCelda(fila, textoEstado(reserva));

    const celdaAccion = agregarCelda(fila, "");
    if (reserva.estado === "confirmada" && reservaNoEmpezo(reserva)) {
      celdaAccion.appendChild(crearBoton("Cancelar", function () {
        abrirVentanaCancelar(reserva);
      }, "boton-peligro boton-chico"));
    }

    if (reserva.estado === "cancelada") {
      fila.className = "estado-cancelada";
    }
    cuerpo.appendChild(fila);
  }
}

// "Confirmada", o "Cancelada: motivo".
function textoEstado(reserva) {
  if (reserva.estado === "cancelada") {
    return "Cancelada: " + reserva.motivo_cancelacion;
  }
  return "Confirmada";
}

function abrirVentanaCancelar(reserva) {
  reservaACancelar = reserva;
  document.getElementById("formulario-cancelar").reset();
  document.getElementById("mensaje-cancelar").hidden = true;
  document.getElementById("detalle-cancelar").textContent =
    reserva.titulo + " · " + reserva.sala + " · " + formatearFecha(reserva.inicio) +
    " de " + formatearHora(reserva.inicio) + " a " + formatearHora(reserva.fin);
  ventanaCancelar.showModal();
}

async function confirmarCancelacion(evento) {
  evento.preventDefault();
  const motivo = document.getElementById("motivo").value.trim();

  try {
    await llamarApi("POST", "/api/reservas/" + reservaACancelar.id + "/cancelar", { motivo: motivo });
    ventanaCancelar.close();
    mostrarMensaje("La reserva se canceló.", "exito");
    cargarReservas();
  } catch (error) {
    const mensaje = document.getElementById("mensaje-cancelar");
    mensaje.textContent = error.message;
    mensaje.hidden = false;
  }
}

casillaPasadas.addEventListener("change", cargarReservas);
document.getElementById("formulario-cancelar").addEventListener("submit", confirmarCancelacion);
document.getElementById("boton-cerrar-cancelar").addEventListener("click", function () {
  ventanaCancelar.close();
});

async function iniciar() {
  const usuario = await iniciarPagina(false);
  if (usuario) {
    cargarReservas();
  }
}

iniciar();
