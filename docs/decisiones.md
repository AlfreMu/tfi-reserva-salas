# Decisiones de diseño y reglas de negocio

Surgen de la devolución de la segunda entrega (30/11/2026). Este archivo es la
referencia para programar: si una regla no está acá ni en `db/schema.sql`, no
se implementa sin consultarlo.

Leyenda: **[BD]** la garantiza la base de datos · **[APP]** la valida la
aplicación (con test) · **[DOC]** decisión documentada.

## Configuración (`.env`)

| Variable | Ejemplo | Uso |
|---|---|---|
| `DATABASE_URL` | `postgresql://reservas:reservas@db:5432/reservas` | Conexión |
| `SECRET_KEY` | cadena larga aleatoria | Firma de la cookie de sesión |
| `ALLOWED_EMAIL_DOMAIN` | `crea.org.ar` | Dominio permitido para registrarse |
| `TZ_NEGOCIO` | `America/Argentina/Buenos_Aires` | Zona horaria del horario de uso y la grilla |
| `HORA_APERTURA` / `HORA_CIERRE` | `09:00` / `18:00` | Horario de uso |
| `ANTICIPACION_MAX_DIAS` | `60` | Hasta cuántos días adelante se puede reservar |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | — | Admin inicial (no se suben al repositorio) |

## Cuentas y sesión

1. **[APP]** El registro exige email del dominio permitido, guardado en minúsculas.
   Las cuentas que ya existen no se tocan si el dominio cambia.
2. **[BD][APP]** Una cuenta nueva nace **inactiva** (`activo = false`). El admin la
   activa después de verificar que pertenece a esa persona. Así se evita que
   alguien se registre con el email de un compañero.
3. **[APP]** La cookie de sesión (firmada, `HttpOnly`, `Secure` en producción,
   `SameSite=Lax`) guarda solo `usuario_id` y `sesion_version`. En **cada pedido**
   se lee el usuario de la base: si está inactivo o la versión no coincide, la
   sesión se cierra. El rol se lee de la base, nunca de la cookie.
4. **[BD][APP]** `sesion_version` sube al desactivar, cambiar el rol o cambiar o
   restablecer la contraseña.
5. **[BD][APP]** Restablecer contraseña: el sistema genera una contraseña temporal,
   la muestra una vez al admin y marca `debe_cambiar_password = true`. Mientras
   esté marcada, el usuario solo puede cambiar la contraseña.
6. **[APP]** Admin inicial: la aplicación lo crea al arrancar si no existe ningún
   admin, con `ADMIN_EMAIL`/`ADMIN_PASSWORD`, activo y con
   `debe_cambiar_password = true`.
7. **[APP]** Inicio de sesión: máximo 5 intentos fallidos por email cada 15 minutos.
8. **[DOC]** La API solo acepta JSON: junto con `SameSite=Lax`, eso impide que otro
   sitio arme pedidos con la sesión del usuario.

## Reservas

9. **[BD]** Sin superposición en la misma sala (`ex_reserva_sin_superposicion`).
10. **[BD]** Inicio y fin en tramos de 30 minutos (`ck_reserva_tramos`).
11. **[APP]** Dentro del horario de uso (09:00 a 18:00, hora de Argentina): esto
    también obliga a que empiece y termine el mismo día.
12. **[APP]** No en el pasado y como máximo `ANTICIPACION_MAX_DIAS` días adelante.
13. **[APP]** Participantes ≤ capacidad de la sala; la sala debe estar activa.
14. **[APP]** `reserva.area_id` se copia del área del usuario al crear la reserva.
15. **[BD][APP]** Solo se cancela **antes del inicio** (`ck_reserva_cancelacion_previa`),
    con motivo obligatorio. El dueño cancela las propias; el admin, cualquiera.
16. **[APP]** Al convertir horarios se usa siempre `TZ_NEGOCIO`; la base guarda
    `TIMESTAMPTZ`. Hay un test que verifica que 09:00 de Argentina no se corre.

## Cambios que afectan reservas futuras

17. **[APP]** No se puede bajar la capacidad de una sala por debajo de los
    participantes de alguna reserva futura confirmada: se rechaza el cambio.
18. **[APP]** Desactivar una sala cancela, en la misma transacción, sus reservas
    futuras confirmadas (motivo "Sala dada de baja", `cancelada_por` = admin).
19. **[APP]** Desactivar un usuario cancela igual sus reservas futuras confirmadas
    (motivo "Usuario dado de baja").
20. **[APP]** El admin puede cambiar el área de un usuario; las reservas
    anteriores conservan el área con que se hicieron (regla 14).

## Otras decisiones

21. **[DOC]** Las salas son compartidas: cualquier área reserva cualquier sala.
    El problema del acta ("un equipo ocupa una sala prevista para otra área") se
    resuelve con trazabilidad por persona y con la regla de no superposición. Las
    prioridades están excluidas en el acta.
22. **[BD]** Nombres de áreas y salas únicos sin distinguir mayúsculas.
23. **[BD][APP]** Las acciones del admin (activar o desactivar, cambiar rol o área,
    restablecer contraseña, cambios en salas y áreas) se registran en `auditoria`.

## Casos de prueba obligatorios de reservas (M6)

- Reserva válida; superpuesta (rechazada); contigua (aceptada).
- **Dos reservas simultáneas del mismo horario: exactamente una queda confirmada.**
- Fuera de horario, en el pasado, más allá de la anticipación, tramo inválido.
- Participantes sobre la capacidad; sala inactiva.
- Cancelar propia futura; cancelar ajena (rechazado salvo admin); cancelar
  pasada o en curso (rechazado).
- Bajar capacidad con reservas futuras mayores (rechazado); desactivar sala y
  usuario (sus reservas futuras quedan canceladas).
- Zona horaria: una reserva de 09:00 hora de Argentina se guarda como 12:00 UTC.
