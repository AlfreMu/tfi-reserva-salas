# Arquitectura

Versión final, tal como está construido y desplegado el sistema.

## Monolito en capas

El sistema es **una sola aplicación** que sirve el frontend y la API REST, más una
base de datos PostgreSQL. Dentro de la aplicación, el código se organiza en capas:
cada capa solo habla con la de abajo. En el servidor, delante de la aplicación hay
un proxy (Caddy) que agrega HTTPS.

![Arquitectura: monolito en capas](arquitectura.png)

| Capa | Responsabilidad | Ejemplo | Dónde está |
|---|---|---|---|
| Frontend | Pantallas que usa la persona | La grilla diaria | `app/static/` |
| Rutas (API) | Recibir el pedido, validar el formato y devolver JSON | `POST /api/reservas` | `app/rutas/` |
| Servicios | Reglas de negocio que no puede resolver la base sola | Participantes ≤ capacidad | `app/servicios/` |
| Acceso a datos | Conexión a la base; consultas SQL parametrizadas | Insertar la reserva | `app/datos/db.py` y las consultas de cada servicio |
| Base de datos | Guardar los datos y garantizar su integridad | Rechazar dos reservas superpuestas | `db/schema.sql` |

Además: `app/main.py` arma la aplicación (rutas, sesión y archivos estáticos),
`app/dependencias.py` resuelve quién hace el pedido y qué permisos tiene, y
`app/config.py` lee la configuración del archivo `.env`.

## Recorrido de un pedido: crear una reserva

1. El navegador envía `POST /api/reservas` con JSON por HTTPS. Caddy lo recibe y
   se lo pasa a la aplicación.
2. `dependencias.py` lee la cookie firmada, busca al usuario en la base y verifica
   que esté activo y que la sesión siga vigente.
3. La ruta valida el formato con un modelo de Pydantic (fecha, horas, título,
   participantes > 0). Si algo no cumple, responde 422.
4. El servicio valida las reglas de negocio: sala activa, horario de uso, tramos de
   30 minutos, no en el pasado, anticipación máxima y capacidad. Si algo no cumple,
   responde 400 con un mensaje claro.
5. Se inserta la reserva. Si se superpone con otra, la base la rechaza (restricción
   `EXCLUDE`) y la aplicación responde 409 "La sala ya está reservada en ese
   horario".
6. Si todo salió bien, la transacción se confirma y se devuelve la reserva creada.

## Por qué monolito y no microservicios

- Es una sola aplicación con 6 módulos chicos, que desarrolla y mantiene una sola persona.
- Tiene un solo despliegue y una sola base de datos.
- Los microservicios suman comunicación por red, varias bases de datos y varios
  despliegues, sin ningún beneficio a esta escala.
- Los módulos quedan separados dentro del código (una ruta y un servicio por
  módulo). Si algún día hiciera falta, se podrían separar.

## Dónde vive cada regla

La regla más crítica, **que no haya dos reservas superpuestas en la misma sala**,
la garantiza la base de datos con una restricción de exclusión. Así se cumple aun
si dos personas reservan en el mismo instante: si la controlara solo la
aplicación ("¿está libre? entonces inserto"), dos pedidos simultáneos podrían ver
la sala libre a la vez. Hay un test que lo prueba con dos pedidos en paralelo.

También viven en la base: tramos de 30 minutos, coherencia de la cancelación,
cancelar solo antes del inicio, emails en minúsculas y nombres únicos. Las reglas
que dependen de la configuración, de otras tablas o de quién hace el pedido
(dominio, horario de uso, capacidad, permisos) las valida la capa de servicios.

## Seguridad

| Riesgo | Cómo se resuelve |
|---|---|
| Contraseñas filtradas | Se guardan como hash bcrypt, nunca en texto plano |
| Inyección SQL | Todas las consultas son parametrizadas |
| Robo o falsificación de la sesión | Cookie firmada, `HttpOnly` (JavaScript no la lee), `Secure` (solo por HTTPS) y `SameSite=Lax` |
| Sesión que sigue viva después de una baja o un cambio de rol | En cada pedido se lee el usuario de la base y se compara `sesion_version` |
| Pedidos armados desde otro sitio | La API solo acepta JSON y la cookie es `SameSite=Lax` |
| Fuerza bruta sobre el login | 5 intentos fallidos por email cada 15 minutos |
| Registro con el email de otra persona | La cuenta nace inactiva hasta que el admin la activa |
| Acceso directo a la base | En producción el puerto de PostgreSQL no se expone; solo lo ve la aplicación |
| Secretos en el repositorio | Claves y contraseñas solo en `.env`, que no se sube |

## Despliegue

| Pieza | Desarrollo (`docker-compose.yml`) | Producción (`docker-compose.prod.yml`) |
|---|---|---|
| Base de datos | PostgreSQL 16, puerto abierto para los tests | PostgreSQL 16, sin puertos expuestos |
| Aplicación | Código montado y recarga automática | Código dentro de la imagen, sin recarga |
| HTTPS | — | Caddy, con certificado automático de Let's Encrypt |
| Reinicio | Manual | Automático (`restart: unless-stopped`) |

Producción corre en un servidor de AWS EC2 (Ubuntu 24.04), con dirección IP fija y
el dominio `proyectosalas.redcrea.org.ar`. El firewall solo deja entrar HTTP y
HTTPS; SSH, únicamente desde la IP del administrador del servidor. Para actualizar,
una vez que el CI pasa, se ejecuta en el servidor `git pull` y
`docker compose -f docker-compose.prod.yml up -d --build`.

## Tecnologías

| Pieza | Tecnología | Motivo |
|---|---|---|
| Backend y API | Python 3.12 + FastAPI | Código simple de leer; valida los datos de entrada y genera la documentación OpenAPI (Swagger) en `/docs` |
| Acceso a datos | psycopg 3 con consultas parametrizadas, sin ORM | Las consultas SQL quedan a la vista y se pueden explicar línea por línea |
| Sesión | Cookie firmada (SessionMiddleware de Starlette) | El frontend se sirve desde la misma aplicación: no hacen falta tokens ni CORS |
| Contraseñas | bcrypt | Estándar para guardar contraseñas como hash |
| Frontend | HTML, CSS y JavaScript sin framework | Pocas pantallas; adaptado a celular; sin paso de compilación |
| Base de datos | PostgreSQL 16 | Restricción de exclusión para la no superposición |
| Tests | pytest + pytest-cov contra una base PostgreSQL real | La regla crítica vive en la base y se prueba contra ella |
| CI | GitHub Actions | Corre los tests en cada cambio; falla si la cobertura baja del 80 % |
| Proxy y HTTPS | Caddy 2 | HTTPS automático con una configuración de tres líneas |
| Nube | AWS EC2 | Servidor chico con Docker, el mismo esquema que en local |
