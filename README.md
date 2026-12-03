# Reserva de Salas

Sistema web de reserva de salas de reunión para Movimiento CREA.
Trabajo Final Integrador — Tecnicatura Universitaria en Programación (UTN).

Autor: Gonzalo Alfredo Muñiz.

**En línea:** https://proyectosalas.redcrea.org.ar ·
**Documentación de la API (Swagger):** https://proyectosalas.redcrea.org.ar/docs

## Qué hace

Cada persona se registra con su correo `@crea.org.ar`, su propia contraseña y su
área. Un administrador activa la cuenta. Después puede ver la grilla diaria de
disponibilidad de las salas y reservar desde la computadora o el celular. El
sistema garantiza que no haya dos reservas superpuestas en la misma sala, que la
reserva esté dentro del horario de uso (09:00 a 18:00), que no sea en el pasado y
que los participantes no superen la capacidad de la sala. Las cancelaciones
guardan quién, cuándo y por qué.

El administrador gestiona salas, áreas y usuarios (activar, rol, área y
restablecer contraseña), ve todas las reservas, puede cancelar cualquiera y
consulta la auditoría de las acciones administrativas.

## Tecnologías

Python 3.12 + FastAPI · PostgreSQL 16 · psycopg 3 (SQL parametrizado, sin ORM) ·
bcrypt · HTML, CSS y JavaScript sin framework · pytest · Docker Compose ·
GitHub Actions · Caddy (HTTPS) · AWS EC2.

## Estructura

| Carpeta o archivo | Contenido |
|---|---|
| `app/main.py` | Arma la aplicación: rutas, sesión y archivos estáticos |
| `app/rutas/` | API REST: un archivo por módulo (reciben el pedido y validan el formato) |
| `app/servicios/` | Reglas de negocio de cada módulo |
| `app/datos/db.py` | Conexión a la base |
| `app/dependencias.py` | Quién hace el pedido y qué permisos tiene |
| `app/static/` | Frontend: páginas HTML, estilos y JavaScript |
| `db/schema.sql` | Esquema de la base (única fuente) |
| `db/seed.sql` | Carga inicial: áreas y salas |
| `tests/` | Tests automatizados (pytest) |
| `docs/diseno/` | DER, diccionario de datos, módulos y arquitectura (versión final) |
| `docs/decisiones.md` | Reglas de negocio y decisiones de diseño |
| `docs/api.md` | Contrato de la API |
| `docs/manual/` | Manual de usuario con capturas |
| `docs/entrega2/`, `docs/acta/` | Segunda entrega y acta de constitución |
| `docker-compose.yml` | Entorno de desarrollo (aplicación + base) |
| `docker-compose.prod.yml`, `Caddyfile` | Producción (aplicación + base + Caddy) |
| `.github/workflows/ci.yml` | Integración continua |

## Correrlo en una computadora

Requisitos: Docker Desktop y git.

```bash
git clone https://github.com/AlfreMu/tfi-reserva-salas.git
cd tfi-reserva-salas
cp .env.example .env      # completar ADMIN_EMAIL y ADMIN_PASSWORD
docker compose up -d --build
```

Abrir http://localhost:8000. Al arrancar, la aplicación crea el administrador con
`ADMIN_EMAIL` y `ADMIN_PASSWORD` (el email tiene que ser del dominio permitido);
en el primer ingreso pide cambiar la contraseña.

La base se crea con `db/schema.sql` y `db/seed.sql` la primera vez. Para empezar
de cero (borra todos los datos locales):

```bash
docker compose down -v
docker compose up -d --build
```

## Tests

Corren contra un PostgreSQL real (la regla de no superposición vive en la base).
La base de tests `reservas_test` se crea sola.

```bash
docker compose exec app pytest --cov=app --cov-report=term-missing
```

El CI de GitHub Actions corre lo mismo en cada push y falla si la cobertura baja
del 80 %.

## Configuración (`.env`)

| Variable | Uso |
|---|---|
| `SECRET_KEY` | Firma de la cookie de sesión (cadena larga y aleatoria) |
| `COOKIE_SEGURA` | `true` en producción: la cookie solo viaja por HTTPS |
| `ALLOWED_EMAIL_DOMAIN` | Dominio permitido para registrarse (`crea.org.ar`) |
| `TZ_NEGOCIO` | Zona horaria del negocio (`America/Argentina/Buenos_Aires`) |
| `HORA_APERTURA`, `HORA_CIERRE` | Horario de uso (`09:00`, `18:00`) |
| `ANTICIPACION_MAX_DIAS` | Hasta cuántos días adelante se puede reservar (`60`) |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Administrador inicial |
| `POSTGRES_PASSWORD`, `DOMINIO` | Solo producción: contraseña de la base y dominio para el certificado |

El archivo `.env` no se sube al repositorio.

## Despliegue (producción)

El servidor es una instancia de AWS EC2 con Ubuntu 24.04, Docker y una IP fija.
El firewall solo permite HTTP y HTTPS desde internet, y SSH únicamente desde la
IP del administrador. El dominio apunta a esa IP; Caddy obtiene y renueva solo
el certificado HTTPS.

Primera instalación, en el servidor:

```bash
git clone <repositorio> tfi-reserva-salas
cd tfi-reserva-salas
cp .env.example .env      # completar con valores de producción
chmod 600 .env
docker compose -f docker-compose.prod.yml up -d --build
```

Para actualizar, una vez que el CI pasa en verde:

```bash
cd tfi-reserva-salas
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

Prender y apagar el servidor desde la computadora (AWS CLI). Al prender, los
contenedores arrancan solos.

```bash
aws ec2 start-instances --region sa-east-1 --instance-ids i-0572068cdbbe13a96
aws ec2 stop-instances  --region sa-east-1 --instance-ids i-0572068cdbbe13a96
aws ec2 describe-instances --region sa-east-1 --instance-ids i-0572068cdbbe13a96 \
    --query "Reservations[0].Instances[0].State.Name"
```

## Documentación

- [Manual de usuario](docs/manual/manual-de-usuario.md)
- [Diccionario de datos y DER](docs/diseno/diccionario.md)
- [Módulos](docs/diseno/modulos.md)
- [Arquitectura](docs/diseno/arquitectura.md)
- [Reglas de negocio y decisiones](docs/decisiones.md)
- [Contrato de la API](docs/api.md)
