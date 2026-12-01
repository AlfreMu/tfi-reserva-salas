-- =====================================================================
-- Reserva de Salas — Carga inicial de datos
-- Se ejecuta después de schema.sql.
--
-- Salas: datos reales de la sede de CREA. El piso se deduce del número
-- de la sala (marcado "confirmar"). El equipamiento es solo informativo.
-- Áreas: nombres PROVISORIOS, reemplazar en las líneas "REEMPLAZAR".
-- =====================================================================

-- Áreas ---------------------------------------------------------------
INSERT INTO area (nombre) VALUES
    ('Administración'),   -- REEMPLAZAR
    ('Comunicación'),     -- REEMPLAZAR
    ('Sistemas'),         -- REEMPLAZAR
    ('Técnica');          -- REEMPLAZAR

-- Salas: nombre, capacidad (personas), ubicación y equipamiento -------
INSERT INTO sala (nombre, capacidad, ubicacion, equipamiento) VALUES
    ('101 Enrique Capelle', 18, '1.er piso', NULL),                                        -- confirmar piso
    ('102',                 10, '1.er piso', NULL),                                        -- confirmar piso
    ('301 Marcelo Foulon',  12, '3.er piso', 'Zoom Rooms, TVs con cámara full HD/4K'),     -- confirmar piso
    ('302',                  8, '3.er piso', 'Proyector HDMI/VGA y cámara Logitech full HD'), -- confirmar piso
    ('303',                  8, '3.er piso', 'Proyector HDMI/VGA, sin cámara'),            -- confirmar piso
    ('304',                  8, '3.er piso', 'Zoom Rooms, TVs con cámara Panacast'),       -- confirmar piso
    ('305',                  8, '3.er piso', 'Proyector HDMI/VGA, sin cámara'),            -- confirmar piso
    ('306',                  8, '3.er piso', 'Proyector HDMI/VGA, sin cámara'),            -- confirmar piso
    ('307',                  8, '3.er piso', 'TV con cámara Logitech full HD'),            -- confirmar piso
    ('Pablo Hary',          21, NULL,        'Zoom Rooms, varios TVs, proyector HDMI'),
    ('Sala 510',            40, '5.º piso',  'Proyector HDMI/VGA, sin cámara'),            -- confirmar piso
    ('Sala 4to piso',        5, '4.º piso',  'Espacio flexible: lactancia y reuniones');

-- Administrador inicial -----------------------------------------------
-- No se carga acá: lo crea la aplicación al arrancar, con ADMIN_EMAIL y
-- ADMIN_PASSWORD del archivo .env (que no se sube al repositorio), y con
-- debe_cambiar_password = true para que cambie la contraseña al ingresar.
