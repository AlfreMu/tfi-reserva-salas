// Pantalla de inicio de sesión (index.html).

const formularioLogin = document.getElementById("formulario-login");

formularioLogin.addEventListener("submit", async function (evento) {
  evento.preventDefault(); // evita que el navegador recargue la página
  ocultarMensaje();

  const datos = {
    email: document.getElementById("email").value.trim(),
    password: document.getElementById("password").value,
  };

  try {
    const usuario = await llamarApi("POST", "/api/auth/login", datos);
    if (usuario.debe_cambiar_password) {
      window.location.href = "cambiar-password.html";
    } else {
      window.location.href = "grilla.html";
    }
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
});
