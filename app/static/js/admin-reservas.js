// Administración de reservas (admin-reservas.html): listado con filtros y
// cancelación de cualquier reserva que todavía no empezó.

const ventanaCancelar = document.getElementById("ventana-cancelar");

// Reserva que se está por cancelar (la elige el botón "Cancelar").
let reservaACancelar = null;

// Carga las opciones de los filtros de sala y de responsable.
async function cargarFiltros() {
  const salas = await llamarApi("GET", "/api/salas?todas=true");
  const filtroSala = document.getElementById("filtro-sala");
  for (const sala of salas) {
    agregarOpcion(filtroSala, sala.id, sala.nombre);
  }

  const usuarios = await llamarApi("GET", "/api/usuarios");
  const filtroUsuario = document.getElementById("filtro-usuario");
  for (const usuario of usuarios) {
    agregarOpcion(filtroUsuario, usuario.id, usuario.apellido + ", " + usuario.nombre);
  }
}

async function cargarReservas() {
  // URLSearchParams arma el "?clave=valor&..." con los filtros que tengan valor.
  const parametros = new URLSearchParams();
  agregarFiltro(parametros, "desde", "filtro-desde");
  agregarFiltro(parametros, "hasta", "filtro-hasta");
  agregarFiltro(parametros, "sala_id", "filtro-sala");
  agregarFiltro(parametros, "usuario_id", "filtro-usuario");
  agregarFiltro(parametros, "estado", "filtro-estado");

  try {
    const reservas = await llamarApi("GET", "/api/reservas?" + parametros.toString());
    dibujarTabla(reservas);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// Agrega el parámetro solo si el campo del formulario no está vacío.
function agregarFiltro(parametros, nombre, idCampo) {
  const valor = document.getElementById(idCampo).value;
  if (valor !== "") {
    parametros.append(nombre, valor);
  }
}

function dibujarTabla(reservas) {
  const cuerpo = document.getElementById("tabla-reservas");
  cuerpo.innerHTML = "";
  if (reservas.length === 0) {
    mostrarTablaVacia(cuerpo, 9, "No hay reservas con esos filtros.");
    return;
  }

  for (const reserva of reservas) {
    const fila = document.createElement("tr");
    agregarCelda(fila, formatearFecha(reserva.inicio));
    agregarCelda(fila, formatearHora(reserva.inicio) + " a " + formatearHora(reserva.fin));
    agregarCelda(fila, reserva.sala);
    agregarCelda(fila, reserva.titulo);
    agregarCelda(fila, reserva.responsable);
    agregarCelda(fila, reserva.area);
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
  etiquetarTabla(cuerpo.closest("table"));
}

// "Confirmada", o "Cancelada el dd/mm/aaaa: motivo".
function textoEstado(reserva) {
  if (reserva.estado !== "cancelada") {
    return "Confirmada";
  }
  let texto = "Cancelada";
  if (reserva.cancelada_en) {
    texto = texto + " el " + formatearFechaHora(reserva.cancelada_en);
  }
  return texto + ": " + reserva.motivo_cancelacion;
}

function abrirVentanaCancelar(reserva) {
  reservaACancelar = reserva;
  document.getElementById("formulario-cancelar").reset();
  document.getElementById("mensaje-cancelar").hidden = true;
  document.getElementById("detalle-cancelar").textContent =
    reserva.titulo + " · " + reserva.sala + " · " + formatearFecha(reserva.inicio) +
    " de " + formatearHora(reserva.inicio) + " a " + formatearHora(reserva.fin) +
    " · Responsable: " + reserva.responsable;
  ventanaCancelar.showModal();
}

async function confirmarCancelacion(evento) {
  evento.preventDefault();
  const motivo = document.getElementById("motivo").value.trim();

  try {
    await llamarApi("POST", "/api/reservas/" + reservaACancelar.id + "/cancelar", { motivo: motivo });
    ventanaCancelar.close();
    mostrarAviso("Reserva cancelada.");
    cargarReservas();
  } catch (error) {
    const mensaje = document.getElementById("mensaje-cancelar");
    mensaje.textContent = error.message;
    mensaje.hidden = false;
  }
}

document.getElementById("formulario-filtros").addEventListener("submit", function (evento) {
  evento.preventDefault();
  ocultarMensaje();
  cargarReservas();
});
document.getElementById("formulario-cancelar").addEventListener("submit", confirmarCancelacion);
document.getElementById("boton-cerrar-cancelar").addEventListener("click", function () {
  ventanaCancelar.close();
});

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (!usuario) {
    return;
  }
  // Por defecto se muestran las reservas desde hoy.
  document.getElementById("filtro-desde").value = hoyEnArgentina();
  try {
    await cargarFiltros();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
  cargarReservas();
}

iniciar();
