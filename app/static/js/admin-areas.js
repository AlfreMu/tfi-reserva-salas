// Administración de áreas (admin-areas.html): alta, edición, activar o
// desactivar, y eliminar (solo si el área no tiene usuarios ni reservas).

const formularioArea = document.getElementById("formulario-area");
const cuerpoTabla = document.getElementById("tabla-areas");

async function cargarAreas() {
  try {
    const areas = await llamarApi("GET", "/api/areas?todas=true");
    dibujarTabla(areas);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(areas) {
  cuerpoTabla.innerHTML = "";
  if (areas.length === 0) {
    mostrarTablaVacia(cuerpoTabla, 3, "Todavía no hay áreas cargadas. Agregá la primera con el formulario.");
    return;
  }

  for (const area of areas) {
    const fila = document.createElement("tr");
    agregarCelda(fila, area.nombre);
    const estado = area.activa ? crearEstado("activo", "Activa") : crearEstado("inactivo", "Inactiva");
    agregarCelda(fila, "").appendChild(estado);

    const acciones = document.createElement("div");
    acciones.className = "acciones";
    acciones.appendChild(crearBoton("Editar", function () {
      empezarEdicion(area);
    }, "boton-secundario boton-chico"));
    if (area.activa) {
      acciones.appendChild(crearBoton("Desactivar", function () {
        cambiarEstado(area, false);
      }, "boton-secundario boton-chico"));
    } else {
      acciones.appendChild(crearBoton("Activar", function () {
        cambiarEstado(area, true);
      }, "boton-chico"));
    }
    acciones.appendChild(crearBoton("Eliminar", function () {
      eliminar(area);
    }, "boton-peligro boton-chico"));
    agregarCelda(fila, "").appendChild(acciones);

    cuerpoTabla.appendChild(fila);
  }
  etiquetarTabla(cuerpoTabla.closest("table"));
}

function empezarEdicion(area) {
  document.getElementById("area-id").value = area.id;
  document.getElementById("area-nombre").value = area.nombre;
  document.getElementById("titulo-formulario").textContent = "Editar área " + area.nombre;
  document.getElementById("boton-guardar").textContent = "Guardar cambios";
  document.getElementById("boton-cancelar-edicion").hidden = false;
  document.getElementById("area-nombre").focus();
}

function terminarEdicion() {
  formularioArea.reset();
  document.getElementById("area-id").value = "";
  document.getElementById("titulo-formulario").textContent = "Agregar un área";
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
      mostrarAviso("Área " + datos.nombre + " agregada.");
    } else {
      await llamarApi("PATCH", "/api/areas/" + id, datos);
      mostrarAviso("Cambios guardados en " + datos.nombre + ".");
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
      mostrarAviso("Área " + area.nombre + " activada.");
    } else {
      mostrarAviso("Área " + area.nombre + " desactivada: ya no se ofrece al registrarse.");
    }
    cargarAreas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// Eliminar solo funciona si el área nunca se usó. Si tiene usuarios o
// reservas, la API responde 409 y explica que se conserva por trazabilidad.
async function eliminar(area) {
  const confirmado = await confirmar("Eliminar " + area.nombre,
    "Solo se puede eliminar un área sin usuarios ni reservas (por ejemplo, cargada por error). " +
    "Si ya se usó, se conserva para no perder el historial: en ese caso desactivala.",
    "Eliminar área");
  if (!confirmado) {
    return;
  }
  ocultarMensaje();
  try {
    await llamarApi("DELETE", "/api/areas/" + area.id);
    mostrarAviso("Área " + area.nombre + " eliminada.");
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
