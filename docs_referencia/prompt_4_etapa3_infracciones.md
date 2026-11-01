# Demo — Plataforma de Trazabilidad de Unidades Demo
# Prompt 4 de 6 · Etapa 3: circuito de infracciones

## Rol y objetivo general

Actuá como **ingeniero de software senior en Python** con experiencia en FastAPI, PostgreSQL, Docker y automatización con n8n. Vas a construir la **demo funcional** del prototipo del Trabajo Final de Graduación *"Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias"* (Licenciatura en Informática, Universidad Siglo 21).

La demo responde a la consigna de la cuarta entrega: codificar los procesos de negocio que forman el núcleo del sistema (no los ABM de tablas generales) y entregar un paquete con el prototipo ejecutable, el código fuente y un instructivo de puesta en marcha, para publicarlo en Google Drive.

**Criterio de éxito.** En una máquina limpia con Docker, alguien que no conoce el proyecto ejecuta `make demo`, abre el navegador y recorre en unos 10 minutos el ciclo completo: un test drive, la llegada de una multa por correo, su lectura automática, la validación, la imputación al responsable confirmada con GPS, un préstamo de Posventa con devolución con daños y el bloqueo de un pase a venta por actas pendientes.

Leé completos los documentos de `docs_referencia/` antes de escribir código: la tercera entrega del TFG (`*3ra_Entrega.docx`), el plan de desarrollo por etapas y las imágenes de `referencia_pantallas/`. Si algo de este prompt contradice al TFG, gana el TFG y la diferencia se anota en `docs/decisiones.md`.

**Punto de partida.** Las etapas 0, 1 y 2 ya están hechas en este repositorio. Antes de empezar, leé `docs/decisiones.md`, `docs/especificacion.md` y el código existente, corré `make test` y confirmá que todo pasa. No reescribas lo que ya funciona: extendelo.

## Modelo de datos de esta etapa

| Tabla | Puntos clave |
| --- | --- |
| `infraccion` | `nro_acta` único, `patente_leida`, `fecha_hora_infraccion`, jurisdicción, monto NUMERIC(12,2), vencimiento, `archivo_pdf`, `confianza_ocr` y confianza por campo en JSONB, estado (PENDIENTE_VALIDACION, VALIDADA, IMPUTADA, PAGADA, RECHAZADA), `id_unidad` nulo, `id_resp_usuario` / `id_resp_cliente` con `CHECK` de que solo uno tenga valor, quién validó y cuándo |
| `alerta` | tipo (ROTACION_VENCIDA, PRESTAMO_DEMORADO, SERVICE_PROXIMO, MULTA_POR_VENCER, ACTA_A_VALIDAR, DEVOLUCION_CON_DANOS, SIN_RESPONSABLE), referencia a unidad o acta, mensaje, estado, cierre con usuario, fecha y acción realizada; sin duplicar una alerta abierta del mismo tipo y referencia |

Índices: `infraccion (estado)` e `infraccion (patente_leida)`.

## API de esta etapa

Prefijo `/api/v1`, documentación en `/api/v1/docs`. Toda ruta exige token y rol salvo `salud` y `auth/ingresar`. Errores con un formato común `{codigo, mensaje, detalle}`.

| Método | Ruta | HU | Roles |
| --- | --- | --- | --- |
| POST | `/infracciones/ingesta` (multipart PDF) | HU-08 | usuario técnico de n8n (API key) |
| GET | `/infracciones?estado=` · `/infracciones/{id}` · `/infracciones/{id}/pdf` | HU-09 | Administración |
| PUT | `/infracciones/{id}/validar` · `/rechazar` | HU-09 | Administración |
| GET | `/infracciones/{id}/sugerencia` | HU-10 | Administración |
| POST | `/infracciones/{id}/imputar` · `/pagar` | HU-10 | Administración |
| GET | `/salud` | — | público |

## Circuito de actas (HU-08 a HU-10)

**Flujo de n8n** (`n8n/flujo_actas.json`, importado al iniciar con la CLI de n8n):
`IMAP Email Trigger` (casilla `administracion@demo.local` de GreenMail, cada minuto) → filtrar adjuntos PDF → `HTTP Request` multipart a `POST /api/v1/infracciones/ingesta` con la API key del usuario técnico → marcar el correo como leído. Si la API responde con error, el flujo reintenta tres veces y deja el correo sin leer.

**Lectura del acta** (en el backend, `integraciones/ocr_tesseract.py`, detrás de la interfaz `LectorActas`):
1. Si el PDF tiene capa de texto, extraerla con `pdfplumber` y asignar confianza 99 a lo que coincida.
2. Si no, rasterizar con `pdf2image` a 300 ppp y pasar por Tesseract con `image_to_data`, idioma `spa`.
3. Extraer cada campo con expresiones regulares tolerantes: número de acta, patente (formatos `AA 999 AA` y `AAA 999`, normalizada), fecha y hora, lugar o jurisdicción, monto (formato argentino `$ 185.400,00`) y vencimiento.
4. La confianza de cada campo es el promedio de la confianza de las palabras que lo componen; la confianza general, el promedio de los campos encontrados.
5. Idempotencia por `nro_acta`: si ya existe, responder `200` con la existente y no duplicar. Si no se pudo leer ningún dato, guardar el PDF igual, con estado PENDIENTE_VALIDACION y sin datos, para carga manual.
6. Al registrar un acta se genera la alerta ACTA_A_VALIDAR.

**Sugerencia de imputación (HU-10):** buscar la unidad por patente, llamar a `responsable_vigente` con la fecha y hora del acta, y consultar a Traccar la posición más cercana a ese instante (±15 minutos). Indicar si coincide con el lugar del acta comparando la localidad por geocodificación inversa simple (tabla de localidades de la demo con coordenadas) o, si no hay dato, informar "sin posición". Si no hay responsable identificable, imputar al responsable de la sucursal y generar la alerta SIN_RESPONSABLE.

## Servicios que se suman

Agregá al `docker-compose.yml`, si no están: `mail` (GreenMail, SMTP 3025 e IMAP 3143) y `n8n` (puerto 5678, volumen
propio, importación de `n8n/flujo_actas.json` al iniciar). La posición de Traccar para la sugerencia de HU-10 se
completa en la Etapa 4: por ahora el adaptador devuelve "sin posición" si Traccar no está disponible.

## Datos de esta etapa

![Modelo de acta de infracción](referencia_pantallas/ref_modelo_acta.jpg)

- **Actas de prueba** (`scripts/generar_actas.py`, con ReportLab, siguiendo `ref_modelo_acta.jpg`): 8 PDF de Resistencia, Corrientes, Formosa, Sáenz Peña y Ruta Nacional 11; cinco con texto nítido, dos rasterizadas con ruido y rotación leve, una ilegible, y una con número de acta repetido. Una de ellas corresponde a la patente y al horario del test drive del guion.

Sumá a la semilla un acta ya imputada con vencimiento en menos de 5 días, para la alerta de la Etapa 4.

## Pantallas de esta etapa

Streamlit con navegación multipágina y menú lateral según el rol. Cada pantalla replica su imagen de referencia en contenido, disposición y estilo. El cliente de la API vive en `frontend/cliente_api.py`, maneja el token en `st.session_state` y redirige al ingreso si la sesión vence.

| Pantalla | Imagen | HU | Rol principal | Navegación |
| --- | --- | --- | --- | --- |
| P6 Validación de acta | `P6_validacion_acta.png` | HU-08, HU-09, HU-10 | Administración | bandeja de actas → validación → imputación |

Abrí cada imagen antes de programar su pantalla; replicá su contenido, disposición y estilo. Rutas relativas a `docs_referencia/`.

**P6. Validación de acta de infracción**

![P6. Validación de acta de infracción](referencia_pantallas/P6_validacion_acta.png)

**Estilo común** (tomado de las referencias): menú lateral gris claro (`#F0F2F6`) con "Parque Demo" y "Trazabilidad de unidades demo"; títulos azul marino (`#1F3864`); contenido en tarjetas blancas con borde `#DDE1E7` y radio 10 px; chips de estado (DISPONIBLE verde, ASIGNADA azul, EN USO ámbar, EN PRÉSTAMO violeta, EN SERVICE gris, EN VENTA rojo, BAJA oscuro); botón primario azul marino, secundario con borde gris y destructivo con borde y texto rojo; alertas con barra lateral roja, ámbar o azul. Tema en `.streamlit/config.toml` (`[theme]`) y detalles en `estilos.css`, inyectado una vez. Ocultá el menú, el pie y la barra de despliegue de Streamlit. Sin logos ni colores de Ford.

Agregá una bandeja de actas (lista con filtros por estado) desde la que se abre P6.

## Historias de usuario de esta etapa

Cada criterio de aceptación se implementa y tiene al menos una prueba.

### HU-08. Captura automática de actas de infracción

Como integrante de Administración quiero que las actas que llegan en PDF al correo institucional se lean de forma automática para no transcribir los datos a mano.

1. Dado un correo nuevo con un PDF adjunto, cuando el flujo automático lo procesa, entonces se extraen número de acta, patente, fecha y hora, jurisdicción, monto y vencimiento.
2. Dada una extracción, cuando termina, entonces el acta queda en estado PENDIENTE_VALIDACION con el porcentaje de confianza de cada dato.
3. Dado un número de acta ya registrado, cuando llega de nuevo, entonces el sistema no la duplica.
4. Dado un PDF ilegible, cuando no se pueden extraer datos, entonces el acta queda igualmente registrada para carga manual.

### HU-09. Validación de los datos del acta

Como integrante de Administración quiero revisar y corregir los datos extraídos junto al PDF original para asegurar que la información registrada es correcta.

1. Dada un acta pendiente, cuando se abre, entonces se muestran el PDF y los datos extraídos lado a lado.
2. Dado un dato con confianza menor al 80 %, cuando se muestra, entonces aparece resaltado para su revisión.
3. Dada una patente que no corresponde a ninguna unidad demo, cuando se valida, entonces el sistema lo informa y permite rechazar el acta.
4. Dada la confirmación de los datos, cuando se guarda, entonces el acta pasa a VALIDADA y se registra quién la validó.

### HU-10. Imputación de la infracción al responsable

Como integrante de Administración quiero que el sistema sugiera quién tenía la unidad en el momento de la infracción para imputar la multa al responsable correcto.

1. Dada un acta validada, cuando se busca el responsable, entonces el sistema propone el usuario o cliente del evento vigente en esa fecha y hora.
2. Dada una posición de Traccar disponible para ese momento, cuando se muestra la sugerencia, entonces se indica si coincide con el lugar del acta.
3. Dada la confirmación, cuando se imputa, entonces el acta pasa a IMPUTADA y se agrega el evento al historial de la unidad.
4. Dado que no hay un responsable identificable, cuando se consulta, entonces el acta queda imputada al responsable de la sucursal y se genera una alerta.

Agregá a `docs/especificacion.md` el circuito de actas de este prompt.

## Objetivo y cierre de esta etapa

**Etapa 3. Infracciones (HU-08, HU-09, HU-10)**
- GreenMail, flujo de n8n importado automáticamente, lector de actas, generador y envío de actas de prueba.
- Bandeja y pantalla P6 con el PDF y los campos lado a lado, resaltando los menores a 80 %.
- Cierre: `make actas` procesa las 8 actas sin duplicar, la ilegible queda para carga manual y la del guion se imputa al asesor correcto. Commit: `etapa 3: circuito de infracciones`.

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
