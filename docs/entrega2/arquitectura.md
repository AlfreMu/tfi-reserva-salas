# Arquitectura

## Monolito en capas

El sistema es **una sola aplicación** que sirve el frontend y la API REST, más una
base de datos PostgreSQL. Dentro de la aplicación, el código se organiza en capas:
cada capa solo habla con la de abajo.

![Arquitectura: monolito en capas](arquitectura.png)

| Capa | Responsabilidad | Ejemplo |
|---|---|---|
| Frontend | Pantallas que usa la persona: login, grilla, reservar, mis reservas, administración | La grilla diaria de una sala |
| Rutas (API) | Recibir el pedido, validar el formato y devolver la respuesta en JSON | `POST` de una reserva nueva |
| Servicios | Reglas de negocio que no puede resolver la base sola | Que los participantes no superen la capacidad de la sala |
| Acceso a datos | Leer y escribir en la base con consultas parametrizadas | Insertar la reserva |
| Base de datos | Guardar los datos y garantizar su integridad | Rechazar dos reservas superpuestas en la misma sala |

## Por qué monolito y no microservicios

- Es una sola aplicación con 6 módulos chicos, que desarrolla y mantiene una sola persona.
- Tiene un solo despliegue y una sola base de datos.
- Los microservicios suman comunicación por red, varias bases de datos y varios
  despliegues, sin ningún beneficio a esta escala.
- Los módulos quedan separados dentro del código (rutas, servicios y acceso a datos
  por módulo). Si algún día hiciera falta, se podrían separar.

## Dónde vive cada regla

La regla más crítica, **que no haya dos reservas superpuestas en la misma sala**,
la garantiza la base de datos con una restricción de exclusión. Así se cumple aun
si dos personas reservan en el mismo instante. Las reglas que necesitan datos de
otras tablas o del contexto (horario de uso, capacidad, permisos) las valida la
capa de servicios. El detalle está en el diccionario de datos.

## Tecnologías previstas

| Pieza | Tecnología | Motivo |
|---|---|---|
| Backend y API | Python 3.12 + FastAPI | Código simple de leer; valida los datos de entrada y genera la documentación OpenAPI (Swagger) |
| Acceso a datos | psycopg 3 con consultas parametrizadas | Consultas SQL visibles; los parámetros evitan la inyección SQL |
| Sesión | Cookie de sesión firmada, httpOnly | El frontend se sirve desde la misma aplicación: no hacen falta tokens ni CORS |
| Contraseñas | bcrypt | Estándar para guardar contraseñas como hash |
| Frontend | HTML, CSS y JavaScript sin framework | Pocas pantallas; adaptado a celular |
| Base de datos | PostgreSQL 16 | Restricción de exclusión para la no superposición |
| Tests | pytest contra una base PostgreSQL real | La regla crítica vive en la base y se prueba contra ella |
| Ejecución y despliegue | Docker Compose (aplicación + base), CI en GitHub Actions y despliegue en la nube con HTTPS | El mismo esquema en local y en la nube |
