# Demo — Plataforma de Trazabilidad de Unidades Demo
# Prompt 1 de 6 · Etapa 0: andamiaje y contenedores

## Rol y objetivo general

Actuá como **ingeniero de software senior en Python** con experiencia en FastAPI, PostgreSQL, Docker y automatización con n8n. Vas a construir la **demo funcional** del prototipo del Trabajo Final de Graduación *"Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias"* (Licenciatura en Informática, Universidad Siglo 21).

La demo responde a la consigna de la cuarta entrega: codificar los procesos de negocio que forman el núcleo del sistema (no los ABM de tablas generales) y entregar un paquete con el prototipo ejecutable, el código fuente y un instructivo de puesta en marcha, para publicarlo en Google Drive.

**Criterio de éxito.** En una máquina limpia con Docker, alguien que no conoce el proyecto ejecuta `make demo`, abre el navegador y recorre en unos 10 minutos el ciclo completo: un test drive, la llegada de una multa por correo, su lectura automática, la validación, la imputación al responsable confirmada con GPS, un préstamo de Posventa con devolución con daños y el bloqueo de un pase a venta por actas pendientes.

Leé completos los documentos de `docs_referencia/` antes de escribir código: la tercera entrega del TFG (`*3ra_Entrega.docx`), el plan de desarrollo por etapas y las imágenes de `referencia_pantallas/`. Si algo de este prompt contradice al TFG, gana el TFG y la diferencia se anota en `docs/decisiones.md`.

## Stack y versiones

| Capa | Tecnología |
| --- | --- |
| Lenguaje | Python 3.12 |
| API | FastAPI, Pydantic v2, Uvicorn |
| Persistencia | PostgreSQL 16, SQLAlchemy 2 (estilo 2.0, tipado), Alembic |
| Interfaz | Streamlit (consume solo la API) |
| Automatización | n8n (imagen oficial, instalación propia) |
| OCR | Tesseract 5 con idioma `spa`, `pytesseract`, `pdf2image`, `pdfplumber` |
| Geolocalización | Traccar (imagen oficial) |
| Correo de prueba | GreenMail (SMTP + IMAP) |
| Proxy | Nginx con HTTPS y certificado autofirmado |
| Tareas programadas | APScheduler dentro del backend |
| Seguridad | `passlib[bcrypt]` costo 12, `python-jose` para JWT |
| Pruebas | pytest, pytest-cov, httpx, Playwright para capturas |
| Calidad | ruff (lint y formato), mypy en `core/` |
| Orquestación | Docker Compose v2, Makefile |

Fijá las versiones en `requirements.txt` y en las etiquetas de imagen. Nada de `latest`.

## Arquitectura y estructura del repositorio

Monolito modular: una sola API dividida en módulos por dominio. Un módulo usa los servicios de otro, nunca sus tablas. Todo cambio de estado pasa por el motor de estados de `core`. Todo lo externo entra por un adaptador.

```
.
├── backend/
│   ├── app/
│   │   ├── main.py                 # crea la app, registra routers, scheduler
│   │   ├── core/                   # config, db, seguridad, auditoría, motor de estados, historial
│   │   ├── identidad/              # HU-01 login, roles, bloqueo, sesiones
│   │   ├── unidades/               # HU-02, HU-03, HU-07, HU-14
│   │   ├── comercial/              # HU-04
│   │   ├── posventa/               # HU-05, HU-06
│   │   ├── infracciones/           # HU-08, HU-09, HU-10
│   │   ├── ubicacion/              # HU-11
│   │   ├── tablero/                # HU-12, HU-13
│   │   ├── sincronizacion/         # HU-15
│   │   └── integraciones/          # base.py + dms_simulado, dms_csv, traccar, ocr_tesseract
│   ├── migraciones/                # Alembic
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── .streamlit/config.toml      # ya existe: respetarlo
│   ├── app.py
│   ├── paginas/                    # una página por pantalla P1 a P10
│   ├── componentes/                # tarjeta, chip de estado, alerta, tabla, menú
│   ├── estilos.css
│   ├── cliente_api.py              # único punto de acceso a la API
│   └── Dockerfile
├── dms_simulado/                   # FastAPI aparte con datos ficticios
├── n8n/flujo_actas.json            # exportado, se importa al iniciar
├── nginx/                          # conf + script de certificado autofirmado
├── scripts/                        # seed, generar_actas, enviar_actas, simular_gps, capturas, empaquetar
├── datos_demo/                     # actas PDF generadas, CSV de respaldo del DMS
├── tests/                          # unitarias, integración, aceptación por HU
├── docs/                           # decisiones, guion, navegación, diseño, texto para el TFG
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

Cada módulo de dominio tiene `router.py`, `service.py`, `models.py` y `schemas.py`. Las rutas no contienen lógica: validan, llaman al servicio y devuelven el esquema.

## Servicios de Docker Compose

![Arquitectura del prototipo](referencia_pantallas/ref_arquitectura.png)

| Servicio | Puerto interno | Expuesto | Depende de | Healthcheck |
| --- | --- | --- | --- | --- |
| `db` (PostgreSQL 16) | 5432 | no | — | `pg_isready` |
| `api` (FastAPI) | 8000 | vía Nginx `/api` | db | `GET /api/v1/salud` |
| `web` (Streamlit) | 8501 | vía Nginx `/` | api | `/_stcore/health` |
| `dms` (DMS simulado) | 8100 | no | — | `GET /salud` |
| `traccar` | 8082 web, 5055 OsmAnd | 8082 y 5055 en localhost | — | `GET /api/server` |
| `n8n` | 5678 | 5678 en localhost | api, mail | `/healthz` |
| `mail` (GreenMail) | 3025 SMTP, 3143 IMAP | 3025 en localhost | — | puerto abierto |
| `nginx` | 443 | 443 | web, api | — |

Volúmenes con nombre para la base, los PDF de actas, n8n y Traccar. Red interna única. Variables en `.env` (copiado de `.env.example` por `make demo` si no existe).

`Makefile` con: `demo` (todo desde cero), `up`, `down`, `reset` (borra volúmenes, pide confirmación), `seed`, `actas` (genera y envía actas de prueba), `gps` (simulador), `test`, `capturas`, `paquete`, `logs`.

## Fuera de alcance

Conexión real con el DMS, Strix Flotas y FordPass Pro; custodia de llaves con llaveros BLE y receptores ESP32; aplicación móvil nativa o PWA; envío real de correos a usuarios; publicación en internet. Mencionalos solo en `docs/decisiones.md`.

## Especificación compartida

Como cada etapa llega en un prompt aparte, creá `docs/especificacion.md` y copiá allí, tal cual, las secciones
"Stack y versiones", "Arquitectura y estructura del repositorio", "Servicios de Docker Compose" y "Fuera de alcance"
de este prompt. Las etapas siguientes la van a ampliar.

En esta etapa la interfaz es solo un esqueleto: `frontend/app.py` con el menú lateral vacío y el estilo base del tema
(fondo blanco, menú `#F0F2F6`, color primario `#1F3864`). Respetá `frontend/.streamlit/config.toml`, que ya existe.
## Objetivo y cierre de esta etapa

**Etapa 0. Andamiaje**
- Estructura del repositorio, `docker-compose.yml` con todos los servicios y sus healthchecks, `.env.example`, `Makefile`, Dockerfiles, Nginx con certificado autofirmado, ruff y pytest configurados.
- Alembic inicial con roles de base, `sucursal`, `parametro` y `auditoria`.
- Cierre: `make up` levanta todo en verde y `https://localhost/api/v1/salud` responde. Commit: `etapa 0: andamiaje y contenedores`.

Al cerrar: corré `make test`, actualizá `docs/decisiones.md`, hacé el commit indicado y detenete. La siguiente etapa llega en otro prompt.

## Estándares de código

- Tipado en todo el backend; Pydantic v2 para entrada y salida; nada de diccionarios sueltos entre capas.
- Sesiones de base por request con dependencia de FastAPI; transacciones explícitas en los servicios que cambian estado.
- Fechas siempre con zona horaria (`America/Argentina/Buenos_Aires` para mostrar, UTC para guardar).
- Montos con `Decimal`, nunca `float`.
- Logs estructurados sin datos personales.
- Nombres de tablas y campos como en el diccionario de datos; código, comentarios y documentación en español.
- Cobertura mínima de 80 % en `core/` y en los servicios de dominio.
- Nada de secretos en el repositorio: todo en `.env`.

## Forma de trabajo

- Antes de empezar, mostrame un plan breve de esta etapa y las dudas que no puedas resolver con los documentos. Después avanzá sin pedir confirmación en cada paso.
- Si algo es ambiguo, elegí la opción más simple que cumpla los criterios de aceptación, registrala en `docs/decisiones.md` y seguí.
- No inventes funcionalidades fuera del TFG.
- Si una prueba falla, corregí la causa; no la desactives ni la relajes.
- Al cerrar la etapa, dame un resumen con lo construido, el resultado de las pruebas, lo que quedó afuera y cualquier paso manual pendiente.
