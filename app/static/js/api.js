// Funciones comunes a todas las pantallas.
// - llamarApi: envoltorio de fetch para hablar con la API.
// - iniciarPagina: controla la sesión y arma el menú.
// - Ayudas para fechas, mensajes y tablas.

const ZONA_HORARIA = "America/Argentina/Buenos_Aires";


// ---------- Llamadas a la API ----------

// Hace un pedido a la API y devuelve la respuesta ya convertida desde JSON.
// Si la API responde con error, lanza un Error con el mensaje "detail".
async function llamarApi(metodo, ruta, cuerpo) {
  const opciones = {
    method: metodo,
    headers: {},
    credentials: "same-origin", // manda la cookie de sesión
  };
  if (cuerpo !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo);
  }

  const respuesta = await fetch(ruta, opciones);

  // 401: no hay sesión (o se cerró). Volvemos al login.
  // En el propio login, 401 significa "datos incorrectos" y se muestra el error.
  if (respuesta.status === 401 && ruta !== "/api/auth/login") {
    window.location.href = "index.html";
    throw new Error("Tu sesión se cerró. Volvé a ingresar.");
  }

  // 403: puede ser falta de permiso o que el usuario deba cambiar la contraseña.
  // Para saber cuál de los dos es, le preguntamos a la API quién es el usuario.
  if (respuesta.status === 403 && ruta !== "/api/auth/login") {
    const debeCambiar = await debeCambiarPassword();
    if (debeCambiar && !estoyEnLaPagina("cambiar-password.html")) {
      window.location.href = "cambiar-password.html";
    }
  }

  // 204: sin contenido (por ejemplo, logout).
  if (respuesta.status === 204) {
    return null;
  }

  const datos = await leerJson(respuesta);

  if (!respuesta.ok) {
    throw new Error(armarMensajeDeError(respuesta.status, datos));
  }
  return datos;
}

// Lee el cuerpo como JSON. Si no es JSON válido, devuelve null.
async function leerJson(respuesta) {
  try {
    return await respuesta.json();
  } catch (error) {
    return null;
  }
}

// Arma un mensaje legible a partir de la respuesta de error de la API.
function armarMensajeDeError(codigo, datos) {
  if (datos && typeof datos.detail === "string") {
    return datos.detail;
  }
  // 422: FastAPI devuelve una lista de errores de validación.
  if (codigo === 422) {
    return "Algún dato tiene un formato inválido. Revisá el formulario.";
  }
  if (codigo === 429) {
    return "Demasiados intentos. Esperá unos minutos y probá de nuevo.";
  }
  return "Ocurrió un error (código " + codigo + "). Probá de nuevo.";
}

// Consulta /api/auth/yo para saber si el usuario debe cambiar la contraseña.
async function debeCambiarPassword() {
  const respuesta = await fetch("/api/auth/yo", { credentials: "same-origin" });
  if (!respuesta.ok) {
    return false;
  }
  const usuario = await respuesta.json();
  return usuario.debe_cambiar_password === true;
}


// ---------- Sesión y menú ----------

// Se llama al cargar cada pantalla que necesita sesión.
// Devuelve el usuario logueado, o null si hubo que redirigir a otra pantalla.
async function iniciarPagina(soloAdmin) {
  let usuario;
  try {
    usuario = await llamarApi("GET", "/api/auth/yo");
  } catch (error) {
    mostrarMensaje(error.message, "error");
    return null;
  }

  if (usuario.debe_cambiar_password && !estoyEnLaPagina("cambiar-password.html")) {
    window.location.href = "cambiar-password.html";
    return null;
  }
  if (soloAdmin && usuario.rol !== "admin") {
    window.location.href = "grilla.html";
    return null;
  }

  armarMenu(usuario);
  return usuario;
}

// Dibuja el menú de navegación dentro de <nav id="menu">.
function armarMenu(usuario) {
  const menu = document.getElementById("menu");
  menu.innerHTML = "";

  // Si debe cambiar la contraseña, solo se muestra la opción de salir.
  if (!usuario.debe_cambiar_password) {
    agregarEnlace(menu, "grilla.html", "Reservar");
    agregarEnlace(menu, "mis-reservas.html", "Mis reservas");
    if (usuario.rol === "admin") {
      agregarEnlace(menu, "admin-reservas.html", "Reservas");
      agregarEnlace(menu, "admin-usuarios.html", "Usuarios");
      agregarEnlace(menu, "admin-salas.html", "Salas");
      agregarEnlace(menu, "admin-areas.html", "Áreas");
      agregarEnlace(menu, "admin-auditoria.html", "Auditoría");
    }
    agregarEnlace(menu, "cambiar-password.html", "Contraseña");
  }

  const nombre = document.createElement("span");
  nombre.className = "menu-usuario";
  nombre.textContent = usuario.nombre + " " + usuario.apellido;
  menu.appendChild(nombre);

  const botonSalir = crearBoton("Salir", cerrarSesion, "boton-secundario");
  menu.appendChild(botonSalir);
}

function agregarEnlace(menu, pagina, texto) {
  const enlace = document.createElement("a");
  enlace.href = pagina;
  enlace.textContent = texto;
  if (estoyEnLaPagina(pagina)) {
    enlace.setAttribute("aria-current", "page");
  }
  menu.appendChild(enlace);
}

async function cerrarSesion() {
  try {
    await llamarApi("POST", "/api/auth/logout");
  } catch (error) {
    // Aunque falle, igual volvemos al login.
  }
  window.location.href = "index.html";
}

function estoyEnLaPagina(pagina) {
  return window.location.pathname.endsWith("/" + pagina);
}


// ---------- Fechas y horas ----------
// La API devuelve fechas como "2026-12-02T09:00:00-03:00", ya en hora de
// Argentina. Por eso alcanza con recortar el texto: no hace falta convertir.

// "2026-12-02" o "2026-12-02T09:00:00-03:00" -> "02/12/2026"
function formatearFecha(texto) {
  const anio = texto.slice(0, 4);
  const mes = texto.slice(5, 7);
  const dia = texto.slice(8, 10);
  return dia + "/" + mes + "/" + anio;
}

// "2026-12-02T09:00:00-03:00" -> "09:00"
function formatearHora(texto) {
  return texto.slice(11, 16);
}

// "2026-12-02T09:00:00-03:00" -> "02/12/2026 09:00"
function formatearFechaHora(texto) {
  return formatearFecha(texto) + " " + formatearHora(texto);
}

// Fecha de hoy en Argentina, en formato "YYYY-MM-DD".
// (El formato "en-CA" escribe las fechas justamente así.)
function hoyEnArgentina() {
  return new Date().toLocaleDateString("en-CA", { timeZone: ZONA_HORARIA });
}

// Hora actual en Argentina, en formato "HH:MM".
function horaActualEnArgentina() {
  return new Date().toLocaleTimeString("en-GB", {
    timeZone: ZONA_HORARIA,
    hour: "2-digit",
    minute: "2-digit",
  });
}

// Indica si una reserva todavía no empezó (solo esas se pueden cancelar).
function reservaNoEmpezo(reserva) {
  return new Date(reserva.inicio) > new Date();
}


// ---------- Mensajes y elementos de la página ----------

// Muestra un mensaje en <p id="mensaje">. tipo: "error" o "exito".
function mostrarMensaje(texto, tipo) {
  const mensaje = document.getElementById("mensaje");
  mensaje.textContent = texto;
  mensaje.className = "mensaje mensaje-" + tipo;
  mensaje.hidden = false;
  mensaje.scrollIntoView({ block: "nearest" });
}

function ocultarMensaje() {
  document.getElementById("mensaje").hidden = true;
}

// Crea un botón con su texto y lo que hace al hacerle click.
function crearBoton(texto, alHacerClick, clase) {
  const boton = document.createElement("button");
  boton.type = "button";
  boton.textContent = texto;
  if (clase) {
    boton.className = clase;
  }
  boton.addEventListener("click", alHacerClick);
  return boton;
}

// Agrega una celda con texto a una fila de tabla y la devuelve.
// Se usa textContent (y no innerHTML) para que ningún dato se interprete como HTML.
function agregarCelda(fila, texto) {
  const celda = document.createElement("td");
  celda.textContent = texto;
  fila.appendChild(celda);
  return celda;
}

// Agrega una opción a un <select>.
function agregarOpcion(select, valor, texto) {
  const opcion = document.createElement("option");
  opcion.value = valor;
  opcion.textContent = texto;
  select.appendChild(opcion);
  return opcion;
}

// Muestra una fila con un aviso cuando una tabla no tiene datos.
function mostrarTablaVacia(cuerpoTabla, columnas, texto) {
  const fila = document.createElement("tr");
  const celda = agregarCelda(fila, texto);
  celda.colSpan = columnas;
  celda.className = "tabla-vacia";
  cuerpoTabla.appendChild(fila);
}
