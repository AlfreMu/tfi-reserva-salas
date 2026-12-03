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

// Dibuja el menú dentro de <nav id="menu">:
//   Reservar · Mis reservas · Administración ▾ (solo admin) · Nombre ▾
// Los desplegables son <details>: abren y cierran sin JavaScript.
function armarMenu(usuario) {
  const menu = document.getElementById("menu");
  menu.innerHTML = "";

  // Si debe cambiar la contraseña, solo se muestra el menú del usuario.
  if (!usuario.debe_cambiar_password) {
    agregarEnlace(menu, "grilla.html", "Reservar");
    agregarEnlace(menu, "mis-reservas.html", "Mis reservas");
    if (usuario.rol === "admin") {
      const lista = crearDesplegable(menu, "Administración", "");
      agregarEnlace(lista, "admin-reservas.html", "Reservas");
      const usuarios = agregarEnlace(lista, "admin-usuarios.html", "Usuarios");
      agregarEnlace(lista, "admin-salas.html", "Salas");
      agregarEnlace(lista, "admin-areas.html", "Áreas");
      agregarEnlace(lista, "admin-auditoria.html", "Auditoría");
      mostrarCuentasPendientes(usuarios);
    }
  }

  const rol = usuario.rol === "admin" ? "Administrador" : usuario.area;
  const listaUsuario = crearDesplegable(menu, usuario.nombre + " " + usuario.apellido, "menu-derecha");
  const detalle = document.createElement("span");
  detalle.className = "usuario-rol";
  detalle.textContent = usuario.email + " · " + rol;
  listaUsuario.appendChild(detalle);
  listaUsuario.appendChild(document.createElement("hr"));
  if (!usuario.debe_cambiar_password) {
    agregarEnlace(listaUsuario, "cambiar-password.html", "Cambiar contraseña");
  }
  listaUsuario.appendChild(crearBoton("Salir", cerrarSesion));
}

// Crea un <details> con su título y devuelve la lista donde van los enlaces.
function crearDesplegable(contenedor, titulo, clase) {
  const desplegable = document.createElement("details");
  desplegable.className = "desplegable " + clase;
  const resumen = document.createElement("summary");
  resumen.textContent = titulo;
  desplegable.appendChild(resumen);
  const lista = document.createElement("div");
  lista.className = "desplegable-lista";
  desplegable.appendChild(lista);
  contenedor.appendChild(desplegable);
  return lista;
}

function agregarEnlace(contenedor, pagina, texto) {
  const enlace = document.createElement("a");
  enlace.href = pagina;
  enlace.textContent = texto;
  if (estoyEnLaPagina(pagina)) {
    enlace.setAttribute("aria-current", "page");
  }
  contenedor.appendChild(enlace);
  return enlace;
}

// Agrega al enlace "Usuarios" la cantidad de cuentas que esperan activación.
async function mostrarCuentasPendientes(enlace) {
  try {
    const inactivos = await llamarApi("GET", "/api/usuarios?activo=false");
    const pendientes = inactivos.filter(function (u) { return u.pendiente; }).length;
    if (pendientes > 0) {
      const insignia = document.createElement("span");
      insignia.className = "insignia";
      insignia.textContent = pendientes;
      insignia.title = pendientes + " cuenta(s) esperando activación";
      enlace.appendChild(insignia);
      // También en el título del desplegable, para verlo sin abrirlo.
      const resumen = enlace.closest("details").querySelector("summary");
      resumen.appendChild(insignia.cloneNode(true));
    }
  } catch (error) {
    // Si falla, simplemente no se muestra el número.
  }
}


// ---------- Marca, pie y menú en celular (todas las pantallas) ----------

// Completa el encabezado con el logo de CREA, agrega el pie con el logo de la
// UTN y el ícono de la pestaña. Corre en todas las pantallas, con o sin sesión.
function decorarPagina() {
  const icono = document.createElement("link");
  icono.rel = "icon";
  icono.href = "img/crea.png";
  document.head.appendChild(icono);

  // El logo y el nombre llevan a la pantalla principal (la grilla), como en
  // la mayoría de los sitios. Sin sesión, la grilla redirige al ingreso.
  const marca = document.querySelector(".marca");
  if (marca) {
    const enlace = document.createElement("a");
    enlace.className = "marca";
    enlace.href = "grilla.html";
    enlace.title = "Ir a Reservar una sala";
    enlace.innerHTML = '<img src="img/crea.png" alt="CREA"><span>Reserva de Salas</span>';
    marca.replaceWith(enlace);
  }

  // Botón ☰ para abrir el menú en pantallas chicas.
  const menu = document.getElementById("menu");
  if (menu) {
    const botonMenu = crearBoton("☰", function () {
      menu.classList.toggle("abierto");
    }, "boton-menu");
    botonMenu.setAttribute("aria-label", "Abrir menú");
    menu.before(botonMenu);
  }

  const pie = document.createElement("footer");
  pie.className = "pie";
  pie.innerHTML = '<img src="img/utn.png" alt="UTN.BA - Centro de e-Learning">' +
    "<span>Trabajo Final Integrador · Tecnicatura Universitaria en Programación</span>";
  document.body.appendChild(pie);
}

document.addEventListener("DOMContentLoaded", decorarPagina);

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

// Aviso flotante que se va solo a los 4 segundos ("Reserva creada").
// tipo: "exito" (por defecto) o "error".
function mostrarAviso(texto, tipo) {
  const aviso = document.createElement("div");
  aviso.className = "aviso" + (tipo === "error" ? " aviso-error" : "");
  aviso.setAttribute("role", "status");
  aviso.textContent = texto;
  document.body.appendChild(aviso);
  setTimeout(function () { aviso.remove(); }, 4000);
}

// Pide confirmación antes de una acción que no se puede deshacer.
// Devuelve una promesa que vale true si la persona confirma.
function confirmar(titulo, texto, textoBoton) {
  return new Promise(function (resolver) {
    const ventana = document.createElement("dialog");
    ventana.innerHTML = "<h2></h2><p></p><div class='botones'></div>";
    ventana.querySelector("h2").textContent = titulo;
    ventana.querySelector("p").textContent = texto;
    const botones = ventana.querySelector(".botones");
    botones.appendChild(crearBoton(textoBoton, function () { cerrar(true); }, "boton-peligro"));
    botones.appendChild(crearBoton("Volver", function () { cerrar(false); }, "boton-secundario"));
    ventana.addEventListener("cancel", function () { cerrar(false); });
    document.body.appendChild(ventana);
    ventana.showModal();

    function cerrar(respuesta) {
      ventana.close();
      ventana.remove();
      resolver(respuesta);
    }
  });
}

// Etiqueta de color para un estado: "activo", "inactivo" o "pendiente".
function crearEstado(tipo, texto) {
  const etiqueta = document.createElement("span");
  etiqueta.className = "estado estado-" + tipo;
  etiqueta.textContent = texto;
  return etiqueta;
}

// Filtra las filas de una tabla mientras se escribe en un buscador.
function conectarBuscador(campo, cuerpoTabla) {
  campo.addEventListener("input", function () {
    const texto = campo.value.trim().toLowerCase();
    for (const fila of cuerpoTabla.rows) {
      fila.hidden = !fila.textContent.toLowerCase().includes(texto);
    }
  });
}

// "2026-12-02" -> "miércoles 2 de diciembre"
// "102" -> "Sala 102"; "Sala 510" queda igual (no repite "Sala").
function nombreDeSala(nombre) {
  if (nombre.toLowerCase().startsWith("sala")) {
    return nombre;
  }
  return "Sala " + nombre;
}

function fechaEnPalabras(fecha) {
  const dia = new Date(fecha + "T12:00:00");
  return dia.toLocaleDateString("es-AR", { weekday: "long", day: "numeric", month: "long" });
}

// Suma (o resta) días a una fecha "YYYY-MM-DD".
function sumarDias(fecha, dias) {
  const dia = new Date(fecha + "T12:00:00");
  dia.setDate(dia.getDate() + dias);
  return dia.toLocaleDateString("en-CA");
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

// En el celular las tablas de administración se ven como fichas: cada dato
// muestra al lado el título de su columna, que se copia a data-titulo.
// Se llama después de dibujar la tabla.
function etiquetarTabla(tabla) {
  tabla.classList.add("tabla-fichas");
  const titulos = tabla.tHead.rows[0].cells;
  for (const fila of tabla.tBodies[0].rows) {
    for (const celda of fila.cells) {
      const titulo = titulos[celda.cellIndex];
      if (titulo) {
        celda.dataset.titulo = titulo.textContent;
      }
    }
  }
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
