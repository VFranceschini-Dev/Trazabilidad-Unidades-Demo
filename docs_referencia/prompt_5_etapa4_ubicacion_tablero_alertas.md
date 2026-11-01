# Demo — Plataforma de Trazabilidad de Unidades Demo
# Prompt 5 de 6 · Etapa 4: ubicación, tablero, alertas y cierre del ciclo

## Rol y objetivo general

Actuá como **ingeniero de software senior en Python** con experiencia en FastAPI, PostgreSQL, Docker y automatización con n8n. Vas a construir la **demo funcional** del prototipo del Trabajo Final de Graduación *"Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias"* (Licenciatura en Informática, Universidad Siglo 21).

La demo responde a la consigna de la cuarta entrega: codificar los procesos de negocio que forman el núcleo del sistema (no los ABM de tablas generales) y entregar un paquete con el prototipo ejecutable, el código fuente y un instructivo de puesta en marcha, para publicarlo en Google Drive.

**Criterio de éxito.** En una máquina limpia con Docker, alguien que no conoce el proyecto ejecuta `make demo`, abre el navegador y recorre en unos 10 minutos el ciclo completo: un test drive, la llegada de una multa por correo, su lectura automática, la validación, la imputación al responsable confirmada con GPS, un préstamo de Posventa con devolución con daños y el bloqueo de un pase a venta por actas pendientes.

Leé completos los documentos de `docs_referencia/` antes de escribir código: la tercera entrega del TFG (`*3ra_Entrega.docx`), el plan de desarrollo por etapas y las imágenes de `referencia_pantallas/`. Si algo de este prompt contradice al TFG, gana el TFG y la diferencia se anota en `docs/decisiones.md`.

**Punto de partida.** Las etapas 0 a 3 ya están hechas en este repositorio. Antes de empezar, leé `docs/decisiones.md`, `docs/especificacion.md` y el código existente, corré `make test` y confirmá que todo pasa. No reescribas lo que ya funciona: extendelo.

## Modelo de datos de esta etapa

| Tabla | Puntos clave |
| --- | --- |
| `alerta` | tipo (ROTACION_VENCIDA, PRESTAMO_DEMORADO, SERVICE_PROXIMO, MULTA_POR_VENCER, ACTA_A_VALIDAR, DEVOLUCION_CON_DANOS, SIN_RESPONSABLE), referencia a unidad o acta, mensaje, estado, cierre con usuario, fecha y acción realizada; sin duplicar una alerta abierta del mismo tipo y referencia |
| `parametro` | clave, valor, circuito y sucursal opcionales: plazo de rotación en meses por circuito, umbral OCR 80, aviso de service 500 km, aviso de multa 5 días, duración de token, intentos máximos |
| `posicion_cache` | última posición conocida por unidad, para responder cuando Traccar no está disponible (HU-11 criterio 3) |

## Transiciones de esta etapa

| Estado origen | Evento | Estado destino | HU | Precondiciones |
| --- | --- | --- | --- | --- |
| DISPONIBLE o ASIGNADA | PASE_VENTA | EN_VENTA | HU-14 | sin actas PENDIENTE_VALIDACION, VALIDADA sin imputar; sin préstamo ni service abiertos |
| EN_VENTA | BAJA | BAJA | HU-14 | motivo: venta como usado o devolución a la terminal |
| cualquiera | POSICION, INFRACCION | sin cambio | HU-10, HU-11 | eventos informativos |

## API de esta etapa

Prefijo `/api/v1`, documentación en `/api/v1/docs`. Toda ruta exige token y rol salvo `salud` y `auth/ingresar`. Errores con un formato común `{codigo, mensaje, detalle}`.

| Método | Ruta | HU | Roles |
| --- | --- | --- | --- |
| GET | `/unidades` (filtros: sucursal, circuito, estado) | HU-12 | según perfil; el asesor solo ve las suyas |
| POST | `/unidades/{id}/pase-venta` · `/baja` | HU-14 | Resp. Marketing y Ventas |
| GET | `/unidades/{id}/ubicacion` | HU-11 | lectura según perfil |
| GET | `/tablero/indicadores` | HU-12 | Gerencia y responsables |
| GET | `/alertas` · POST `/alertas/{id}/cerrar` | HU-13 | responsables de área |
| POST | `/alertas/ejecutar-control` | HU-13 | Administrador del sistema |
| GET | `/salud` | — | público |

## Ubicación

Servicio `traccar` (web 8082, OsmAnd 5055). El adaptador `TraccarPosiciones` consulta la última posición y la
posición más cercana a un instante (±15 minutos), y guarda la última en `posicion_cache` para responder cuando Traccar
no está disponible. Activá ahora la comparación de posición en la sugerencia de HU-10.

![Arquitectura del prototipo](referencia_pantallas/ref_arquitectura.png)

## Datos de esta etapa

- **Simulador GPS** (`scripts/simular_gps.py`): envía posiciones por OsmAnd a `traccar:5055` para las 15 unidades, con recorridos sobre coordenadas reales de Resistencia, Corrientes, Formosa y Sáenz Peña, coherentes con los usos y préstamos de la semilla. Al iniciar, da de alta los dispositivos en Traccar por su API.
- **Casos que disparan cada alerta:** una rotación vencida, un préstamo demorado, una unidad a menos de 500 km del service y una multa imputada que vence en menos de 5 días.
![Modelo de acta de infracción](referencia_pantallas/ref_modelo_acta.jpg)

## Pantallas de esta etapa

Streamlit con navegación multipágina y menú lateral según el rol. Cada pantalla replica su imagen de referencia en contenido, disposición y estilo. El cliente de la API vive en `frontend/cliente_api.py`, maneja el token en `st.session_state` y redirige al ingreso si la sesión vence.

| Pantalla | Imagen | HU | Rol principal | Navegación |
| --- | --- | --- | --- | --- |
| P2 Tablero | `P2_tablero.png` | HU-12, HU-13 | Gerencia, responsables | → P3 desde la tabla; cada alerta → pantalla donde se resuelve |
| P9 Alertas | `P9_alertas.png` | HU-13 | responsables | cada alerta → su pantalla; cierre con acción realizada |
| P10 Pase a venta y baja | `P10_pase_venta_baja.png` | HU-14 | Resp. Marketing y Ventas | controles previos; actas → P6 |

Abrí cada imagen antes de programar su pantalla; replicá su contenido, disposición y estilo. Rutas relativas a `docs_referencia/`.

**P2. Tablero del parque demo**

![P2. Tablero del parque demo](referencia_pantallas/P2_tablero.png)

**P9. Alertas de gestión**

![P9. Alertas de gestión](referencia_pantallas/P9_alertas.png)

**P10. Pase a venta y baja**

![P10. Pase a venta y baja](referencia_pantallas/P10_pase_venta_baja.png)

**Estilo común** (tomado de las referencias): menú lateral gris claro (`#F0F2F6`) con "Parque Demo" y "Trazabilidad de unidades demo"; títulos azul marino (`#1F3864`); contenido en tarjetas blancas con borde `#DDE1E7` y radio 10 px; chips de estado (DISPONIBLE verde, ASIGNADA azul, EN USO ámbar, EN PRÉSTAMO violeta, EN SERVICE gris, EN VENTA rojo, BAJA oscuro); botón primario azul marino, secundario con borde gris y destructivo con borde y texto rojo; alertas con barra lateral roja, ámbar o azul. Tema en `.streamlit/config.toml` (`[theme]`) y detalles en `estilos.css`, inyectado una vez. Ocultá el menú, el pie y la barra de despliegue de Streamlit. Sin logos ni colores de Ford.

Completá en P3 el mapa con la última posición y el botón Pasar a venta.

## Historias de usuario de esta etapa

Cada criterio de aceptación se implementa y tiene al menos una prueba.

### HU-11. Consulta de ubicación mediante Traccar

Como responsable de área quiero ver la última posición conocida de una unidad en su ficha para saber dónde se encuentra sin ingresar a otra plataforma.

1. Dada una unidad con dispositivo vinculado, cuando se abre su ficha, entonces se muestra en un mapa la última posición con fecha y hora.
2. Dada una unidad sin dispositivo vinculado, cuando se abre la ficha, entonces se informa que no hay datos de ubicación.
3. Dado que el servidor Traccar no responde, cuando se consulta, entonces se muestra la última posición guardada y un aviso.

### HU-12. Tablero de indicadores del parque demo

Como gerente quiero ver en un tablero la cantidad de unidades por estado y por sucursal para tener una visión general del parque demo.

1. Dado el ingreso al tablero, cuando se carga, entonces se muestran las unidades activas, disponibles, asignadas, en préstamo, en service y en venta, y las multas pendientes.
2. Dado un filtro por sucursal o circuito, cuando se aplica, entonces los indicadores y la tabla se recalculan.
3. Dada una unidad de la tabla, cuando se selecciona, entonces se abre su ficha.

### HU-13. Alertas de gestión

Como responsable de área quiero recibir alertas sobre rotaciones vencidas, préstamos demorados, service próximo y multas por vencer para actuar a tiempo.

1. Dada una unidad que superó su fecha límite de rotación, cuando se ejecuta el control diario, entonces se genera una alerta de rotación vencida.
2. Dado un préstamo sin devolver después de la fecha prevista, cuando se ejecuta el control, entonces se genera una alerta de préstamo demorado.
3. Dada una unidad a menos de 500 km del service, cuando se actualiza su kilometraje, entonces se genera una alerta de service próximo.
4. Dada una multa imputada que vence en cinco días o menos, cuando se ejecuta el control, entonces se genera una alerta.
5. Dada una alerta resuelta, cuando el responsable la cierra, entonces queda registrado quién y cuándo la cerró.

### HU-14. Pase a venta y baja de la unidad

Como responsable de Marketing y Ventas quiero pasar una unidad a venta y luego darla de baja para cerrar su ciclo de vida en el parque demo.

1. Dada una unidad DISPONIBLE o ASIGNADA sin infracciones pendientes, cuando se la pasa a venta, entonces su estado cambia a EN_VENTA.
2. Dada una unidad con actas pendientes de validación o imputación, cuando se intenta pasarla a venta, entonces el sistema lo impide y las lista.
3. Dada una unidad EN_VENTA, cuando se registra la venta o la devolución a la terminal, entonces pasa a BAJA y conserva todo su historial para consulta.

## Objetivo y cierre de esta etapa

**Etapa 4. Ubicación, tablero, alertas y cierre (HU-11, HU-12, HU-13, HU-14)**
- Traccar con dispositivos y simulador; caché de última posición.
- Indicadores, control diario de alertas con APScheduler y botón "Ejecutar control ahora".
- Pase a venta y baja con sus bloqueos.
- Pantallas P2, P9 y P10, y mapa en P3.
- Cierre: las cuatro alertas de la semilla aparecen al ejecutar el control; el pase a venta con actas pendientes se rechaza y las lista. Commit: `etapa 4: ubicación, tablero y alertas`.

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
