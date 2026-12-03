-- =====================================================================
-- Reserva de Salas — Carga inicial de datos
-- Se ejecuta después de schema.sql.
--
-- Salas: las salas de la sede de CREA, con su capacidad, piso y
-- equipamiento (este último es solo informativo).
-- Áreas: nombres de ejemplo. Al implementarlo en la organización se
-- ajustan desde la pantalla de administración de áreas.
-- =====================================================================

-- Áreas ---------------------------------------------------------------
INSERT INTO area (nombre) VALUES
    ('Administración'),
    ('Comunicación'),
    ('Sistemas'),
    ('Técnica');

-- Salas: nombre, capacidad (personas), ubicación y equipamiento -------
INSERT INTO sala (nombre, capacidad, ubicacion, equipamiento) VALUES
    ('101 Enrique Capelle', 18, '1.er piso', NULL),
    ('102',                 10, '1.er piso', NULL),
    ('301 Marcelo Foulon',  12, '3.er piso', 'Zoom Rooms, TVs con cámara full HD/4K'),
    ('302',                  8, '3.er piso', 'Proyector HDMI/VGA y cámara Logitech full HD'),
    ('303',                  8, '3.er piso', 'Proyector HDMI/VGA, sin cámara'),
    ('304',                  8, '3.er piso', 'Zoom Rooms, TVs con cámara Panacast'),
    ('305',                  8, '3.er piso', 'Proyector HDMI/VGA, sin cámara'),
    ('306',                  8, '3.er piso', 'Proyector HDMI/VGA, sin cámara'),
    ('307',                  8, '3.er piso', 'TV con cámara Logitech full HD'),
    ('Pablo Hary',          21, NULL,        'Zoom Rooms, varios TVs, proyector HDMI'),
    ('Sala 510',            40, '5.º piso',  'Proyector HDMI/VGA, sin cámara'),
    ('Sala 4to piso',        5, '4.º piso',  'Espacio flexible: lactancia y reuniones');
-- Administrador inicial -----------------------------------------------
-- No se carga acá: lo crea la aplicación al arrancar, con ADMIN_EMAIL y
-- ADMIN_PASSWORD del archivo .env (que no se sube al repositorio), y con
-- debe_cambiar_password = true para que cambie la contraseña al ingresar.
