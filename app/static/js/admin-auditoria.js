// Listado de auditoría (admin-auditoria.html): quién hizo qué, sobre qué y cuándo.

// Traducción de cada acción que guarda la API a una frase para personas.
const ACCIONES = {
  activar_usuario: "Activó la cuenta",
  desactivar_usuario: "Dio de baja la cuenta",
  cambiar_rol: "Cambió el rol",
  cambiar_area: "Cambió el área",
  restablecer_password: "Restableció la contraseña",
  crear_area: "Creó el área",
  modificar_area: "Modificó el área",
  eliminar_area: "Eliminó el área",
  crear_sala: "Creó la sala",
  modificar_sala: "Modificó la sala",
  eliminar_sala: "Eliminó la sala",
};

// Nombre de cada tipo de dato, para la columna "Sobre".
const TIPOS = { usuario: "Usuario", area: "Área", sala: "Sala", reserva: "Reserva" };

let registros = [];

async function cargarAuditoria() {
  const limite = document.getElementById("limite").value;
  try {
    registros = await llamarApi("GET", "/api/auditoria?limite=" + limite);
    dibujarTabla();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarTabla() {
  const cuerpo = document.getElementById("tabla-auditoria");
  const tipo = document.getElementById("filtro-tipo").value;
  cuerpo.innerHTML = "";

  const visibles = registros.filter(function (registro) {
    return tipo === "" || registro.entidad === tipo;
  });
  if (visibles.length === 0) {
    mostrarTablaVacia(cuerpo, 5, "No hay acciones registradas con ese filtro.");
    return;
  }

  for (const registro of visibles) {
    const fila = document.createElement("tr");
    agregarCelda(fila, formatearFechaHora(registro.creado_en));
    agregarCelda(fila, registro.usuario);
    agregarCelda(fila, ACCIONES[registro.accion] || registro.accion);
    agregarCelda(fila, textoSobre(registro));
    agregarCelda(fila, textoDetalle(registro)).className = "texto-suave";
    cuerpo.appendChild(fila);
  }
  etiquetarTabla(cuerpo.closest("table"));
}

// "Sala «301 Marcelo Foulon»". Si ya se eliminó, el nombre está en el detalle.
function textoSobre(registro) {
  const tipo = TIPOS[registro.entidad] || registro.entidad;
  if (registro.objeto) {
    return tipo + " «" + registro.objeto + "»";
  }
  if (registro.accion.startsWith("eliminar_")) {
    return registro.detalle;
  }
  return tipo + " (ya no existe)";
}

function textoDetalle(registro) {
  // En las eliminaciones el detalle ya se mostró en "Sobre".
  if (!registro.detalle || registro.accion.startsWith("eliminar_")) {
    return "—";
  }
  return registro.detalle;
}

document.getElementById("limite").addEventListener("change", cargarAuditoria);
document.getElementById("filtro-tipo").addEventListener("change", dibujarTabla);

async function iniciar() {
  const usuario = await iniciarPagina(true);
  if (usuario) {
    cargarAuditoria();
  }
}

iniciar();
