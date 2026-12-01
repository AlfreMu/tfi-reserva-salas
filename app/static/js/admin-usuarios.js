// Administración de usuarios (admin-usuarios.html): activar o desactivar,
// cambiar rol y área, y restablecer la contraseña.

// Todas las áreas (también las inactivas, para mostrar el área actual de cada usuario).
let areas = [];

async function cargarAreas() {
  areas = await llamarApi("GET", "/api/areas?todas=true");
  const filtro = document.getElementById("filtro-area");
  for (const area of areas) {
    agregarOpcion(filtro, area.id, area.nombre);
  }
}

async function cargarUsuarios() {
  // URLSearchParams arma el "?clave=valor&..." y codifica los caracteres especiales.
  const parametros = new URLSearchParams();
  const estado = document.getElementById("filtro-estado").value;
  const areaId = document.getElementById("filtro-area").value;
  const texto = document.getElementById("filtro-texto").value.trim();
  if (estado !== "") {
    parametros.append("activo", estado);
  }
  if (areaId !== "") {
    parametros.append("area_id", areaId);
  }
  if (texto !== "") {
    parametros.append("q", texto);
  }

  try {
    const usuarios = await llamarApi("GET", "/api/usuarios?" + parametros.toString());
    dibujarTabla(usuarios);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla(usuarios) {
  const cuerpo = document.getElementById("tabla-usuarios");
  cuerpo.innerHTML = "";
  if (usuarios.length === 0) {
    mostrarTablaVacia(cuerpo, 6, "No hay usuarios con esos filtros.");
    return;
  }

  for (const usuario of usuarios) {
    const fila = document.createElement("tr");
    agregarCelda(fila, usuario.apellido + ", " + usuario.nombre);
    agregarCelda(fila, usuario.email);
    agregarCelda(fila, "").appendChild(crearSelectorArea(usuario));
    agregarCelda(fila, "").appendChild(crearSelectorRol(usuario));
    agregarCelda(fila, usuario.activo ? "Activo" : "Inactivo");
    agregarCelda(fila, "").appendChild(crearBotonesAcciones(usuario));
    cuerpo.appendChild(fila);
  }
}

function crearSelectorArea(usuario) {
  const selector = document.createElement("select");
  selector.setAttribute("aria-label", "Área de " + usuario.nombre + " " + usuario.apellido);
  for (const area of areas) {
    let texto = area.nombre;
    if (!area.activa) {
      texto = texto + " (inactiva)";
    }
    agregarOpcion(selector, area.id, texto);
  }
  selector.value = usuario.area_id;
  selector.addEventListener("change", function () {
    guardarCambio(usuario, { area_id: Number(selector.value) }, "Se cambió el área.");
  });
  return selector;
}

function crearSelectorRol(usuario) {
  const selector = document.createElement("select");
  selector.setAttribute("aria-label", "Rol de " + usuario.nombre + " " + usuario.apellido);
  agregarOpcion(selector, "usuario", "Usuario");
  agregarOpcion(selector, "admin", "Administrador");
  selector.value = usuario.rol;
  selector.addEventListener("change", function () {
    guardarCambio(usuario, { rol: selector.value }, "Se cambió el rol.");
  });
  return selector;
}

function crearBotonesAcciones(usuario) {
  const botones = document.createElement("div");
  botones.className = "botones";

  if (usuario.activo) {
    botones.appendChild(crearBoton("Desactivar", function () {
      desactivar(usuario);
    }, "boton-peligro boton-chico"));
  } else {
    botones.appendChild(crearBoton("Activar", function () {
      guardarCambio(usuario, { activo: true }, "Se activó la cuenta.");
    }, "boton-chico"));
  }

  botones.appendChild(crearBoton("Restablecer contraseña", function () {
    restablecerPassword(usuario);
  }, "boton-secundario boton-chico"));
  return botones;
}

function desactivar(usuario) {
  const confirmado = confirm("¿Desactivar a " + usuario.nombre + " " + usuario.apellido +
    "? Se cancelan todas sus reservas futuras.");
  if (confirmado) {
    guardarCambio(usuario, { activo: false }, "Se desactivó la cuenta y se cancelaron sus reservas futuras.");
  }
}

// Manda el cambio a la API y vuelve a cargar la tabla.
async function guardarCambio(usuario, cambios, textoExito) {
  try {
    await llamarApi("PATCH", "/api/usuarios/" + usuario.id, cambios);
    mostrarMensaje(textoExito + " (" + usuario.email + ")", "exito");
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
  // Recargamos siempre: si falló, los selectores vuelven al valor guardado.
  cargarUsuarios();
}

async function restablecerPassword(usuario) {
  const confirmado = confirm("¿Restablecer la contraseña de " + usuario.email +
    "? La contraseña actual deja de funcionar.");
  if (!confirmado) {
    return;
  }

  try {
    const respuesta = await llamarApi("POST", "/api/usuarios/" + usuario.id + "/restablecer-password");
    ocultarMensaje();
    document.getElementById("aviso-password-usuario").textContent = usuario.email;
    document.getElementById("aviso-password-valor").textContent = respuesta.password_temporal;
    const aviso = document.getElementById("aviso-password");
    aviso.hidden = false;
    aviso.scrollIntoView({ block: "nearest" });
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// Al cerrar el aviso se borra la contraseña de la pantalla.
document.getElementById("boton-cerrar-aviso").addEventListener("click", function () {
  document.getElementById("aviso-password-valor").textContent = "";
  document.getElementById("aviso-password").hidden = true;
});

document.getElementById("formulario-filtros").addEventListener("submit", function (evento) {
  evento.preventDefault();
  ocultarMensaje();
  cargarUsuarios();
});

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (!usuario) {
    return;
  }
  try {
    await cargarAreas();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
  cargarUsuarios();
}

iniciar();
