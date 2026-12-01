// Pantalla principal (grilla.html): disponibilidad de salas por tramos de
// 30 minutos y formulario para reservar.

const campoFecha = document.getElementById("fecha");
const ventanaReserva = document.getElementById("ventana-reserva");
const formularioReserva = document.getElementById("formulario-reserva");

// Última respuesta de /api/disponibilidad (se usa al armar el formulario).
let disponibilidad = null;

// Capacidad mínima elegida con los botones "Personas" ("" = todas).
let capacidadMinima = "";

// Primer tramo tocado para reservar un rango: { sala, tramo, boton }.
let seleccion = null;


// ---------- Grilla ----------

async function cargarGrilla() {
  ocultarMensaje();
  seleccion = null;
  document.getElementById("dia-elegido").textContent = fechaEnPalabras(campoFecha.value);
  let ruta = "/api/disponibilidad?fecha=" + campoFecha.value;
  if (capacidadMinima !== "") {
    ruta = ruta + "&capacidad_min=" + capacidadMinima;
  }

  try {
    disponibilidad = await llamarApi("GET", ruta);
    dibujarGrilla();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarGrilla() {
  dibujarEncabezado();

  const cuerpo = document.querySelector("#grilla tbody");
  cuerpo.innerHTML = "";
  if (disponibilidad.salas.length === 0) {
    mostrarTablaVacia(cuerpo, disponibilidad.tramos.length + 1,
      "No hay salas que cumplan el filtro.");
    return;
  }
  for (const sala of disponibilidad.salas) {
    cuerpo.appendChild(crearFilaSala(sala));
  }
}

// Primera fila: "Sala" y luego un encabezado por cada tramo (09:00, 09:30...).
function dibujarEncabezado() {
  const encabezado = document.querySelector("#grilla thead");
  encabezado.innerHTML = "";
  const fila = document.createElement("tr");

  const columnaSala = document.createElement("th");
  columnaSala.className = "columna-sala";
  columnaSala.textContent = "Sala";
  fila.appendChild(columnaSala);

  for (const tramo of disponibilidad.tramos) {
    const columna = document.createElement("th");
    columna.textContent = tramo;
    if (esTramoActual(tramo)) {
      columna.className = "ahora";
      columna.title = "Ahora";
    }
    fila.appendChild(columna);
  }
  encabezado.appendChild(fila);
}

// Una fila por sala. Cada reserva ocupa una sola celda que abarca todos sus
// tramos (colSpan); los tramos libres son botones para reservar.
function crearFilaSala(sala) {
  const fila = document.createElement("tr");
  fila.appendChild(crearCeldaSala(sala));

  const tramos = disponibilidad.tramos;
  let i = 0;
  while (i < tramos.length) {
    const reserva = buscarReservaEnTramo(sala, tramos[i]);
    if (reserva) {
      const cantidad = contarTramosDeReserva(reserva, i);
      fila.appendChild(crearCeldaOcupada(reserva, cantidad));
      i = i + cantidad;
    } else {
      fila.appendChild(crearCeldaLibre(sala, tramos[i]));
      i = i + 1;
    }
  }
  return fila;
}

function crearCeldaSala(sala) {
  const celda = document.createElement("th");
  celda.scope = "row";
  celda.className = "columna-sala";
  celda.textContent = sala.nombre;

  const detalle = document.createElement("span");
  detalle.className = "sala-detalle";
  detalle.textContent = sala.capacidad + " personas";
  if (sala.ubicacion) {
    detalle.textContent = detalle.textContent + " · " + sala.ubicacion;
  }
  celda.appendChild(detalle);
  if (sala.equipamiento) {
    celda.title = sala.equipamiento;
  }
  return celda;
}

// Devuelve la reserva que ocupa ese tramo, o null si está libre.
// Las horas "HH:MM" se pueden comparar como texto.
function buscarReservaEnTramo(sala, tramo) {
  for (const reserva of sala.reservas) {
    if (reserva.hora_inicio <= tramo && tramo < reserva.hora_fin) {
      return reserva;
    }
  }
  return null;
}

// Cuántos tramos ocupa la reserva, contando desde la posición "desde".
function contarTramosDeReserva(reserva, desde) {
  const tramos = disponibilidad.tramos;
  let hasta = desde;
  while (hasta < tramos.length && tramos[hasta] < reserva.hora_fin) {
    hasta = hasta + 1;
  }
  return hasta - desde;
}

function crearCeldaOcupada(reserva, cantidadDeTramos) {
  const celda = document.createElement("td");
  celda.colSpan = cantidadDeTramos;
  celda.className = "tramo-ocupado";
  if (reserva.propia) {
    celda.className = "tramo-ocupado tramo-propio";
  }

  const titulo = document.createElement("span");
  titulo.className = "reserva-titulo";
  titulo.textContent = reserva.titulo;
  celda.appendChild(titulo);

  const responsable = document.createElement("span");
  responsable.className = "reserva-responsable";
  if (reserva.propia) {
    responsable.textContent = "Tu reserva";
  } else {
    responsable.textContent = reserva.responsable + " · " + reserva.area;
  }
  celda.appendChild(responsable);

  // Texto completo al pasar el mouse (por si no entra en la celda).
  celda.title = reserva.hora_inicio + " a " + reserva.hora_fin + " · " +
    reserva.titulo + " · " + reserva.responsable + " (" + reserva.area + ")";
  return celda;
}

function crearCeldaLibre(sala, tramo) {
  const celda = document.createElement("td");
  if (tramoYaPaso(tramo)) {
    celda.className = "tramo-pasado";
    celda.title = "Horario pasado";
    return celda;
  }

  celda.className = "tramo-libre";
  if (esTramoActual(tramo)) {
    celda.className = "tramo-libre ahora";
  }
  const boton = crearBoton("+", function () {
    tocarTramoLibre(sala, tramo, boton);
  });
  boton.setAttribute("aria-label", "Reservar " + sala.nombre + " a las " + tramo);
  celda.appendChild(boton);
  return celda;
}

// Tramo que contiene la hora actual (solo si se está mirando el día de hoy).
function esTramoActual(tramo) {
  if (disponibilidad.fecha !== hoyEnArgentina()) {
    return false;
  }
  const ahora = horaActualEnArgentina();
  const siguiente = sumarMediaHora(tramo);
  return tramo <= ahora && ahora < siguiente;
}

// "09:30" -> "10:00"
function sumarMediaHora(hora) {
  let horas = Number(hora.slice(0, 2));
  let minutos = Number(hora.slice(3, 5)) + 30;
  if (minutos === 60) {
    horas = horas + 1;
    minutos = 0;
  }
  return String(horas).padStart(2, "0") + ":" + String(minutos).padStart(2, "0");
}

// Reservar un rango con dos toques:
// - primer toque: marca el tramo de inicio;
// - segundo toque en la misma sala y más tarde: abre el formulario con ese rango;
// - segundo toque en el mismo tramo: reserva media hora.
function tocarTramoLibre(sala, tramo, boton) {
  if (seleccion && seleccion.sala.id === sala.id && tramo >= seleccion.tramo) {
    const inicio = seleccion.tramo;
    limpiarSeleccion();
    abrirFormularioReserva(sala, inicio, sumarMediaHora(tramo));
    return;
  }
  limpiarSeleccion();
  seleccion = { sala: sala, tramo: tramo, boton: boton };
  boton.classList.add("seleccionado");
  document.getElementById("ayuda-seleccion").textContent =
    sala.nombre + " desde las " + tramo + ": tocá el último tramo que querés reservar (o el mismo para media hora).";
}

function limpiarSeleccion() {
  if (seleccion) {
    seleccion.boton.classList.remove("seleccionado");
  }
  seleccion = null;
  document.getElementById("ayuda-seleccion").textContent =
    "Tocá un tramo libre para empezar; tocá otro de la misma sala para elegir hasta qué hora.";
}

// Un tramo ya pasó si la fecha es anterior a hoy, o si es hoy y la hora ya pasó.
function tramoYaPaso(tramo) {
  const hoy = hoyEnArgentina();
  if (disponibilidad.fecha < hoy) {
    return true;
  }
  return disponibilidad.fecha === hoy && tramo < horaActualEnArgentina();
}


// ---------- Formulario de reserva ----------

function abrirFormularioReserva(sala, tramo, horaFin) {
  document.getElementById("mensaje-reserva").hidden = true;
  formularioReserva.reset();

  // Salas que se ven en la grilla.
  const selectorSala = document.getElementById("reserva-sala");
  selectorSala.innerHTML = "";
  for (const unaSala of disponibilidad.salas) {
    agregarOpcion(selectorSala, unaSala.id,
      unaSala.nombre + " (hasta " + unaSala.capacidad + " personas)");
  }
  selectorSala.value = sala.id;
  actualizarCapacidad();

  document.getElementById("reserva-fecha").value = disponibilidad.fecha;

  // "Desde" ofrece los tramos; "Hasta" los mismos corridos media hora,
  // terminando en la hora de cierre.
  const horasInicio = disponibilidad.tramos;
  const horasFin = disponibilidad.tramos.slice(1).concat(disponibilidad.cierre);
  llenarSelectorDeHoras(document.getElementById("reserva-inicio"), horasInicio);
  llenarSelectorDeHoras(document.getElementById("reserva-fin"), horasFin);

  const posicion = horasInicio.indexOf(tramo);
  document.getElementById("reserva-inicio").value = tramo;
  document.getElementById("reserva-fin").value = horaFin || horasFin[posicion];

  ventanaReserva.showModal();
  document.getElementById("reserva-titulo").focus();
}

function llenarSelectorDeHoras(selector, horas) {
  selector.innerHTML = "";
  for (const hora of horas) {
    agregarOpcion(selector, hora, hora);
  }
}

// Ajusta el máximo de participantes según la sala elegida.
function actualizarCapacidad() {
  const salaId = Number(document.getElementById("reserva-sala").value);
  const sala = disponibilidad.salas.find(function (unaSala) {
    return unaSala.id === salaId;
  });
  document.getElementById("reserva-participantes").max = sala.capacidad;
  document.getElementById("ayuda-capacidad").textContent =
    "Capacidad de la sala: " + sala.capacidad + " personas.";
}

function mostrarErrorReserva(texto) {
  const mensaje = document.getElementById("mensaje-reserva");
  mensaje.textContent = texto;
  mensaje.hidden = false;
}

async function confirmarReserva(evento) {
  evento.preventDefault();

  const datos = {
    sala_id: Number(document.getElementById("reserva-sala").value),
    fecha: document.getElementById("reserva-fecha").value,
    hora_inicio: document.getElementById("reserva-inicio").value,
    hora_fin: document.getElementById("reserva-fin").value,
    titulo: document.getElementById("reserva-titulo").value.trim(),
    participantes: Number(document.getElementById("reserva-participantes").value),
  };

  if (datos.hora_fin <= datos.hora_inicio) {
    mostrarErrorReserva("La hora de fin tiene que ser posterior a la de inicio.");
    return;
  }

  try {
    const reserva = await llamarApi("POST", "/api/reservas", datos);
    ventanaReserva.close();
    campoFecha.value = datos.fecha;
    await cargarGrilla();
    mostrarAviso("Reserva creada: " + reserva.sala + ", " + formatearFecha(reserva.inicio) +
      " de " + formatearHora(reserva.inicio) + " a " + formatearHora(reserva.fin) + ".");
  } catch (error) {
    // 409 (sala ocupada) o 400 (regla de negocio): mostramos el texto de la API.
    mostrarErrorReserva(error.message);
  }
}


// ---------- Eventos e inicio ----------

// Cambia de día con las flechas (dias = -1 o +1) o vuelve a hoy (dias = 0).
function cambiarDia(dias) {
  if (dias === 0) {
    campoFecha.value = hoyEnArgentina();
  } else {
    campoFecha.value = sumarDias(campoFecha.value, dias);
  }
  cargarGrilla();
}

document.getElementById("dia-anterior").addEventListener("click", function () { cambiarDia(-1); });
document.getElementById("dia-siguiente").addEventListener("click", function () { cambiarDia(1); });
document.getElementById("dia-hoy").addEventListener("click", function () { cambiarDia(0); });
campoFecha.addEventListener("change", cargarGrilla);

// Botones de capacidad: se marca el elegido y se vuelve a cargar la grilla.
for (const chip of document.querySelectorAll(".chip")) {
  chip.addEventListener("click", function () {
    for (const otro of document.querySelectorAll(".chip")) {
      otro.setAttribute("aria-pressed", "false");
    }
    chip.setAttribute("aria-pressed", "true");
    capacidadMinima = chip.dataset.capacidad;
    cargarGrilla();
  });
}
document.getElementById("reserva-sala").addEventListener("change", actualizarCapacidad);
formularioReserva.addEventListener("submit", confirmarReserva);
document.getElementById("boton-cerrar-reserva").addEventListener("click", function () {
  ventanaReserva.close();
});

async function iniciar() {
  const usuario = await iniciarPagina(false);
  if (!usuario) {
    return;
  }
  campoFecha.value = hoyEnArgentina();
  cargarGrilla();
}

iniciar();
