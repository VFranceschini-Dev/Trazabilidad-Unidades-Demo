# Demo — Plataforma de Trazabilidad de Unidades Demo
# Prompt 3 de 6 · Etapa 2: operación diaria

## Rol y objetivo general

Actuá como **ingeniero de software senior en Python** con experiencia en FastAPI, PostgreSQL, Docker y automatización con n8n. Vas a construir la **demo funcional** del prototipo del Trabajo Final de Graduación *"Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias"* (Licenciatura en Informática, Universidad Siglo 21).

La demo responde a la consigna de la cuarta entrega: codificar los procesos de negocio que forman el núcleo del sistema (no los ABM de tablas generales) y entregar un paquete con el prototipo ejecutable, el código fuente y un instructivo de puesta en marcha, para publicarlo en Google Drive.

**Criterio de éxito.** En una máquina limpia con Docker, alguien que no conoce el proyecto ejecuta `make demo`, abre el navegador y recorre en unos 10 minutos el ciclo completo: un test drive, la llegada de una multa por correo, su lectura automática, la validación, la imputación al responsable confirmada con GPS, un préstamo de Posventa con devolución con daños y el bloqueo de un pase a venta por actas pendientes.

Leé completos los documentos de `docs_referencia/` antes de escribir código: la tercera entrega del TFG (`*3ra_Entrega.docx`), el plan de desarrollo por etapas y las imágenes de `referencia_pantallas/`. Si algo de este prompt contradice al TFG, gana el TFG y la diferencia se anota en `docs/decisiones.md`.

**Punto de partida.** Las etapas 0 y 1 ya están hechas en este repositorio. Antes de empezar, leé `docs/decisiones.md`, `docs/especificacion.md` y el código existente, corré `make test` y confirmá que todo pasa. No reescribas lo que ya funciona: extendelo.

## Modelo de datos de esta etapa

| Tabla | Puntos clave |
| --- | --- |
| `uso_comercial` | `tipo_uso` (TEST_DRIVE, GIRA, GUARDIA, EVENTO), salida/regreso con fecha y km, `CHECK km_regreso >= km_salida` |
| `prestamo` | orden de reparación, cliente, entrega/devolución con fecha, km, combustible (0 a 8), control previo en JSONB, `fecha_devolucion_prevista`; una sola abierta por unidad |

Índices: `uso_comercial (id_unidad, fecha_hora_salida)` y `prestamo (id_unidad, fecha_hora_entrega)`.

Las alertas de devolución con daños (HU-06) se guardan en la tabla `alerta`; si todavía no existe, creala ahora con
la estructura descrita en `docs/especificacion.md` o, si no está, con: tipo, referencia a unidad o acta, mensaje,
estado (ABIERTA, CERRADA), usuario y fecha de cierre y acción realizada.

## Transiciones de esta etapa

| Estado origen | Evento | Estado destino | HU | Precondiciones |
| --- | --- | --- | --- | --- |
| ASIGNADA | SALIDA | EN_USO | HU-04 | el usuario es el responsable asignado |
| EN_USO | REGRESO | ASIGNADA | HU-04 | km de regreso ≥ km de salida |
| DISPONIBLE | PRESTAMO | EN_PRESTAMO | HU-05 | circuito POSVENTA; service no vencido; control previo completo o justificado |
| EN_PRESTAMO | DEVOLUCION | DISPONIBLE | HU-06 | km de devolución ≥ km de entrega |

Todas pasan por el motor de estados de `core`. El responsable vigente (HU-07) ya debe tener en cuenta usos y préstamos.

## API de esta etapa

Prefijo `/api/v1`, documentación en `/api/v1/docs`. Toda ruta exige token y rol salvo `salud` y `auth/ingresar`. Errores con un formato común `{codigo, mensaje, detalle}`.

| Método | Ruta | HU | Roles |
| --- | --- | --- | --- |
| POST | `/usos/salida` · `/usos/{id}/regreso` | HU-04 | Asesor comercial |
| POST | `/prestamos` · `/prestamos/{id}/devolucion` · GET `/prestamos?activos=true` | HU-05, HU-06 | Resp. Posventa |
| GET | `/salud` | — | público |

Todas las operaciones que registran un movimiento aceptan `fecha_hora` opcional para la carga diferida: si se envía, el evento se guarda con ese instante y `carga_diferida = true`; nunca puede ser futura ni anterior al último evento de la unidad.

## Datos de esta etapa

Ampliá la semilla con unos 30 días de historia coherente de test drives, giras, guardias, eventos y préstamos, con
carga diferida, incluyendo un préstamo demorado (fecha prevista vencida) para la Etapa 4.

## Pantallas de esta etapa

Streamlit con navegación multipágina y menú lateral según el rol. Cada pantalla replica su imagen de referencia en contenido, disposición y estilo. El cliente de la API vive en `frontend/cliente_api.py`, maneja el token en `st.session_state` y redirige al ingreso si la sesión vence.

| Pantalla | Imagen | HU | Rol principal | Navegación |
| --- | --- | --- | --- | --- |
| P5 Préstamo por garantía | `P5_prestamo_garantia.png` | HU-05, HU-06 | Resp. Posventa | pestañas Entrega, Devolución, Préstamos activos |
| P7 Registro de uso (celular) | `P7_registro_uso_movil.png` | HU-04 | Asesor comercial | pestañas Salida y Regreso |

Abrí cada imagen antes de programar su pantalla; replicá su contenido, disposición y estilo. Rutas relativas a `docs_referencia/`.

**P5. Préstamo por garantía**

![P5. Préstamo por garantía](referencia_pantallas/P5_prestamo_garantia.png)

**P7. Registro de uso comercial (celular)**

![P7. Registro de uso comercial (celular)](referencia_pantallas/P7_registro_uso_movil.png)

**Estilo común** (tomado de las referencias): menú lateral gris claro (`#F0F2F6`) con "Parque Demo" y "Trazabilidad de unidades demo"; títulos azul marino (`#1F3864`); contenido en tarjetas blancas con borde `#DDE1E7` y radio 10 px; chips de estado (DISPONIBLE verde, ASIGNADA azul, EN USO ámbar, EN PRÉSTAMO violeta, EN SERVICE gris, EN VENTA rojo, BAJA oscuro); botón primario azul marino, secundario con borde gris y destructivo con borde y texto rojo; alertas con barra lateral roja, ámbar o azul. Tema en `.streamlit/config.toml` (`[theme]`) y detalles en `estilos.css`, inyectado una vez. Ocultá el menú, el pie y la barra de despliegue de Streamlit. Sin logos ni colores de Ford.

P7 tiene que ser cómoda en un celular de 390 px: campos grandes, un solo botón principal y menos de un minuto para
completar la salida. Agregá en P3 los botones Registrar salida o regreso según el estado.

## Historias de usuario de esta etapa

Cada criterio de aceptación se implementa y tiene al menos una prueba.

### HU-04. Registro de uso comercial

Como asesor comercial quiero registrar la salida y el regreso de la unidad en un test drive, gira, guardia o evento para que quede constancia de quién la usó, cuándo y con qué kilometraje.

1. Dada una unidad ASIGNADA al asesor, cuando registra la salida con tipo de uso y kilometraje, entonces la unidad pasa a EN_USO.
2. Dado un test drive, cuando se registra la salida, entonces el sistema solicita los datos del cliente prospecto.
3. Dado el regreso de la unidad, cuando el kilometraje informado es menor que el de salida, entonces el sistema rechaza el registro.
4. Dado el regreso registrado, cuando se confirma, entonces la unidad vuelve a ASIGNADA y se actualiza su kilometraje.

### HU-05. Entrega de unidad en préstamo por garantía

Como responsable de Posventa quiero registrar la entrega de una unidad demo a un cliente con vehículo en garantía para saber quién la tiene y en qué condiciones la recibió.

1. Dada una unidad del circuito Posventa en estado DISPONIBLE, cuando se completan orden de reparación, cliente, kilometraje, combustible y control previo, entonces la unidad pasa a EN_PRESTAMO.
2. Dada una unidad con el service vencido según su kilometraje, cuando se intenta prestarla, entonces el sistema bloquea la entrega.
3. Dado un préstamo registrado, cuando se confirma, entonces queda guardada la fecha y hora exacta de entrega y la fecha prevista de devolución.
4. Dado un ítem del control previo sin marcar, cuando se confirma, entonces el sistema exige una observación que lo justifique.

### HU-06. Devolución de unidad prestada

Como responsable de Posventa quiero registrar la devolución de una unidad prestada para cerrar el préstamo y dejar constancia de su estado.

1. Dado un préstamo activo, cuando se registran hora, kilometraje, combustible y estado de devolución, entonces el préstamo se cierra y la unidad vuelve a DISPONIBLE.
2. Dada una devolución con daños informados, cuando se confirma, entonces se genera una alerta para el responsable de Posventa.
3. Dado un préstamo cuya fecha prevista ya pasó, cuando se consulta la lista de préstamos activos, entonces aparece marcado como demorado.

## Objetivo y cierre de esta etapa

**Etapa 2. Operación diaria (HU-04, HU-05, HU-06)**
- Usos comerciales y préstamos con control previo, carga diferida, service desde la ficha.
- Pantallas P5 y P7 (probada a 390 px).
- Cierre: criterios de aceptación de las tres historias en verde. Commit: `etapa 2: operación diaria`.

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
