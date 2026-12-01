// Pantalla de cambio de contraseña (cambiar-password.html).
// Es obligatoria cuando el usuario tiene "debe_cambiar_password" (por ejemplo,
// después de que un admin le restableció la contraseña).

const formularioPassword = document.getElementById("formulario-password");

async function iniciar() {
  const usuario = await iniciarPagina(false);
  if (usuario && usuario.debe_cambiar_password) {
    document.getElementById("aviso-obligatorio").hidden = false;
  }
}

formularioPassword.addEventListener("submit", async function (evento) {
  evento.preventDefault();
  ocultarMensaje();

  const nueva = document.getElementById("nueva").value;
  const repetida = document.getElementById("nueva-repetida").value;
  if (nueva !== repetida) {
    mostrarMensaje("Las contraseñas nuevas no coinciden.", "error");
    return;
  }

  const datos = {
    actual: document.getElementById("actual").value,
    nueva: nueva,
  };

  try {
    await llamarApi("POST", "/api/auth/cambiar-password", datos);
    formularioPassword.reset();
    document.getElementById("aviso-obligatorio").hidden = true;
    mostrarMensaje("Listo, tu contraseña se cambió. Te llevamos a la grilla de salas...", "exito");
    // Esperamos un momento para que se lea el mensaje. Si la sesión se cerró
    // por el cambio de contraseña, la grilla nos manda al login.
    setTimeout(function () {
      window.location.href = "grilla.html";
    }, 2000);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
});

iniciar();
