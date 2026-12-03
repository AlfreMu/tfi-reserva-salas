# Diccionario de datos

Versión final. Incluye los cambios hechos después de la segunda entrega (área en
la reserva, control de sesión, contraseña temporal, auditoría y nuevas
restricciones). El esquema completo está en `db/schema.sql`, que es la única
fuente del esquema.

Motor: **PostgreSQL 16**, con la extensión `btree_gist`, necesaria para la
restricción de no superposición.

**Convenciones.** PK: clave primaria. FK: clave foránea. UK: valor único. Todas las
restricciones tienen nombre: `pk_` (clave primaria), `uq_` (único), `fk_` (foránea),
`ck_` (CHECK), `ex_` (exclusión) e `ix_` (índice). Las fechas se guardan con zona
horaria (`TIMESTAMPTZ`); la aplicación las muestra en hora de Argentina.

**Bajas.** Las reservas nunca se borran: se cancelan y se conserva quién, cuándo y
por qué. Áreas, salas y usuarios tienen baja lógica (`activa` / `activo`). Un área o
una sala solo se puede **eliminar** si nunca se usó (sin usuarios ni reservas);
si tiene historial, solo se desactiva.

## Diagramas

- DER conceptual (notación de Chen): `der_conceptual.png`
- DER lógico (notación pata de gallo): `der_logico.png`

## Tabla `area`

Áreas de la organización. Cada usuario pertenece a una.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador del área |
| nombre | VARCHAR(80) | No | UK | — | Nombre del área (ej. "Comunicación") |
| activa | BOOLEAN | No | — | true | Baja lógica: un área inactiva no se ofrece al registrarse |

Restricciones: `pk_area`; `uq_area_nombre`, único sobre `lower(nombre)`:
"Comunicación" y "comunicación" se consideran el mismo nombre.

## Tabla `sala`

Salas de reunión que se pueden reservar.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador de la sala |
| nombre | VARCHAR(80) | No | UK | — | Nombre de la sala (ej. "301 Marcelo Foulon") |
| capacidad | INTEGER | No | — | — | Cantidad máxima de personas; mayor que 0 |
| ubicacion | VARCHAR(80) | Sí | — | — | Piso o sector (ej. "3.er piso") |
| equipamiento | VARCHAR(255) | Sí | — | — | Texto informativo (ej. "Proyector HDMI/VGA, sin cámara"). No se gestiona ni se filtra |
| activa | BOOLEAN | No | — | true | Baja lógica: deja de aparecer en la grilla y conserva su historial |

Restricciones: `pk_sala`, `uq_sala_nombre` (único sobre `lower(nombre)`),
`ck_sala_capacidad` (capacidad > 0).

## Tabla `usuario`

Una cuenta por persona, con su área y su rol.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador del usuario |
| nombre | VARCHAR(80) | No | — | — | Nombre |
| apellido | VARCHAR(80) | No | — | — | Apellido |
| email | VARCHAR(120) | No | UK | — | Correo de la organización, en minúsculas |
| password_hash | VARCHAR(255) | No | — | — | Hash bcrypt de la contraseña; nunca se guarda en texto plano |
| area_id | INTEGER | No | FK → area.id | — | Área a la que pertenece |
| rol | VARCHAR(10) | No | — | 'usuario' | 'usuario' o 'admin' |
| activo | BOOLEAN | No | — | **false** | La cuenta nace inactiva: el admin la activa después de verificar que pertenece a esa persona. Un usuario inactivo no puede iniciar sesión |
| debe_cambiar_password | BOOLEAN | No | — | false | true cuando el admin restableció la contraseña: en el siguiente ingreso solo puede cambiarla |
| sesion_version | INTEGER | No | — | 0 | Sube al desactivar la cuenta, cambiar el rol o cambiar la contraseña. La cookie de sesión guarda este número: si no coincide, la sesión deja de valer |
| creado_en | TIMESTAMPTZ | No | — | now() | Fecha de alta |

Restricciones:
- `pk_usuario`, `uq_usuario_email`, `fk_usuario_area`.
- `ck_usuario_rol`: el rol solo puede ser `'usuario'` o `'admin'`.
- `ck_usuario_email_min`: el email se guarda en minúsculas, para que
  "Juan@crea.org.ar" y "juan@crea.org.ar" no sean dos cuentas distintas.

## Tabla `reserva`

Uso de una sala en un rango horario. Quien reserva es el responsable. Las
cancelaciones no se borran: cambian el estado y registran quién, cuándo y por qué.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador de la reserva |
| sala_id | INTEGER | No | FK → sala.id | — | Sala reservada |
| usuario_id | INTEGER | No | FK → usuario.id | — | Quien reserva (responsable) |
| area_id | INTEGER | No | FK → area.id | — | Área del usuario **al momento de reservar**. Si después la persona cambia de área, el historial no cambia |
| titulo | VARCHAR(120) | No | — | — | Título de la reunión |
| inicio | TIMESTAMPTZ | No | — | — | Fecha y hora de inicio |
| fin | TIMESTAMPTZ | No | — | — | Fecha y hora de fin; posterior al inicio |
| participantes | INTEGER | No | — | — | Cantidad de personas; mayor que 0 |
| estado | VARCHAR(10) | No | — | 'confirmada' | 'confirmada' o 'cancelada' |
| creada_en | TIMESTAMPTZ | No | — | now() | Fecha de creación |
| cancelada_en | TIMESTAMPTZ | Sí | — | — | Fecha de cancelación |
| cancelada_por | INTEGER | Sí | FK → usuario.id | — | Quién canceló |
| motivo_cancelacion | VARCHAR(255) | Sí | — | — | Motivo de la cancelación |

Restricciones:
- `pk_reserva`, `fk_reserva_sala`, `fk_reserva_usuario`, `fk_reserva_area`,
  `fk_reserva_cancelada_por`.
- `ck_reserva_horario`: `fin > inicio`.
- `ck_reserva_participantes`: `participantes > 0`.
- `ck_reserva_estado`: el estado solo puede ser `'confirmada'` o `'cancelada'`.
- `ck_reserva_tramos`: inicio y fin caen en tramos de 30 minutos (los segundos
  desde 1970 son múltiplos de 1800). No depende de la zona horaria, porque
  Argentina está desfasada en horas enteras.
- `ck_reserva_cancelacion`: si la reserva está cancelada, `cancelada_en`,
  `cancelada_por` y `motivo_cancelacion` son obligatorios; si está confirmada,
  quedan vacíos.
- `ck_reserva_cancelacion_previa`: solo se cancela antes de que empiece
  (`cancelada_en < inicio`). Una reserva pasada o en curso no se modifica.
- `ex_reserva_sin_superposicion`: no puede haber dos reservas **confirmadas** de la
  misma sala cuyos horarios se superpongan:
  `EXCLUDE USING gist (sala_id WITH =, tstzrange(inicio, fin) WITH &&) WHERE (estado = 'confirmada')`.
  El rango incluye el inicio y excluye el fin, por lo que 09:00–10:00 y 10:00–11:00
  no se superponen. La garantiza la base, aun si dos pedidos llegan al mismo
  tiempo. Una reserva cancelada libera el horario.

## Tabla `auditoria`

Registro de las acciones administrativas. Solo se insertan filas: nunca se
modifican ni se borran.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador del registro |
| usuario_id | INTEGER | No | FK → usuario.id | — | Quién hizo la acción |
| accion | VARCHAR(40) | No | — | — | Qué hizo (ej. `activar_usuario`, `restablecer_password`, `modificar_sala`, `cancelar_reserva`) |
| entidad | VARCHAR(20) | No | — | — | Sobre qué tipo de dato: `usuario`, `area`, `sala` o `reserva` |
| entidad_id | INTEGER | No | — | — | Identificador del dato afectado |
| detalle | VARCHAR(255) | Sí | — | — | Descripción legible (ej. "Capacidad: 4 → 6") |
| creado_en | TIMESTAMPTZ | No | — | now() | Cuándo se hizo |

Restricciones: `pk_auditoria`, `fk_auditoria_usuario`, `ck_auditoria_entidad`
(solo los cuatro tipos de dato).

`entidad_id` no es clave foránea a propósito: apunta a tablas distintas según
`entidad`, y además el registro tiene que seguir existiendo aunque el área o la
sala se elimine. Por eso el nombre de lo eliminado queda escrito en `detalle`.

## Relaciones

| Relación | Cardinalidad | Clave foránea |
|---|---|---|
| Un área tiene muchos usuarios | area 1 — N usuario | usuario.area_id |
| Un usuario hace muchas reservas (como responsable) | usuario 1 — N reserva | reserva.usuario_id |
| Una sala tiene muchas reservas | sala 1 — N reserva | reserva.sala_id |
| Cada reserva se imputa al área que tenía el usuario al reservar | area 1 — N reserva | reserva.area_id |
| Un usuario cancela muchas reservas (opcional) | usuario 0..1 — N reserva | reserva.cancelada_por |
| Un usuario (admin) genera muchos registros de auditoría | usuario 1 — N auditoria | auditoria.usuario_id |

## Índices

- Las claves primarias y los valores únicos crean su índice automáticamente.
- `ix_reserva_sala_inicio` sobre `reserva (sala_id, inicio)`: la grilla diaria.
- `ix_reserva_usuario_inicio` sobre `reserva (usuario_id, inicio)`: "Mis reservas".
- `ix_auditoria_creado_en` sobre `auditoria (creado_en)`: la auditoría se lista de
  la más nueva a la más vieja.
- La restricción `ex_reserva_sin_superposicion` crea su propio índice GiST.

## Reglas que valida la aplicación

Estas reglas no las controla la base, porque dependen de la configuración, de otra
tabla o de quién hace el pedido. Cada una tiene su test. El listado completo de
reglas está en `docs/decisiones.md`.

| Regla | Motivo |
|---|---|
| El email pertenece al dominio permitido (`crea.org.ar`) | El dominio es configurable (`ALLOWED_EMAIL_DOMAIN`), no fijo en la base |
| La reserva está dentro del horario de uso (09:00 a 18:00, hora de Argentina) | Es una regla de negocio configurable |
| La reserva no es en el pasado ni más de 60 días adelante | Depende del momento del pedido |
| Los participantes no superan la capacidad de la sala, y la sala está activa | Requiere leer la tabla `sala` |
| No se baja la capacidad de una sala por debajo de una reserva futura | Requiere leer las reservas |
| Desactivar una sala o un usuario cancela sus reservas futuras | Se hace en la misma transacción que la baja |
| Solo el dueño de la reserva o un admin puede cancelarla | Depende de quién hace el pedido |

## Carga inicial (`db/seed.sql`)

- 12 salas de la sede de CREA, con su capacidad, piso y equipamiento.
- Áreas de ejemplo; al implementarlo en la organización se ajustan desde la
  administración de áreas.
- El administrador inicial **no** está en el seed: la aplicación lo crea al
  arrancar con `ADMIN_EMAIL` y `ADMIN_PASSWORD` del archivo `.env`, así la
  contraseña nunca queda en el repositorio. Debe cambiarla en el primer ingreso.
