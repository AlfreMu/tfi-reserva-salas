-- =====================================================================
-- Reserva de Salas — Esquema de la base de datos
-- Motor: PostgreSQL 16. Este archivo es la única fuente del esquema.
-- Las fechas se guardan como TIMESTAMPTZ; la zona horaria del negocio
-- (America/Argentina/Buenos_Aires) la aplica la aplicación al mostrar y
-- al validar el horario de uso.
-- =====================================================================

-- btree_gist permite combinar una igualdad (sala_id) con una
-- superposición de rangos (&&) en la restricción EXCLUDE de reserva.
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ---------------------------------------------------------------------
-- area: áreas de la organización. Cada usuario pertenece a una.
-- ---------------------------------------------------------------------
CREATE TABLE area (
    id      INTEGER GENERATED ALWAYS AS IDENTITY,
    nombre  VARCHAR(80) NOT NULL,
    activa  BOOLEAN     NOT NULL DEFAULT true,

    CONSTRAINT pk_area PRIMARY KEY (id)
);
-- Único sin distinguir mayúsculas: "Comunicación" = "comunicación".
CREATE UNIQUE INDEX uq_area_nombre ON area (lower(nombre));

-- ---------------------------------------------------------------------
-- sala: salas de reunión que se pueden reservar.
-- ---------------------------------------------------------------------
CREATE TABLE sala (
    id            INTEGER GENERATED ALWAYS AS IDENTITY,
    nombre        VARCHAR(80)  NOT NULL,
    capacidad     INTEGER      NOT NULL,
    ubicacion     VARCHAR(80),
    -- Texto informativo (qué hay en la sala): no se gestiona ni se filtra.
    equipamiento  VARCHAR(255),
    activa        BOOLEAN      NOT NULL DEFAULT true,

    CONSTRAINT pk_sala           PRIMARY KEY (id),
    CONSTRAINT ck_sala_capacidad CHECK (capacidad > 0)
);
CREATE UNIQUE INDEX uq_sala_nombre ON sala (lower(nombre));

-- ---------------------------------------------------------------------
-- usuario: una cuenta por persona, con su área y su rol.
-- ---------------------------------------------------------------------
CREATE TABLE usuario (
    id                     INTEGER GENERATED ALWAYS AS IDENTITY,
    nombre                 VARCHAR(80)  NOT NULL,
    apellido               VARCHAR(80)  NOT NULL,
    email                  VARCHAR(120) NOT NULL,
    password_hash          VARCHAR(255) NOT NULL,
    area_id                INTEGER      NOT NULL,
    rol                    VARCHAR(10)  NOT NULL DEFAULT 'usuario',
    -- Una cuenta nueva nace inactiva: el admin la activa después de
    -- verificar que pertenece a esa persona.
    activo                 BOOLEAN      NOT NULL DEFAULT false,
    -- true cuando el admin restableció la contraseña: se exige cambiarla
    -- en el siguiente ingreso.
    debe_cambiar_password  BOOLEAN      NOT NULL DEFAULT false,
    -- Sube al desactivar, cambiar el rol o cambiar la contraseña. La
    -- cookie de sesión guarda este número: si no coincide, la sesión
    -- deja de valer.
    sesion_version         INTEGER      NOT NULL DEFAULT 0,
    creado_en              TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT pk_usuario            PRIMARY KEY (id),
    CONSTRAINT uq_usuario_email      UNIQUE (email),
    CONSTRAINT fk_usuario_area       FOREIGN KEY (area_id) REFERENCES area (id),
    CONSTRAINT ck_usuario_rol        CHECK (rol IN ('usuario', 'admin')),
    -- La aplicación guarda el email en minúsculas; la base lo exige para
    -- que "Juan@crea.org.ar" y "juan@crea.org.ar" no sean dos cuentas.
    CONSTRAINT ck_usuario_email_min  CHECK (email = lower(email))
);

-- ---------------------------------------------------------------------
-- reserva: uso de una sala en un rango horario. Las cancelaciones no se
-- borran: cambian el estado y registran quién, cuándo y por qué.
-- ---------------------------------------------------------------------
CREATE TABLE reserva (
    id                  INTEGER GENERATED ALWAYS AS IDENTITY,
    sala_id             INTEGER      NOT NULL,
    usuario_id          INTEGER      NOT NULL,
    -- Área del usuario al momento de reservar: el historial no cambia si
    -- después la persona cambia de área.
    area_id             INTEGER      NOT NULL,
    titulo              VARCHAR(120) NOT NULL,
    inicio              TIMESTAMPTZ  NOT NULL,
    fin                 TIMESTAMPTZ  NOT NULL,
    participantes       INTEGER      NOT NULL,
    estado              VARCHAR(10)  NOT NULL DEFAULT 'confirmada',
    creada_en           TIMESTAMPTZ  NOT NULL DEFAULT now(),
    cancelada_en        TIMESTAMPTZ,
    cancelada_por       INTEGER,
    motivo_cancelacion  VARCHAR(255),

    CONSTRAINT pk_reserva                PRIMARY KEY (id),
    CONSTRAINT fk_reserva_sala           FOREIGN KEY (sala_id)       REFERENCES sala (id),
    CONSTRAINT fk_reserva_usuario        FOREIGN KEY (usuario_id)    REFERENCES usuario (id),
    CONSTRAINT fk_reserva_area           FOREIGN KEY (area_id)       REFERENCES area (id),
    CONSTRAINT fk_reserva_cancelada_por  FOREIGN KEY (cancelada_por) REFERENCES usuario (id),

    CONSTRAINT ck_reserva_horario        CHECK (fin > inicio),
    CONSTRAINT ck_reserva_participantes  CHECK (participantes > 0),
    CONSTRAINT ck_reserva_estado         CHECK (estado IN ('confirmada', 'cancelada')),

    -- Tramos de 30 minutos: los segundos desde 1970 de inicio y fin son
    -- múltiplos de 1800. No depende de la zona horaria (Argentina está
    -- desfasada en horas enteras).
    CONSTRAINT ck_reserva_tramos CHECK (
        mod(extract(epoch FROM inicio), 1800) = 0
        AND mod(extract(epoch FROM fin), 1800) = 0
    ),

    -- Coherencia de la cancelación: una reserva cancelada tiene los tres
    -- datos de cancelación; una confirmada no tiene ninguno.
    CONSTRAINT ck_reserva_cancelacion CHECK (
        (estado = 'confirmada'
            AND cancelada_en IS NULL
            AND cancelada_por IS NULL
            AND motivo_cancelacion IS NULL)
        OR
        (estado = 'cancelada'
            AND cancelada_en IS NOT NULL
            AND cancelada_por IS NOT NULL
            AND motivo_cancelacion IS NOT NULL)
    ),

    -- Solo se cancela antes de que empiece: una reserva pasada o en curso
    -- no se modifica, así el historial queda intacto.
    CONSTRAINT ck_reserva_cancelacion_previa CHECK (
        estado = 'confirmada' OR cancelada_en < inicio
    ),

    -- No superposición: no puede haber dos reservas confirmadas de la misma
    -- sala cuyos rangos se pisen. tstzrange es [inicio, fin): incluye el
    -- inicio y excluye el fin, así 09:00-10:00 y 10:00-11:00 no chocan.
    -- La garantiza la base, aun si dos pedidos llegan al mismo tiempo.
    CONSTRAINT ex_reserva_sin_superposicion EXCLUDE USING gist (
        sala_id WITH =,
        tstzrange(inicio, fin) WITH &&
    ) WHERE (estado = 'confirmada')
);

-- Grilla diaria (reservas de una sala en un día).
CREATE INDEX ix_reserva_sala_inicio ON reserva (sala_id, inicio);
-- "Mis reservas" (reservas de un usuario ordenadas por fecha).
CREATE INDEX ix_reserva_usuario_inicio ON reserva (usuario_id, inicio);

-- ---------------------------------------------------------------------
-- auditoria: registro de las acciones administrativas (activar o
-- desactivar cuentas, cambiar rol o área, restablecer contraseñas,
-- cambios en salas y áreas). Solo se insertan filas.
-- ---------------------------------------------------------------------
CREATE TABLE auditoria (
    id          INTEGER GENERATED ALWAYS AS IDENTITY,
    usuario_id  INTEGER      NOT NULL,
    accion      VARCHAR(40)  NOT NULL,
    entidad     VARCHAR(20)  NOT NULL,
    entidad_id  INTEGER      NOT NULL,
    detalle     VARCHAR(255),
    creado_en   TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT pk_auditoria          PRIMARY KEY (id),
    CONSTRAINT fk_auditoria_usuario  FOREIGN KEY (usuario_id) REFERENCES usuario (id),
    CONSTRAINT ck_auditoria_entidad  CHECK (entidad IN ('usuario', 'area', 'sala', 'reserva'))
);
CREATE INDEX ix_auditoria_creado_en ON auditoria (creado_en);
