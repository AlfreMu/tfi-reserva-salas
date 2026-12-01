# Listado de módulos

El sistema tiene dos roles: **usuario** (cualquier persona de la organización) y
**admin** (administrador). El primer admin se crea en la carga inicial.

| # | Módulo | Funcionalidades | Rol | Entidades |
|---|---|---|---|---|
| M1 | Autenticación | Registro (solo con email del dominio permitido), inicio y cierre de sesión, cambio de contraseña | Todos | usuario, area |
| M2 | Usuarios | Listado con filtros, activar o desactivar cuentas, cambiar rol, restablecer contraseña | Admin | usuario |
| M3 | Áreas | Alta, baja lógica y modificación | Admin | area |
| M4 | Salas | Alta, baja lógica y modificación (nombre, capacidad, ubicación y equipamiento informativo); consulta | Admin (gestión) / Todos (consulta) | sala |
| M5 | Disponibilidad | Grilla diaria por sala en tramos de 30 minutos (09:00 a 18:00) y filtro por capacidad | Todos | sala, reserva |
| M6 | Reservas | Alta con validaciones, mis reservas, cancelación con motivo; listado general con filtros y cancelación de cualquier reserva | Todos / Admin | reserva, sala, usuario |
| T | Despliegue (transversal) | Docker Compose, CI con tests y despliegue en la nube con HTTPS | — | — |

## Detalle por módulo

**M1 — Autenticación.** Cada persona se registra con nombre, apellido, email,
contraseña y área. Solo se aceptan emails del dominio de la organización. No hay
recuperación de contraseña por correo: el usuario contacta al admin, que la
restablece. El usuario puede cambiar su contraseña desde su perfil.

**M2 — Usuarios.** El admin ve la lista de usuarios, los activa o desactiva (un
usuario inactivo no puede iniciar sesión), cambia su rol y restablece su contraseña.

**M3 — Áreas.** El admin da de alta, modifica y da de baja áreas. La baja es
lógica: el área inactiva no se ofrece al registrarse.

**M4 — Salas.** El admin da de alta, modifica y da de baja salas. La baja es
lógica: la sala deja de aparecer en la grilla y conserva su historial. Todos pueden
consultar las salas, su capacidad, ubicación y equipamiento.

**M5 — Disponibilidad.** Muestra, para un día, la ocupación de cada sala en tramos
de 30 minutos entre las 09:00 y las 18:00. Permite filtrar salas por capacidad.

**M6 — Reservas.** Para reservar se indica la sala, el inicio, el fin, un título y
la cantidad de participantes; quien reserva queda como responsable. Validaciones:
sin superposición en la misma sala, dentro del horario de uso y en tramos de 30
minutos, sin fechas pasadas y sin superar la capacidad de la sala. Cada usuario ve
sus reservas y cancela las propias indicando el motivo; el admin ve todas, las
filtra y puede cancelar cualquiera. La cancelación conserva el registro de quién,
cuándo y por qué.

**T — Despliegue.** Contenedores con Docker Compose (aplicación y base de datos),
pipeline de CI en GitHub Actions que ejecuta los tests en cada cambio y despliegue
en la nube con HTTPS.

## Orden de desarrollo

| Orden | Módulos | Motivo |
|---|---|---|
| 1 | M1 Autenticación | Todo lo demás requiere un usuario identificado |
| 2 | M2 Usuarios, M3 Áreas, M4 Salas | Datos maestros que usan las reservas |
| 3 | M5 Disponibilidad, M6 Reservas | Núcleo del sistema; incluye los tests de superposición |
| 4 | Frontend de usuario y de administración | Sobre la API ya probada |
| T | Despliegue | Transversal: Docker Compose y CI desde el inicio; despliegue en la nube al final |
