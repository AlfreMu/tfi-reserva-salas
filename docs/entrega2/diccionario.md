# Diccionario de datos

Motor: **PostgreSQL 16**. El esquema completo está en `db/schema.sql` y usa la
extensión `btree_gist`, necesaria para la restricción de no superposición.

**Convenciones.** PK: clave primaria. FK: clave foránea. UK: valor único. Todas las
restricciones tienen nombre: `pk_` (clave primaria), `uq_` (único), `fk_` (foránea),
`ck_` (CHECK), `ex_` (exclusión) e `ix_` (índice). Las fechas se guardan con zona
horaria (`TIMESTAMPTZ`). No se borran registros: áreas, salas y usuarios tienen
baja lógica, y las reservas canceladas se conservan.

## Tabla `area`

Áreas de la organización. Cada usuario pertenece a una.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador del área |
| nombre | VARCHAR(80) | No | UK | — | Nombre del área (ej. "Comunicación") |
| activa | BOOLEAN | No | — | true | Baja lógica: un área inactiva no se ofrece al registrarse |

Restricciones: `pk_area`, `uq_area_nombre`.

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
| activo | BOOLEAN | No | — | true | Baja lógica: un usuario inactivo no puede iniciar sesión |
| creado_en | TIMESTAMPTZ | No | — | now() | Fecha de alta |

Restricciones:
- `pk_usuario`, `uq_usuario_email`, `fk_usuario_area`.
- `ck_usuario_rol`: el rol solo puede ser `'usuario'` o `'admin'`.
- `ck_usuario_email_min`: el email se guarda en minúsculas, para que
  "Juan@crea.org.ar" y "juan@crea.org.ar" no sean dos cuentas distintas.

## Tabla `sala`

Salas de reunión que se pueden reservar.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador de la sala |
| nombre | VARCHAR(80) | No | UK | — | Nombre de la sala (ej. "301 Marcelo Foulon") |
| capacidad | INTEGER | No | — | — | Cantidad máxima de personas; mayor que 0 |
| ubicacion | VARCHAR(80) | Sí | — | — | Piso o sector (ej. "3.er piso") |
| equipamiento | VARCHAR(255) | Sí | — | — | Texto informativo de la sala (ej. "Proyector HDMI/VGA, sin cámara"). No se gestiona ni se filtra |
| activa | BOOLEAN | No | — | true | Baja lógica: deja de aparecer en la grilla y conserva su historial |

Restricciones: `pk_sala`, `uq_sala_nombre`, `ck_sala_capacidad` (capacidad > 0).

## Tabla `reserva`

Uso de una sala en un rango horario. Quien reserva es el responsable. Las
cancelaciones no se borran: cambian el estado y registran quién, cuándo y por qué.

| Campo | Tipo | Nulo | Clave | Default | Descripción |
|---|---|---|---|---|---|
| id | INTEGER IDENTITY | No | PK | automático | Identificador de la reserva |
| sala_id | INTEGER | No | FK → sala.id | — | Sala reservada |
| usuario_id | INTEGER | No | FK → usuario.id | — | Quien reserva (responsable) |
| titulo | VARCHAR(120) | No | — | — | Motivo o título de la reunión |
| inicio | TIMESTAMPTZ | No | — | — | Fecha y hora de inicio |
| fin | TIMESTAMPTZ | No | — | — | Fecha y hora de fin; posterior al inicio |
| participantes | INTEGER | No | — | — | Cantidad de personas; mayor que 0 |
| estado | VARCHAR(10) | No | — | 'confirmada' | 'confirmada' o 'cancelada' |
| creada_en | TIMESTAMPTZ | No | — | now() | Fecha de creación |
| cancelada_en | TIMESTAMPTZ | Sí | — | — | Fecha de cancelación |
| cancelada_por | INTEGER | Sí | FK → usuario.id | — | Quién canceló |
| motivo_cancelacion | VARCHAR(255) | Sí | — | — | Motivo de la cancelación |

Restricciones:
- `pk_reserva`, `fk_reserva_sala`, `fk_reserva_usuario`, `fk_reserva_cancelada_por`.
- `ck_reserva_horario`: `fin > inicio`.
- `ck_reserva_participantes`: `participantes > 0`.
- `ck_reserva_estado`: el estado solo puede ser `'confirmada'` o `'cancelada'`.
- `ck_reserva_cancelacion`: si la reserva está cancelada, `cancelada_en`,
  `cancelada_por` y `motivo_cancelacion` son obligatorios; si está confirmada,
  quedan vacíos.
- `ex_reserva_sin_superposicion`: no puede haber dos reservas **confirmadas** de la
  misma sala cuyos horarios se superpongan. Se define como
  `EXCLUDE USING gist (sala_id WITH =, tstzrange(inicio, fin) WITH &&) WHERE (estado = 'confirmada')`.
  El rango incluye el inicio y excluye el fin, por lo que 09:00–10:00 y 10:00–11:00
  no se superponen. La garantiza la base, aun si dos pedidos llegan al mismo tiempo.
  Una reserva cancelada libera el horario.

## Relaciones

| Relación | Cardinalidad | Clave foránea |
|---|---|---|
| Un área tiene muchos usuarios | area 1 — N usuario | usuario.area_id |
| Un usuario hace muchas reservas (como responsable) | usuario 1 — N reserva | reserva.usuario_id |
| Una sala tiene muchas reservas | sala 1 — N reserva | reserva.sala_id |
| Un usuario cancela muchas reservas (opcional) | usuario 0..1 — N reserva | reserva.cancelada_por |

## Índices

- Las claves primarias y los valores únicos crean su índice automáticamente.
- `ix_reserva_sala_inicio` sobre `reserva (sala_id, inicio)`: acelera la grilla
  diaria (reservas de una sala en un día).
- La restricción `ex_reserva_sin_superposicion` crea su propio índice GiST.

## Reglas que valida la aplicación

Estas reglas no las controla la base, porque dependen de la configuración, de otra
tabla o de quién hace el pedido:

| Regla | Motivo |
|---|---|
| El email pertenece al dominio permitido (`crea.org.ar`) | El dominio es configurable (`ALLOWED_EMAIL_DOMAIN`), no fijo en la base |
| La reserva está dentro del horario de uso (09:00 a 18:00) y en tramos de 30 minutos | Es una regla de negocio que puede cambiar |
| La reserva no es en el pasado | Depende del momento del pedido |
| Los participantes no superan la capacidad de la sala | Requiere leer la tabla `sala` |
| Solo el dueño de la reserva o un admin puede cancelarla | Depende de quién hace el pedido |

## Carga inicial (`db/seed.sql`)

- 12 salas de la sede de CREA, con su capacidad, piso y equipamiento.
- Áreas con nombres provisorios, a reemplazar por las reales.
- Un usuario administrador inicial, para poder ingresar la primera vez.
