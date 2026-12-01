// Pantalla de registro de una cuenta nueva (registro.html).

const formularioRegistro = document.getElementById("formulario-registro");

// Carga las áreas activas en el selector.
async function cargarAreas() {
  try {
    const areas = await llamarApi("GET", "/api/auth/areas");
    const selector = document.getElementById("area");
    for (const area of areas) {
      agregarOpcion(selector, area.id, area.nombre);
    }
  } catch (error) {
    mostrarMensaje("No se pudieron cargar las áreas: " + error.message, "error");
  }
}

formularioRegistro.addEventListener("submit", async function (evento) {
  evento.preventDefault();
  ocultarMensaje();

  const password = document.getElementById("password").value;
  const repetida = document.getElementById("password-repetida").value;
  if (password !== repetida) {
    mostrarMensaje("Las contraseñas no coinciden.", "error");
    return;
  }

  const datos = {
    nombre: document.getElementById("nombre").value.trim(),
    apellido: document.getElementById("apellido").value.trim(),
    email: document.getElementById("email").value.trim(),
    password: password,
    area_id: Number(document.getElementById("area").value),
  };

  try {
    const respuesta = await llamarApi("POST", "/api/auth/registro", datos);
    // Ocultamos el formulario y dejamos solo el aviso.
    formularioRegistro.hidden = true;
    mostrarMensaje(respuesta.mensaje + " Te avisarán cuando puedas ingresar.", "exito");
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
});

cargarAreas();
