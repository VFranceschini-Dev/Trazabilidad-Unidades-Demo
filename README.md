# Demo Trak — Trazabilidad de Unidades Demo

Plataforma web para la gestión y trazabilidad de unidades demo en concesionarias (prototipo).

**Autoría:** [Veronica Luciana Franceschini] ([@VFranceschini-Dev](https://github.com/VFranceschini-Dev))

> Trabajo Final de Graduación: *Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias*.
> Licenciatura en Informática, Universidad Siglo 21. Desarrollo propio.
> Todos los datos son ficticios (Ley 25.326).

**Stack:** FastAPI · PostgreSQL 16 · Streamlit · Nginx · Docker Compose · n8n · Traccar

## Funcionalidades

- Identidad de usuarios y roles, motor de estados y sincronización con un DMS simulado.
- Gestión de usos comerciales y préstamos por garantía.
- Circuito de infracciones: recepción por correo, lectura de actas con n8n y bandeja de seguimiento.
- Ubicación GPS simulada, tablero y alertas.
- Historial inmutable, respaldo diario y renovación periódica de claves.

## Arquitectura

Monolito modular (FastAPI + PostgreSQL 16 + Streamlit) detrás de Nginx con HTTPS, con servicios de apoyo:
DMS simulado, n8n, GreenMail (correo de prueba), Traccar (GPS) y un contenedor de respaldo.
Detalle en [`docs/especificacion.md`](docs/especificacion.md).

**Historial inmutable de doble capa:** un trigger `BEFORE UPDATE OR DELETE` rechaza toda modificación de
`evento_unidad`, y la API se conecta con un rol de base (`demo_app`) que solo tiene `SELECT, INSERT` sobre
esa tabla. Las migraciones las ejecuta el rol dueño (`demo_migraciones`).

**Respaldo:** todos los días a las 23:30 se copian la base (`pg_dump`) y los PDF nuevos de las actas en un
`.tar.gz`. Se conservan siete copias y el resultado se avisa por correo a `sistemas@demo.local`. El
administrador las consulta en **Administración → Respaldos**. Para una copia inmediata: `make respaldo` o
`docker compose exec -T respaldo python3 /srv/respaldo.py --ahora`.

## Puesta en marcha

### Linux

Requisitos: Docker Engine 24+, Docker Compose v2, `make` y `bash`.

```bash
cp .env.example .env   # opcional: make demo lo crea si no existe; editá las contraseñas
make demo              # levanta todo, migra, siembra y genera actas de prueba
```

### Windows

Requisito: Docker Desktop en ejecución. En PowerShell, desde la carpeta del proyecto:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1
```

> La primera ejecución tarda varios minutos. Se usan los puertos 80 y 443, así que hay que detener cualquier
> otra copia de la demo. Las copias comparten `COMPOSE_PROJECT_NAME` (en `.env`) y, con él, la base de datos:
> para probar una copia aparte, cambiá ese valor.

### Servicios disponibles

| URL | Descripción |
| --- | --- |
| `https://localhost` | Aplicación web (certificado autofirmado: aceptar la advertencia una vez) |
| `https://localhost/api/v1/docs` | Documentación interactiva de la API |
| `https://localhost/api/v1/salud` | Healthcheck público |
| `http://localhost:5678` | n8n (flujo de lectura de actas) |
| `http://localhost:8082` | Traccar (posiciones GPS simuladas) |

Otros objetivos del Makefile: `up`, `down`, `reset` (borra volúmenes), `seed`, `actas`, `gps`, `correo`,
`test`, `capturas`, `instructivo`, `paquete`, `respaldo`, `logs`.

## Usuarios de prueba

> **Solo para la demo.** Existen únicamente con `ENTORNO=demo`; con `ENTORNO=produccion` la semilla no corre y
> estas cuentas no pueden ingresar. Las claves se configuran con `DEMO_CLAVE_*`. Ninguna exige cambio de
> contraseña al primer ingreso (ver [`docs/decisiones.md`](docs/decisiones.md)).

<details>
<summary>Ver credenciales de prueba</summary>

| Rol | Correo | Contraseña |
| --- | --- | --- |
| Administrador del sistema | admin@demo.local | `DemoAdmin2026!` |
| Responsable de Marketing y Ventas | mkt@demo.local | `DemoMkt2026!` |
| Asesor comercial (Formosa) | asesor@demo.local | `DemoAsesor2026!` |
| Asesor comercial (Casa Central) | asesor.central@demo.local | `DemoCentral2026!` |
| Asesor comercial (Sáenz Peña) | asesor.saenz@demo.local | `DemoSaenz2026!` |
| Responsable de Posventa | posventa@demo.local | `DemoPosventa2026!` |
| Administración | administracion.usuario@demo.local | `DemoAdministracion2026!` |
| Gerencia | gerencia@demo.local | `DemoGerencia2026!` |
| Usuario técnico n8n | tecnico-n8n@demo.local | API key por cabecera (no ingresa por pantalla) |

El DMS simulado incluye además un empleado dado de baja (`baja@demo.local`) para probar HU-15.2 y HU-01.4.

</details>

## Interfaz y capturas

Cada usuario puede activar el **Modo oscuro** desde el ingreso o el menú lateral; el navegador recuerda la elección.

`make capturas` guarda las pantallas P1 a P10 y P12 en `docs/capturas/claro/`. Con
`CAPTURAS_TEMA=oscuro make capturas` se guardan en `docs/capturas/oscuro/`. Sin `make`:

```bash
docker compose --profile capturas run --rm capturas
```

## Documentación

- `INSTRUCTIVO_DemoTrak.pdf`: descarga, puesta en marcha y prueba de cada pantalla, con guion y navegación como anexo.
- [`docs/especificacion.md`](docs/especificacion.md): especificación y arquitectura.
- [`docs/decisiones.md`](docs/decisiones.md): decisiones de diseño.
- [`docs/guion_demo.md`](docs/guion_demo.md): guion de la demo.
- [`docs/navegacion.md`](docs/navegacion.md): navegación por pantallas.
