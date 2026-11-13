# Plataforma de Trazabilidad de Unidades Demo — Prototipo

TFG: *Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias*
(Licenciatura en Informática, Universidad Siglo 21). Todos los datos son ficticios (Ley 25.326).

**Para evaluar el prototipo:** `INSTRUCTIVO_DemoTrak.pdf` explica cómo descargarlo y ponerlo en marcha, qué hace
cada pantalla y cómo probarla, e incluye como anexo el guion de la demo y la navegación por pantallas.

## Puesta en marcha en 3 pasos

Requisitos en Linux: **Docker Engine 24+ y Docker Compose v2**, `make` y `bash`. Nada más.

```bash
cp .env.example .env   # opcional: make demo lo crea si no existe; editá las contraseñas
make demo              # levanta todo, migra, siembra y genera actas de prueba
```

Requisito en Windows: **Docker Desktop** en ejecución. No hacen falta `make` ni `bash`. En PowerShell,
desde la carpeta del proyecto:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1
```

La primera vez tarda varios minutos. Usa los puertos 80 y 443: si otra copia de la demo está corriendo,
hay que detenerla antes. Todas las copias comparten el nombre de proyecto de `.env`
(`COMPOSE_PROJECT_NAME`) y, con él, la base de datos: para probar una copia aparte, cambiarlo en su `.env`.

| URL | Qué es |
| --- | --- |
| `https://localhost` | Aplicación web (Streamlit detrás de Nginx, certificado autofirmado: aceptar la advertencia una vez) |
| `https://localhost/api/v1/docs` | Documentación interactiva de la API |
| `https://localhost/api/v1/salud` | Healthcheck público |
| `http://localhost:5678` | n8n (flujo de lectura de actas) |
| `http://localhost:8082` | Traccar (posiciones GPS simuladas) |

Otros objetivos del Makefile: `up`, `down`, `reset` (borra volúmenes), `seed`, `actas`, `gps`,
`correo`, `test`, `capturas`, `instructivo`, `paquete`, `respaldo`, `logs`.

## Usuarios de prueba (solo para la demo)

**No deben usarse en una instalación real.** Existen solo con `ENTORNO=demo`: en producción
(`ENTORNO=produccion`) la semilla no corre y estas cuentas no pueden ingresar. Las claves se configuran con
`DEMO_CLAVE_*`. Ninguna exige cambiar la contraseña al primer ingreso (ver `docs/decisiones.md`).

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
| Usuario técnico n8n | tecnico-n8n@demo.local | (API key por cabecera, no ingresa por pantalla) |

El DMS simulado da de alta además un empleado dado de baja (`baja@demo.local`) para probar HU-15.2 y HU-01.4.

Cada usuario puede elegir la apariencia con **Modo oscuro**, en el ingreso o en el menú lateral: se entra con el modo que
muestra la pantalla, y ese navegador lo recuerda.

## Capturas

`make capturas` guarda P1 a P10 y P12 en `docs/capturas/claro/`; con `CAPTURAS_TEMA=oscuro make capturas`, en
`docs/capturas/oscuro/`. Sin `make`:

```bash
docker compose --profile capturas run --rm capturas
```

## Arquitectura

Monolito modular FastAPI + PostgreSQL 16 + Streamlit + Nginx HTTPS, con servicios de apoyo:
DMS simulado, n8n, GreenMail (correo de prueba), Traccar (GPS) y el contenedor `respaldo`. Ver `docs/especificacion.md`.

**Respaldo:** todos los días a las 23:30 el contenedor `respaldo` copia la base (`pg_dump`) y los PDF nuevos de las
actas en un `.tar.gz`, conserva siete copias y avisa el resultado por correo a `sistemas@demo.local`. `make respaldo`
(o `docker compose exec -T respaldo python3 /srv/respaldo.py --ahora`) hace una copia en el momento. El administrador
las ve en **Administración** → **Respaldos**.

**Historial inmutable de doble capa:** un trigger `BEFORE UPDATE OR DELETE` rechaza toda modificación
de `evento_unidad`, y la API se conecta con un rol de base (`demo_app`) que solo tiene `SELECT, INSERT`
sobre esa tabla; el rol dueño (`demo_migraciones`) ejecuta las migraciones.

## Estado del proyecto (por etapas)

- **Etapa 0 — andamiaje y contenedores:** ✅ estructura, Compose con healthchecks, Nginx + certificado, Alembic inicial, esqueleto web.
- **Etapa 1 — núcleo de trazabilidad:** ✅ identidad, motor de estados, sincronización DMS, pantallas P1, P2, P3, P4 y P8.
- **Etapa 2 — operación diaria:** ✅ usos comerciales, préstamos por garantía, pantallas P5 y P7.
- **Etapa 3 — circuito de infracciones:** ✅ correo, n8n, lectura de actas, bandeja y pantalla P6.
- **Etapa 4 — ubicación, tablero y alertas:** ✅ Traccar con simulador, pantallas P2, P9 y P10, y mapa en P3.
- **Ajustes al TFG final:** renovación de claves cada 180 días sin repetir las tres anteriores, aviso de bloqueo a
  Sistemas, pantalla P12 del Administrador del sistema, respaldo diario, service solo por Posventa, alertas en P2 y
  diccionario de datos (ver `docs/decisiones.md`).
- **Etapa 5 — empaquetado y documentación:** guion (`docs/guion_demo.md`), pantallas (`docs/navegacion.md`, `docs/capturas/`), resultado de las pruebas (`tests/resultado_pruebas.txt`) y paquete (`make paquete`).

## Desarrollo

Sin `make` (por ejemplo, en Windows), con recarga automática y sin certificado:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d db api web dms
```

Web en `http://localhost:8501` y API en `http://localhost:8000/api/v1/docs`. La primera vez,
cargar los datos con `docker compose exec api python /srv/scripts/seed.py` (en Git Bash,
anteponer `MSYS_NO_PATHCONV=1`).

## Posiciones GPS de prueba

`make gps` da de alta los dispositivos en Traccar y envía los recorridos. Sin `make`:

```bash
docker compose exec -T api python /srv/scripts/simular_gps.py
```

## Actas de prueba

Con todos los servicios levantados (`make up` o `docker compose up -d`), `make actas` genera 8 PDF
y los envía por correo. Sin `make`:

```bash
docker compose exec -T api python /srv/scripts/generar_actas.py
docker compose exec -T api python /srv/scripts/enviar_actas.py
```

n8n las lee en unos minutos y quedan en **Infracciones** (usuario de Administración). Las escaneadas son las
últimas: con poca CPU o memoria asignada a Docker, o si se reenvían enseguida, pueden demorar bastante más. Un acta
repite su número y no se duplica; otra es ilegible y queda para carga manual.

## Correo de la demo

Los enlaces de recuperación, las claves temporales y los avisos a Sistemas (bloqueos y respaldos) llegan a GreenMail,
nunca a una casilla real.
`make correo PARA=mkt@demo.local` los muestra. Sin `make`:

```bash
docker compose exec -T api python /srv/scripts/ver_correo.py mkt@demo.local
```

## Reiniciar desde cero

**Borra todos los datos de la demo.** Con `make`, `make reset` y luego `make demo`. Sin `make`:

```bash
docker compose down -v
```

Y volver a ejecutar `scripts\demo.ps1`.

## Problemas frecuentes

| Qué pasa | Qué hacer |
| --- | --- |
| `failed to connect to the docker API` | Docker Desktop no está en ejecución: abrirlo y esperar a que termine de iniciar. |
| El navegador advierte que el sitio no es seguro | Es esperable: el certificado es autofirmado. Aceptar la advertencia para `https://localhost`. |
| `port is already allocated` | Otro programa o copia de la demo usa el puerto 80 o 443: detenerlo con `docker compose stop`. |
| PowerShell no permite ejecutar el script | Usar el comando exacto de esta guía, con `-ExecutionPolicy Bypass`. |
| En Git Bash falla `/srv/scripts/...` con una ruta `C:/Program Files/Git` | Anteponer `MSYS_NO_PATHCONV=1` o usar PowerShell. |
| Las actas no aparecen en **Infracciones** | n8n tarda unos minutos, más con las escaneadas o con poca CPU para Docker. Esperar y recargar. |
| Una ficha no muestra el mapa | El fondo se descarga de internet; sin conexión, la localidad y las coordenadas siguen en texto. |
| Traccar se detiene al iniciar (`Database is in a locked state` en su registro) | Docker se cerró de golpe. `docker compose stop traccar`, luego `docker compose run --rm --no-deps -v ./scripts:/srv/scripts:ro --entrypoint sh traccar /srv/scripts/desbloquear_traccar.sh` y `docker compose up -d traccar`. |
| Aparecen datos de una copia anterior | Las copias con el mismo `COMPOSE_PROJECT_NAME` comparten la base: ver la puesta en marcha. |

## Pruebas

El resultado de la última corrida y la cobertura están en `tests/resultado_pruebas.txt`.

`make test` (o `scripts/test.ps1` en Windows) corre la suite **dentro de Docker** (servicio `test`
del perfil `test`): unitarias, de integración y de aceptación por HU contra una base PostgreSQL
efímera (`demo_unidades_test`) creada y migrada en el servicio `db` al iniciar, y eliminada al
terminar. Requiere `.env` presente (nunca se modifica ni se versiona). Exigencia de cobertura
≥ 80 % en `core/` y servicios de dominio.

Fuera de alcance (ver `docs/decisiones.md`): conexión real con DMS/Strix/FordPass, llaveros BLE/ESP32,
app móvil, correo real a usuarios y publicación en internet.
