# Listado de módulos

Versión final. El sistema tiene dos roles: **usuario** (cualquier persona de la
organización) y **admin** (administrador). El primer admin lo crea la aplicación al
arrancar, con los datos del archivo `.env`.

| # | Módulo | Funcionalidades | Rol | Entidades | Código |
|---|---|---|---|---|---|
| M1 | Autenticación | Registro (solo con email del dominio), inicio y cierre de sesión, cambio de contraseña, límite de intentos | Todos | usuario, area | `rutas/auth.py`, `servicios/auth.py`, `seguridad.py` |
| M2 | Usuarios y auditoría | Listado con filtros y cuentas pendientes, activar o desactivar, cambiar rol o área, restablecer contraseña, ver la auditoría | Admin | usuario, auditoria | `rutas/usuarios.py`, `servicios/usuarios.py`, `servicios/auditoria.py` |
| M3 | Áreas | Alta, modificación, baja lógica y eliminación (solo si nunca se usó) | Admin | area | `rutas/areas.py`, `servicios/areas.py` |
| M4 | Salas | Alta, modificación (nombre, capacidad, ubicación y equipamiento informativo), baja lógica y eliminación (solo si nunca se usó); consulta | Admin (gestión) / Todos (consulta) | sala | `rutas/salas.py`, `servicios/salas.py` |
| M5 | Disponibilidad | Grilla diaria por sala en tramos de 30 minutos (09:00 a 18:00) y filtro por capacidad | Todos | sala, reserva | `rutas/reservas.py`, `servicios/reservas.py` |
| M6 | Reservas | Alta con validaciones, mis reservas, cancelación con motivo; listado general con filtros y cancelación de cualquier reserva | Todos / Admin | reserva, sala, usuario | `rutas/reservas.py`, `servicios/reservas.py` |
| T | Despliegue (transversal) | Docker Compose, CI con tests y despliegue en la nube con HTTPS | — | — | `docker-compose*.yml`, `Caddyfile`, `.github/workflows/ci.yml` |

## Detalle por módulo

**M1 — Autenticación.** Cada persona se registra con nombre, apellido, email,
contraseña (mínimo 8 caracteres) y área. Solo se aceptan emails del dominio de la
organización, guardados en minúsculas. La cuenta nace **inactiva**: el admin la
activa después de verificar que pertenece a esa persona, así nadie se registra con
el email de un compañero. Después de 5 intentos fallidos de inicio de sesión, ese
email queda bloqueado 15 minutos. No hay recuperación de contraseña por correo: el
admin la restablece. La sesión es una cookie firmada que guarda solo el id del
usuario y su `sesion_version`; en cada pedido se lee el usuario de la base, así
una baja o un cambio de rol se aplican en el momento.

**M2 — Usuarios y auditoría.** El admin ve la lista de usuarios con filtros por
estado, área y texto; las cuentas recién registradas aparecen primero, marcadas
como pendientes. Puede activarlas o desactivarlas (desactivar cancela las reservas
futuras de esa persona), cambiar el rol o el área y restablecer la contraseña: el
sistema genera una temporal, se la muestra una sola vez al admin y obliga a
cambiarla en el siguiente ingreso. Cada una de estas acciones, y los cambios en
salas, áreas y cancelaciones, queda en la **auditoría**, que el admin consulta con
un texto legible (ej. "Capacidad: 4 → 6").

**M3 — Áreas.** El admin da de alta, modifica y desactiva áreas. Un área inactiva
no se ofrece al registrarse. Solo se puede eliminar un área que nunca se usó; si
tiene usuarios o reservas, se desactiva para no perder el historial.

**M4 — Salas.** El admin da de alta, modifica y desactiva salas. No se puede bajar
la capacidad por debajo de los participantes de una reserva futura. Desactivar una
sala la saca de la grilla y cancela sus reservas futuras con el motivo "Sala dada
de baja". Solo se puede eliminar una sala que nunca tuvo reservas. Todos pueden
consultar las salas, su capacidad, ubicación y equipamiento.

**M5 — Disponibilidad.** Muestra, para un día, la ocupación de cada sala activa en
tramos de 30 minutos entre las 09:00 y las 18:00, con el título, el responsable y
el área de cada reserva. Permite filtrar por capacidad y cambiar de día. Desde la
grilla se elige el horario libre tocando el tramo de inicio y el de fin.

**M6 — Reservas.** Para reservar se indica la sala, el día, el inicio, el fin, un
título y la cantidad de participantes; quien reserva queda como responsable y la
reserva guarda su área. Validaciones: sin superposición en la misma sala (la
garantiza la base, incluso con dos pedidos simultáneos), dentro del horario de uso
y en tramos de 30 minutos, no en el pasado ni a más de 60 días, sala activa y sin
superar su capacidad. Cada usuario ve sus reservas y cancela las propias, antes de
que empiecen, indicando el motivo; el admin ve todas, las filtra y puede cancelar
cualquiera. La cancelación conserva quién, cuándo y por qué.

**T — Despliegue.** Contenedores con Docker Compose: en desarrollo, la aplicación
y la base; en producción se agrega Caddy, que da HTTPS con certificado automático.
GitHub Actions corre los tests contra un PostgreSQL real en cada cambio y falla si
la cobertura baja del 80 %. El sistema está publicado en un servidor de AWS en
`https://proyectosalas.redcrea.org.ar`.

## Pantallas

| Pantalla | Archivo | Módulo | Rol |
|---|---|---|---|
| Inicio de sesión | `index.html` | M1 | Todos |
| Registro | `registro.html` | M1 | Todos |
| Cambiar contraseña | `cambiar-password.html` | M1 | Logueado |
| Grilla y reservar | `grilla.html` | M5, M6 | Logueado |
| Mis reservas | `mis-reservas.html` | M6 | Logueado |
| Usuarios | `admin-usuarios.html` | M2 | Admin |
| Auditoría | `admin-auditoria.html` | M2 | Admin |
| Áreas | `admin-areas.html` | M3 | Admin |
| Salas | `admin-salas.html` | M4 | Admin |
| Todas las reservas | `admin-reservas.html` | M6 | Admin |

## Orden de desarrollo

| Orden | Módulos | Motivo |
|---|---|---|
| 1 | Esquema de la base, M1 Autenticación | Todo lo demás requiere un usuario identificado |
| 2 | M2 Usuarios, M3 Áreas, M4 Salas | Datos maestros que usan las reservas |
| 3 | M5 Disponibilidad, M6 Reservas | Núcleo del sistema; incluye los tests de superposición |
| 4 | Frontend de usuario y de administración | Sobre la API ya probada |
| T | Despliegue | Transversal: Docker Compose y CI desde el inicio; despliegue en la nube al final |
