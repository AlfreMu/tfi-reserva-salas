# Manual de usuario — Reserva de Salas

Sistema para reservar las salas de reunión de Movimiento CREA desde la computadora
o el celular.

**Dirección:** https://proyectosalas.redcrea.org.ar

El manual tiene dos partes: lo que puede hacer **cualquier persona** de la
organización y lo que hace el **administrador**.

---

## Parte 1 — Para todas las personas

### 1. Crear la cuenta

1. En la pantalla de ingreso, tocá **Registrate**.
2. Completá nombre, apellido, tu email de la organización (`@crea.org.ar`), tu
   área y una contraseña de al menos 8 caracteres (dos veces).
3. Tocá **Crear cuenta**.

![Registro](img/02-registro.png)

La cuenta queda **pendiente de activación**: un administrador verifica que el
email sea tuyo y la activa. Hasta entonces, si intentás ingresar, el sistema te
avisa que la cuenta todavía no está activa.

> Solo se aceptan emails `@crea.org.ar`. Cada persona tiene su propia cuenta:
> no se comparten contraseñas.

### 2. Ingresar

Escribí tu email y tu contraseña y tocá **Ingresar**.

![Inicio de sesión](img/01-login.png)

- Si te equivocás 5 veces seguidas, ese email queda bloqueado 15 minutos.
- Si te olvidaste la contraseña, pedile al administrador que la restablezca: te
  va a dar una contraseña temporal y, al ingresar con ella, el sistema te pide
  elegir una nueva.

### 3. Ver la disponibilidad

Al ingresar se abre la grilla del día: cada fila es una sala y cada columna, media
hora entre las 09:00 y las 18:00.

![Grilla diaria](img/03-grilla.png)

- **Verde claro:** libre. **Negro:** ocupada (con el título, quién reservó y su
  área). **Verde:** tu reserva. Los horarios que ya pasaron aparecen apagados.
- Con **◀**, **Hoy** y **▶**, o con el calendario, cambiás de día.
- Con los botones **Personas** (4+, 8+, 12+, 20+) ves solo las salas con lugar
  suficiente.

### 4. Reservar una sala

1. En la fila de la sala, tocá el tramo en que empieza la reunión.

   ![Elegir el inicio](img/04-grilla-seleccion.png)

2. Tocá el último tramo que querés reservar en esa misma sala (o el mismo, si es
   media hora). Se abre el formulario con la sala, la fecha y el horario ya
   completos.
3. Escribí el **título** de la reunión y la **cantidad de participantes**. Debajo
   se muestra la capacidad de la sala.
4. Tocá **Confirmar reserva**.

![Nueva reserva](img/05-nueva-reserva.png)

La reserva queda confirmada en el momento y vos figurás como responsable. El
sistema la rechaza, con un mensaje que explica por qué, si:

- la sala ya está reservada en ese horario (aunque otra persona haya reservado un
  segundo antes);
- el horario está fuera de 09:00 a 18:00 o ya pasó;
- la fecha está a más de 60 días;
- los participantes superan la capacidad de la sala.

### 5. Mis reservas y cancelar

En **Mis reservas** ves tus reservas próximas. Más abajo aparecen las canceladas
y, si tildás **Mostrar también las reservas pasadas**, las que ya ocurrieron.

![Mis reservas](img/06-mis-reservas.png)

Para cancelar:

1. Tocá **Cancelar** en la reserva.
2. Escribí el **motivo** (es obligatorio).
3. Tocá **Cancelar la reserva**.

![Cancelar una reserva](img/07-cancelar.png)

La reserva no se borra: queda registrada como cancelada, con quién, cuándo y por
qué, y el horario se libera para otros. Solo se puede cancelar antes de que
empiece.

### 6. Cambiar la contraseña

En el menú con tu nombre (arriba a la derecha), elegí **Cambiar contraseña**.
Escribí la actual y la nueva dos veces. Al cambiarla, se cierran las sesiones
que tengas abiertas en otros equipos.

![Cambiar contraseña](img/08-cambiar-password.png)

### 7. Desde el celular

El sistema se usa igual desde el celular. El menú se abre con el botón **☰** y la
grilla se desliza hacia los costados para ver todos los horarios.

![Grilla en el celular](img/09-grilla-celular.png)

---

## Parte 2 — Para el administrador

El administrador ve, además, el menú **Administración**. El número amarillo
indica cuántas cuentas esperan activación.

El primer administrador se crea al instalar el sistema y, en su primer ingreso,
debe cambiar la contraseña.

### 8. Cuentas de usuario

![Cuentas de usuario](img/10-admin-usuarios.png)

- Las cuentas **pendientes de activación** aparecen primero. Antes de activar
  una, verificá que el email pertenezca a esa persona; después tocá **Activar
  cuenta**.
- **Dar de baja:** la persona ya no puede ingresar, y sus reservas futuras se
  cancelan con el motivo "Usuario dado de baja".
- **Área y rol:** se cambian con los desplegables de la fila. Las reservas
  anteriores conservan el área con que se hicieron.
- **Restablecer contraseña:** el sistema muestra una contraseña temporal **una
  sola vez**. Pasásela a la persona: al ingresar, tendrá que elegir una nueva.
- Arriba se filtra por estado y área, o se busca por nombre, apellido o email.

### 9. Salas

![Salas](img/11-admin-salas.png)

- **Agregar:** nombre, capacidad, ubicación y equipamiento (este último es solo
  informativo).
- **Editar:** no se puede bajar la capacidad por debajo de los participantes de
  una reserva futura.
- **Desactivar:** la sala deja de aparecer en la grilla y sus reservas futuras se
  cancelan con el motivo "Sala dada de baja". Se puede volver a activar.
- **Eliminar:** solo se permite si la sala nunca tuvo reservas. Si tiene
  historial, el sistema lo impide y sugiere desactivarla.

### 10. Áreas

![Áreas](img/12-admin-areas.png)

Se agregan, se renombran y se desactivan igual que las salas. Un área inactiva no
aparece al crear una cuenta. Solo se puede eliminar un área sin usuarios ni
reservas.

### 11. Todas las reservas

![Todas las reservas](img/13-admin-reservas.png)

Lista todas las reservas, con filtros por fechas, sala, responsable y estado. El
administrador puede **cancelar cualquier reserva** futura, indicando el motivo;
queda registrado que la canceló él.

### 12. Auditoría

![Auditoría](img/14-admin-auditoria.png)

Registro de las acciones de administración: quién hizo qué, sobre qué y cuándo
(activar o dar de baja cuentas, cambios de rol o área, contraseñas restablecidas,
cambios en salas y áreas, y cancelaciones). Los registros no se pueden modificar
ni borrar.
