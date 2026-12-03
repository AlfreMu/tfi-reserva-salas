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

// Muestra las reservas como tarjetas: primero las próximas y, si se pidieron,
// las pasadas (o ya canceladas) en una sección aparte.
function dibujarTabla(reservas) {
  const lista = document.getElementById("lista-reservas");
  lista.innerHTML = "";

  const proximas = reservas.filter(function (r) { return r.estado === "confirmada" && reservaNoEmpezo(r); });
  const resto = reservas.filter(function (r) { return !proximas.includes(r); });

  if (proximas.length === 0) {
    const vacio = document.createElement("div");
    vacio.className = "vacio caja";
    vacio.innerHTML = '<p>No tenés reservas próximas.</p><a href="grilla.html">Reservar una sala</a>';
    lista.appendChild(vacio);
  }
  for (const reserva of proximas) {
    lista.appendChild(crearTarjeta(reserva));
  }

  if (resto.length > 0) {
    const titulo = document.createElement("h2");
    titulo.className = "titulo-seccion";
    titulo.textContent = "Pasadas y canceladas";
    lista.appendChild(titulo);
    for (const reserva of resto) {
      lista.appendChild(crearTarjeta(reserva));
    }
  }
}

function crearTarjeta(reserva) {
  const tarjeta = document.createElement("article");
  tarjeta.className = "tarjeta-reserva";
  if (reserva.estado === "cancelada") {
    tarjeta.className = "tarjeta-reserva cancelada";
  } else if (!reservaNoEmpezo(reserva)) {
    tarjeta.className = "tarjeta-reserva pasada";
  }

  // Columna 1: cuándo ("Mañana" / "02/12" y el horario).
  const cuando = document.createElement("div");
  cuando.className = "tarjeta-cuando";
  cuando.textContent = nombreDelDia(reserva.inicio);
  const horario = document.createElement("span");
  horario.textContent = formatearHora(reserva.inicio) + " a " + formatearHora(reserva.fin);
  cuando.appendChild(horario);
  tarjeta.appendChild(cuando);

  // Columna 2: qué y dónde.
  const datos = document.createElement("div");
  const titulo = document.createElement("div");
  titulo.className = "tarjeta-titulo";
  titulo.textContent = reserva.titulo;
  const detalle = document.createElement("div");
  detalle.className = "texto-suave";
  detalle.textContent = nombreDeSala(reserva.sala) + " · " + reserva.participantes + " personas";
  if (reserva.estado === "cancelada") {
    detalle.textContent = detalle.textContent + " · Cancelada: " + reserva.motivo_cancelacion;
  }
  datos.appendChild(titulo);
  datos.appendChild(detalle);
  tarjeta.appendChild(datos);

  // Columna 3: acción (solo si todavía se puede cancelar).
  const acciones = document.createElement("div");
  acciones.className = "acciones";
  if (reserva.estado === "confirmada" && reservaNoEmpezo(reserva)) {
    acciones.appendChild(crearBoton("Cancelar", function () {
      abrirVentanaCancelar(reserva);
    }, "boton-peligro boton-chico"));
  }
  tarjeta.appendChild(acciones);
  return tarjeta;
}

// "Hoy", "Mañana" o la fecha "02/12/2026".
function nombreDelDia(inicio) {
  const fecha = inicio.slice(0, 10);
  if (fecha === hoyEnArgentina()) {
    return "Hoy";
  }
  if (fecha === sumarDias(hoyEnArgentina(), 1)) {
    return "Mañana";
  }
  return formatearFecha(inicio);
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
    mostrarAviso("Reserva cancelada.");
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
