// Administración de salas (admin-salas.html): alta, edición y activar/desactivar.

const formularioSala = document.getElementById("formulario-sala");

async function cargarSalas() {
  try {
    const salas = await llamarApi("GET", "/api/salas?todas=true");
    dibujarTabla(salas);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(salas) {
  const cuerpo = document.getElementById("tabla-salas");
  cuerpo.innerHTML = "";
  if (salas.length === 0) {
    mostrarTablaVacia(cuerpo, 6, "Todavía no hay salas cargadas.");
    return;
  }

  for (const sala of salas) {
    const fila = document.createElement("tr");
    agregarCelda(fila, sala.nombre);
    agregarCelda(fila, sala.capacidad);
    agregarCelda(fila, sala.ubicacion || "");
    agregarCelda(fila, sala.equipamiento || "");
    agregarCelda(fila, sala.activa ? "Activa" : "Inactiva");

    const botones = document.createElement("div");
    botones.className = "botones";
    botones.appendChild(crearBoton("Editar", function () {
      empezarEdicion(sala);
    }, "boton-secundario boton-chico"));
    if (sala.activa) {
      botones.appendChild(crearBoton("Desactivar", function () {
        desactivar(sala);
      }, "boton-peligro boton-chico"));
    } else {
      botones.appendChild(crearBoton("Activar", function () {
        cambiarEstado(sala, true);
      }, "boton-chico"));
    }
    agregarCelda(fila, "").appendChild(botones);

    if (!sala.activa) {
      fila.className = "estado-cancelada";
    }
    cuerpo.appendChild(fila);
  }
}

// Pasa los datos de la sala al formulario para editarla.
function empezarEdicion(sala) {
  document.getElementById("sala-id").value = sala.id;
  document.getElementById("sala-nombre").value = sala.nombre;
  document.getElementById("sala-capacidad").value = sala.capacidad;
  document.getElementById("sala-ubicacion").value = sala.ubicacion || "";
  document.getElementById("sala-equipamiento").value = sala.equipamiento || "";
  document.getElementById("titulo-formulario").textContent = "Editar sala";
  document.getElementById("boton-guardar").textContent = "Guardar cambios";
  document.getElementById("boton-cancelar-edicion").hidden = false;
  formularioSala.scrollIntoView();
  document.getElementById("sala-nombre").focus();
}

// Deja el formulario listo para crear una sala nueva.
function terminarEdicion() {
  formularioSala.reset();
  document.getElementById("sala-id").value = "";
  document.getElementById("titulo-formulario").textContent = "Nueva sala";
  document.getElementById("boton-guardar").textContent = "Agregar sala";
  document.getElementById("boton-cancelar-edicion").hidden = true;
}

async function guardarSala(evento) {
  evento.preventDefault();
  ocultarMensaje();

  const id = document.getElementById("sala-id").value;
  const datos = {
    nombre: document.getElementById("sala-nombre").value.trim(),
    capacidad: Number(document.getElementById("sala-capacidad").value),
    ubicacion: document.getElementById("sala-ubicacion").value.trim(),
    equipamiento: document.getElementById("sala-equipamiento").value.trim(),
  };

  try {
    if (id === "") {
      await llamarApi("POST", "/api/salas", datos);
      mostrarMensaje("Se agregó la sala " + datos.nombre + ".", "exito");
    } else {
      await llamarApi("PATCH", "/api/salas/" + id, datos);
      mostrarMensaje("Se guardaron los cambios de " + datos.nombre + ".", "exito");
    }
    terminarEdicion();
    cargarSalas();
  } catch (error) {
    // Por ejemplo: nombre repetido (409) o capacidad menor que una reserva futura (400).
    mostrarMensaje(error.message, "error");
  }
}

function desactivar(sala) {
  const confirmado = confirm("¿Desactivar la sala " + sala.nombre +
    "? Se cancelan todas sus reservas futuras.");
  if (confirmado) {
    cambiarEstado(sala, false);
  }
}

async function cambiarEstado(sala, activa) {
  ocultarMensaje();
  try {
    await llamarApi("PATCH", "/api/salas/" + sala.id, { activa: activa });
    if (activa) {
      mostrarMensaje("Se activó la sala " + sala.nombre + ".", "exito");
    } else {
      mostrarMensaje("Se desactivó la sala " + sala.nombre + " y se cancelaron sus reservas futuras.", "exito");
    }
    cargarSalas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

formularioSala.addEventListener("submit", guardarSala);
document.getElementById("boton-cancelar-edicion").addEventListener("click", terminarEdicion);

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (usuario) {
    cargarSalas();
  }
}

iniciar();
