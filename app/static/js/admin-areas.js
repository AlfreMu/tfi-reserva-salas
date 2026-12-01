// Administración de áreas (admin-areas.html): alta, edición y activar/desactivar.

const formularioArea = document.getElementById("formulario-area");

async function cargarAreas() {
  try {
    const areas = await llamarApi("GET", "/api/areas?todas=true");
    dibujarTabla(areas);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(areas) {
  const cuerpo = document.getElementById("tabla-areas");
  cuerpo.innerHTML = "";
  if (areas.length === 0) {
    mostrarTablaVacia(cuerpo, 3, "Todavía no hay áreas cargadas.");
    return;
  }

  for (const area of areas) {
    const fila = document.createElement("tr");
    agregarCelda(fila, area.nombre);
    agregarCelda(fila, area.activa ? "Activa" : "Inactiva");

    const botones = document.createElement("div");
    botones.className = "botones";
    botones.appendChild(crearBoton("Editar", function () {
      empezarEdicion(area);
    }, "boton-secundario boton-chico"));
    if (area.activa) {
      botones.appendChild(crearBoton("Desactivar", function () {
        cambiarEstado(area, false);
      }, "boton-peligro boton-chico"));
    } else {
      botones.appendChild(crearBoton("Activar", function () {
        cambiarEstado(area, true);
      }, "boton-chico"));
    }
    agregarCelda(fila, "").appendChild(botones);

    if (!area.activa) {
      fila.className = "estado-cancelada";
    }
    cuerpo.appendChild(fila);
  }
}

function empezarEdicion(area) {
  document.getElementById("area-id").value = area.id;
  document.getElementById("area-nombre").value = area.nombre;
  document.getElementById("titulo-formulario").textContent = "Editar área";
  document.getElementById("boton-guardar").textContent = "Guardar cambios";
  document.getElementById("boton-cancelar-edicion").hidden = false;
  document.getElementById("area-nombre").focus();
}

function terminarEdicion() {
  formularioArea.reset();
  document.getElementById("area-id").value = "";
  document.getElementById("titulo-formulario").textContent = "Nueva área";
  document.getElementById("boton-guardar").textContent = "Agregar área";
  document.getElementById("boton-cancelar-edicion").hidden = true;
}

async function guardarArea(evento) {
  evento.preventDefault();
  ocultarMensaje();

  const id = document.getElementById("area-id").value;
  const datos = { nombre: document.getElementById("area-nombre").value.trim() };

  try {
    if (id === "") {
      await llamarApi("POST", "/api/areas", datos);
      mostrarMensaje("Se agregó el área " + datos.nombre + ".", "exito");
    } else {
      await llamarApi("PATCH", "/api/areas/" + id, datos);
      mostrarMensaje("Se guardó el área " + datos.nombre + ".", "exito");
    }
    terminarEdicion();
    cargarAreas();
  } catch (error) {
    // Por ejemplo: nombre repetido (409).
    mostrarMensaje(error.message, "error");
  }
}

async function cambiarEstado(area, activa) {
  ocultarMensaje();
  try {
    await llamarApi("PATCH", "/api/areas/" + area.id, { activa: activa });
    if (activa) {
      mostrarMensaje("Se activó el área " + area.nombre + ".", "exito");
    } else {
      mostrarMensaje("Se desactivó el área " + area.nombre + ". Ya no aparece en el registro.", "exito");
    }
    cargarAreas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

formularioArea.addEventListener("submit", guardarArea);
document.getElementById("boton-cancelar-edicion").addEventListener("click", terminarEdicion);

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (usuario) {
    cargarAreas();
  }
}

iniciar();
