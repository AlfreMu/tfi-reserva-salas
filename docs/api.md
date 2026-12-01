# Contrato de la API

Todas las rutas empiezan con `/api`, reciben y devuelven **JSON** y usan la
cookie de sesión `sesion`. Los errores devuelven `{"detail": "mensaje en español"}`.
Las reglas de negocio están en `docs/decisiones.md`.

**Fechas y horas.** Lo que envía el frontend está en **hora de Argentina**
(`fecha` = `"YYYY-MM-DD"`, horas = `"HH:MM"`). Lo que devuelve la API en campos
`inicio`, `fin`, `creada_en`, `cancelada_en` es **ISO 8601 con zona**
(`"2026-12-02T09:00:00-03:00"`), ya convertido a hora de Argentina.

**Códigos.** 200 ok · 201 creado · 204 sin contenido · 400 regla de negocio
violada · 401 sin sesión o sesión inválida · 403 sin permiso o debe cambiar la
contraseña · 404 no existe · 409 conflicto (sala ocupada, nombre o email
repetido) · 422 datos con formato inválido · 429 demasiados intentos.

## Objetos

```jsonc
// Usuario
{"id": 1, "nombre": "Ana", "apellido": "Gómez", "email": "ana@crea.org.ar",
 "rol": "usuario", "activo": true, "area_id": 2, "area": "Comunicación",
 "debe_cambiar_password": false}

// Area
{"id": 2, "nombre": "Comunicación", "activa": true}

// Sala
{"id": 3, "nombre": "301 Marcelo Foulon", "capacidad": 12, "ubicacion": "3.er piso",
 "equipamiento": "Zoom Rooms, TVs con cámara full HD/4K", "activa": true}

// Reserva
{"id": 10, "sala_id": 3, "sala": "301 Marcelo Foulon",
 "usuario_id": 1, "responsable": "Ana Gómez", "area": "Comunicación",
 "titulo": "Reunión de equipo", "participantes": 6,
 "inicio": "2026-12-02T09:00:00-03:00", "fin": "2026-12-02T10:30:00-03:00",
 "estado": "confirmada", "creada_en": "...",
 "cancelada_en": null, "cancelada_por": null, "motivo_cancelacion": null}
```

## M1 Autenticación — `app/rutas/auth.py` (sesión A)

| Método y ruta | Quién | Cuerpo | Respuesta |
|---|---|---|---|
| `GET /api/auth/areas` | Público | — | `[Area]` activas, para el formulario de registro |
| `POST /api/auth/registro` | Público | `{nombre, apellido, email, password, area_id}` | 201 `{"mensaje": "Cuenta creada. Un administrador debe activarla."}` · 400 dominio no permitido · 409 email repetido |
| `POST /api/auth/login` | Público | `{email, password}` | 200 `Usuario` · 401 credenciales inválidas · 403 cuenta inactiva · 429 demasiados intentos |
| `POST /api/auth/logout` | Logueado | — | 204 |
| `GET /api/auth/yo` | Logueado | — | 200 `Usuario` (incluye `debe_cambiar_password`) |
| `POST /api/auth/cambiar-password` | Logueado | `{actual, nueva}` | 204 · 400 actual incorrecta o nueva débil (mínimo 8 caracteres) |

Si `debe_cambiar_password` es `true`, todas las rutas salvo `yo`, `logout` y
`cambiar-password` responden 403; el frontend debe mostrar el cambio de contraseña.

## M2 Usuarios — `app/rutas/usuarios.py` (sesión A, solo admin)

| Método y ruta | Cuerpo / parámetros | Respuesta |
|---|---|---|
| `GET /api/usuarios` | `?activo=true/false&area_id=&q=` (q busca en nombre, apellido o email) | `[Usuario]` con `pendiente` (cuenta recién registrada, nunca activada ni desactivada); las pendientes primero |
| `PATCH /api/usuarios/{id}` | `{activo?, rol?, area_id?}` | 200 `Usuario`. Desactivar cancela sus reservas futuras. |
| `POST /api/usuarios/{id}/restablecer-password` | — | 200 `{"password_temporal": "..."}` |
| `GET /api/auditoria` | `?limite=100` | `[{id, usuario, accion, entidad, entidad_id, objeto, detalle, creado_en}]`. `objeto` es el nombre de lo afectado (null si se eliminó; el nombre queda en `detalle`). `detalle` es texto legible, ej. "Capacidad: 4 → 6". |

## M3 Áreas — `app/rutas/areas.py` (sesión B)

| Método y ruta | Quién | Cuerpo / parámetros | Respuesta |
|---|---|---|---|
| `GET /api/areas` | Logueado | `?todas=true` (solo admin: incluye inactivas) | `[Area]` |
| `POST /api/areas` | Admin | `{nombre}` | 201 `Area` · 409 nombre repetido |
| `PATCH /api/areas/{id}` | Admin | `{nombre?, activa?}` | 200 `Area` |
| `DELETE /api/areas/{id}` | Admin | — | 204 · 409 si tiene usuarios o reservas (se conserva por trazabilidad: desactivarla) |

## M4 Salas — `app/rutas/salas.py` (sesión B)

| Método y ruta | Quién | Cuerpo / parámetros | Respuesta |
|---|---|---|---|
| `GET /api/salas` | Logueado | `?capacidad_min=&todas=true` (todas: solo admin) | `[Sala]` |
| `POST /api/salas` | Admin | `{nombre, capacidad, ubicacion?, equipamiento?}` | 201 `Sala` · 409 nombre repetido |
| `PATCH /api/salas/{id}` | Admin | `{nombre?, capacidad?, ubicacion?, equipamiento?, activa?}` | 200 `Sala` · 400 capacidad menor que una reserva futura. Desactivar cancela sus reservas futuras. |
| `DELETE /api/salas/{id}` | Admin | — | 204 · 409 si tiene reservas (se conserva por trazabilidad: desactivarla) |

## M5 Disponibilidad y M6 Reservas — `app/rutas/reservas.py` (sesión B)

| Método y ruta | Quién | Cuerpo / parámetros | Respuesta |
|---|---|---|---|
| `GET /api/disponibilidad` | Logueado | `?fecha=YYYY-MM-DD&capacidad_min=` | ver abajo |
| `POST /api/reservas` | Logueado | `{sala_id, fecha, hora_inicio, hora_fin, titulo, participantes}` | 201 `Reserva` · 400 regla violada · 409 sala ocupada |
| `GET /api/reservas/mias` | Logueado | `?incluir_pasadas=false` | `[Reserva]` ordenadas por inicio |
| `GET /api/reservas` | Admin | `?desde=&hasta=&sala_id=&usuario_id=&estado=` | `[Reserva]` |
| `POST /api/reservas/{id}/cancelar` | Dueño o admin | `{motivo}` | 200 `Reserva` · 400 ya empezó o ya está cancelada · 403 no es el dueño |

Respuesta de disponibilidad:

```jsonc
{"fecha": "2026-12-02", "apertura": "09:00", "cierre": "18:00",
 "tramos": ["09:00", "09:30", "...", "17:30"],
 "salas": [
   {"id": 3, "nombre": "301 Marcelo Foulon", "capacidad": 12, "ubicacion": "3.er piso",
    "equipamiento": "...",
    "reservas": [{"id": 10, "hora_inicio": "09:00", "hora_fin": "10:30",
                  "titulo": "Reunión de equipo", "responsable": "Ana Gómez",
                  "area": "Comunicación", "propia": true}]}
 ]}
```

Solo incluye salas activas y reservas confirmadas.
