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
  // "pendiente" y "baja" son cuentas inactivas: se piden las inactivas y
  // después se separan con el campo "pendiente" que manda la API.
  const estado = document.getElementById("filtro-estado").value;
  const areaId = document.getElementById("filtro-area").value;
  const texto = document.getElementById("filtro-texto").value.trim();
  if (estado === "activo") {
    parametros.append("activo", "true");
  } else if (estado !== "") {
    parametros.append("activo", "false");
  }
  if (areaId !== "") {
    parametros.append("area_id", areaId);
  }
  if (texto !== "") {
    parametros.append("q", texto);
  }

  try {
    let usuarios = await llamarApi("GET", "/api/usuarios?" + parametros.toString());
    if (estado === "pendiente") {
      usuarios = usuarios.filter(function (u) { return u.pendiente; });
    } else if (estado === "baja") {
      usuarios = usuarios.filter(function (u) { return !u.pendiente; });
    }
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
    agregarCelda(fila, "").appendChild(crearEstadoUsuario(usuario));
    agregarCelda(fila, "").appendChild(crearBotonesAcciones(usuario));
    cuerpo.appendChild(fila);
  }
  etiquetarTabla(cuerpo.closest("table"));
}

function crearEstadoUsuario(usuario) {
  if (usuario.activo) {
    return crearEstado("activo", "Activa");
  }
  if (usuario.pendiente) {
    return crearEstado("pendiente", "Pendiente de activación");
  }
  return crearEstado("inactivo", "Dada de baja");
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
  botones.className = "acciones";

  if (usuario.activo) {
    botones.appendChild(crearBoton("Dar de baja", function () {
      desactivar(usuario);
    }, "boton-peligro boton-chico"));
  } else {
    botones.appendChild(crearBoton("Activar cuenta", function () {
      guardarCambio(usuario, { activo: true }, "Cuenta activada");
    }, "boton-chico"));
  }

  botones.appendChild(crearBoton("Restablecer contraseña", function () {
    restablecerPassword(usuario);
  }, "boton-secundario boton-chico"));
  return botones;
}

async function desactivar(usuario) {
  const confirmado = await confirmar("Dar de baja a " + usuario.nombre + " " + usuario.apellido,
    "La cuenta deja de poder ingresar, su sesión se cierra y se cancelan sus reservas futuras. " +
    "El historial se conserva y podés volver a activarla.", "Dar de baja");
  if (confirmado) {
    guardarCambio(usuario, { activo: false }, "Cuenta dada de baja");
  }
}

// Manda el cambio a la API y vuelve a cargar la tabla.
async function guardarCambio(usuario, cambios, textoExito) {
  try {
    await llamarApi("PATCH", "/api/usuarios/" + usuario.id, cambios);
    mostrarAviso(textoExito + ": " + usuario.nombre + " " + usuario.apellido + ".");
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
  // Recargamos siempre: si falló, los selectores vuelven al valor guardado.
  cargarUsuarios();
}

async function restablecerPassword(usuario) {
  const confirmado = await confirmar("Restablecer la contraseña de " + usuario.nombre,
    "Se genera una contraseña temporal y la actual deja de funcionar. " +
    "Al ingresar, " + usuario.nombre + " va a tener que elegir una nueva.", "Restablecer");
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
// Los filtros se aplican apenas cambian.
document.getElementById("filtro-estado").addEventListener("change", cargarUsuarios);
document.getElementById("filtro-area").addEventListener("change", cargarUsuarios);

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
