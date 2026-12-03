// Administración de salas (admin-salas.html): alta, edición, activar o
// desactivar, y eliminar (solo si la sala nunca se reservó).

const formularioSala = document.getElementById("formulario-sala");
const cuerpoTabla = document.getElementById("tabla-salas");

async function cargarSalas() {
  try {
    const salas = await llamarApi("GET", "/api/salas?todas=true");
    dibujarTabla(salas);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(salas) {
  cuerpoTabla.innerHTML = "";
  if (salas.length === 0) {
    mostrarTablaVacia(cuerpoTabla, 6, "Todavía no hay salas cargadas. Agregá la primera con el formulario.");
    return;
  }

  for (const sala of salas) {
    const fila = document.createElement("tr");
    agregarCelda(fila, sala.nombre);
    agregarCelda(fila, sala.capacidad + " personas");
    agregarCelda(fila, sala.ubicacion || "—");
    agregarCelda(fila, sala.equipamiento || "—").className = "texto-suave";

    const estado = sala.activa ? crearEstado("activo", "Activa") : crearEstado("inactivo", "Inactiva");
    agregarCelda(fila, "").appendChild(estado);

    const acciones = document.createElement("div");
    acciones.className = "acciones";
    acciones.appendChild(crearBoton("Editar", function () {
      empezarEdicion(sala);
    }, "boton-secundario boton-chico"));
    if (sala.activa) {
      acciones.appendChild(crearBoton("Desactivar", function () {
        desactivar(sala);
      }, "boton-secundario boton-chico"));
    } else {
      acciones.appendChild(crearBoton("Activar", function () {
        cambiarEstado(sala, true);
      }, "boton-chico"));
    }
    acciones.appendChild(crearBoton("Eliminar", function () {
      eliminar(sala);
    }, "boton-peligro boton-chico"));
    agregarCelda(fila, "").appendChild(acciones);

    cuerpoTabla.appendChild(fila);
  }
  etiquetarTabla(cuerpoTabla.closest("table"));
}

// Pasa los datos de la sala al formulario para editarla.
function empezarEdicion(sala) {
  document.getElementById("sala-id").value = sala.id;
  document.getElementById("sala-nombre").value = sala.nombre;
  document.getElementById("sala-capacidad").value = sala.capacidad;
  document.getElementById("sala-ubicacion").value = sala.ubicacion || "";
  document.getElementById("sala-equipamiento").value = sala.equipamiento || "";
  document.getElementById("titulo-formulario").textContent = "Editar sala " + sala.nombre;
  document.getElementById("boton-guardar").textContent = "Guardar cambios";
  document.getElementById("boton-cancelar-edicion").hidden = false;
  formularioSala.scrollIntoView({ behavior: "smooth" });
  document.getElementById("sala-nombre").focus();
}

// Deja el formulario listo para crear una sala nueva.
function terminarEdicion() {
  formularioSala.reset();
  document.getElementById("sala-id").value = "";
  document.getElementById("titulo-formulario").textContent = "Agregar una sala";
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
      mostrarAviso(nombreDeSala(datos.nombre) + " agregada.");
    } else {
      await llamarApi("PATCH", "/api/salas/" + id, datos);
      mostrarAviso("Cambios guardados en " + datos.nombre + ".");
    }
    terminarEdicion();
    cargarSalas();
  } catch (error) {
    // Por ejemplo: nombre repetido (409) o capacidad menor que una reserva futura (400).
    mostrarMensaje(error.message, "error");
  }
}

async function desactivar(sala) {
  const confirmado = await confirmar("Desactivar " + sala.nombre,
    "La sala deja de aparecer en la grilla y se cancelan sus reservas futuras. " +
    "El historial se conserva y podés volver a activarla cuando quieras.",
    "Desactivar sala");
  if (confirmado) {
    cambiarEstado(sala, false);
  }
}

async function cambiarEstado(sala, activa) {
  ocultarMensaje();
  try {
    await llamarApi("PATCH", "/api/salas/" + sala.id, { activa: activa });
    if (activa) {
      mostrarAviso(nombreDeSala(sala.nombre) + " activada.");
    } else {
      mostrarAviso(nombreDeSala(sala.nombre) + " desactivada. Sus reservas futuras se cancelaron.");
    }
    cargarSalas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// Eliminar solo funciona si la sala nunca se reservó. Si tiene reservas, la
// API responde 409 y explica que se conserva por trazabilidad.
async function eliminar(sala) {
  const confirmado = await confirmar("Eliminar " + sala.nombre,
    "Solo se puede eliminar una sala que nunca se reservó (por ejemplo, cargada por error). " +
    "Si tiene reservas, se conserva para no perder el historial: en ese caso desactivala.",
    "Eliminar sala");
  if (!confirmado) {
    return;
  }
  ocultarMensaje();
  try {
    await llamarApi("DELETE", "/api/salas/" + sala.id);
    mostrarAviso(nombreDeSala(sala.nombre) + " eliminada.");
    cargarSalas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

formularioSala.addEventListener("submit", guardarSala);
document.getElementById("boton-cancelar-edicion").addEventListener("click", terminarEdicion);
conectarBuscador(document.getElementById("buscar-sala"), cuerpoTabla);

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (usuario) {
    cargarSalas();
  }
}

iniciar();
