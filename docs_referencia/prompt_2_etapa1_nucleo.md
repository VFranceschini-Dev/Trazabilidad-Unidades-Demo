# Demo — Plataforma de Trazabilidad de Unidades Demo
# Prompt 2 de 6 · Etapa 1: núcleo de trazabilidad

## Rol y objetivo general

Actuá como **ingeniero de software senior en Python** con experiencia en FastAPI, PostgreSQL, Docker y automatización con n8n. Vas a construir la **demo funcional** del prototipo del Trabajo Final de Graduación *"Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias"* (Licenciatura en Informática, Universidad Siglo 21).

La demo responde a la consigna de la cuarta entrega: codificar los procesos de negocio que forman el núcleo del sistema (no los ABM de tablas generales) y entregar un paquete con el prototipo ejecutable, el código fuente y un instructivo de puesta en marcha, para publicarlo en Google Drive.

**Criterio de éxito.** En una máquina limpia con Docker, alguien que no conoce el proyecto ejecuta `make demo`, abre el navegador y recorre en unos 10 minutos el ciclo completo: un test drive, la llegada de una multa por correo, su lectura automática, la validación, la imputación al responsable confirmada con GPS, un préstamo de Posventa con devolución con daños y el bloqueo de un pase a venta por actas pendientes.

Leé completos los documentos de `docs_referencia/` antes de escribir código: la tercera entrega del TFG (`*3ra_Entrega.docx`), el plan de desarrollo por etapas y las imágenes de `referencia_pantallas/`. Si algo de este prompt contradice al TFG, gana el TFG y la diferencia se anota en `docs/decisiones.md`.

**Punto de partida.** La etapa 0 ya está hecha en este repositorio. Antes de empezar, leé `docs/decisiones.md`, `docs/especificacion.md` y el código existente, corré `make test` y confirmá que todo pasa. No reescribas lo que ya funciona: extendelo.

## Modelo de datos de esta etapa

Respetá los nombres y tipos del diccionario de datos del TFG (Tablas 23 a 29).

![Diagrama entidad relación](referencia_pantallas/ref_der.png)

| Tabla | Puntos clave |
| --- | --- |
| `sucursal` | 4 sedes: Casa Central, Formosa, Sáenz Peña, División Usados |
| `usuario` | legajo, correo único, nombre, rol, `id_sucursal`, activo, hash, intentos fallidos, bloqueado hasta, debe cambiar contraseña, `es_demo` |
| `cliente` | documento, nombre, contacto (datos ficticios) |
| `unidad_demo` | `vin` CHAR(17) único, `patente` única, modelo/versión, `circuito` (COMERCIAL, POSVENTA), `estado_actual`, `id_sucursal`, `km_actual`, `km_proximo_service`, `fecha_alta`, `fecha_limite_rotacion`, `id_dispositivo_traccar` nulo |
| `evento_unidad` | `id_evento` BIGINT, `id_unidad`, `tipo_evento`, `estado_anterior`, `estado_nuevo`, `fecha_hora` TIMESTAMPTZ, `id_usuario` nulo, `origen` (WEB, N8N, TRACCAR, DMS), `carga_diferida` BOOL, `datos` JSONB |
| `asignacion` | `fecha_desde`, `fecha_hasta` nula mientras está vigente; índice único parcial: una sola asignación abierta por unidad |
| `parametro` | clave, valor, circuito y sucursal opcionales: plazo de rotación en meses por circuito, umbral OCR 80, aviso de service 500 km, aviso de multa 5 días, duración de token, intentos máximos |
| `auditoria` | usuario, acción, recurso, fecha, IP, resultado (ingresos, intentos fallidos y operaciones) |

**Historial inmutable, implementado de dos formas a la vez:**
1. Un trigger `BEFORE UPDATE OR DELETE` sobre `evento_unidad` que lance una excepción.
2. Dos roles de base: uno de migraciones (dueño de las tablas) y otro de aplicación con `SELECT, INSERT` sobre `evento_unidad`. La API se conecta con el de aplicación.

Índices: `evento_unidad (id_unidad, fecha_hora DESC)` y `asignacion (id_unidad, fecha_desde)`.

## Motor de estados

![Diagrama de estados de la unidad demo](referencia_pantallas/ref_diagrama_estados.png)

Una sola función en `core/estados.py`, por ejemplo `transicionar(sesion, unidad, evento, usuario, origen, datos, fecha_hora=None)`, que en una misma transacción: bloquea la fila de la unidad (`SELECT … FOR UPDATE`), valida la transición contra la tabla, verifica las precondiciones, actualiza `estado_actual` e inserta el evento. Una transición no prevista devuelve `409` con el estado actual y las acciones permitidas.

| Estado origen | Evento | Estado destino | HU | Precondiciones |
| --- | --- | --- | --- | --- |
| — | ALTA | DISPONIBLE | HU-02 | VIN de 17 caracteres y patente sin registrar |
| DISPONIBLE | ASIGNACION | ASIGNADA | HU-03 | circuito COMERCIAL; responsable activo y de la sucursal destino |
| ASIGNADA | REASIGNACION | ASIGNADA | HU-03 | cierra la asignación vigente y abre otra |
| ASIGNADA | LIBERACION | DISPONIBLE | HU-03 | cierra la asignación vigente |
| ASIGNADA | SALIDA | EN_USO | HU-04 | el usuario es el responsable asignado |
| EN_USO | REGRESO | ASIGNADA | HU-04 | km de regreso ≥ km de salida |
| DISPONIBLE | PRESTAMO | EN_PRESTAMO | HU-05 | circuito POSVENTA; service no vencido; control previo completo o justificado |
| EN_PRESTAMO | DEVOLUCION | DISPONIBLE | HU-06 | km de devolución ≥ km de entrega |
| DISPONIBLE | INGRESO_SERVICE | EN_SERVICE | HU-07 | — |
| EN_SERVICE | FIN_SERVICE | DISPONIBLE | HU-07 | actualiza km y próximo service |
| DISPONIBLE o ASIGNADA | PASE_VENTA | EN_VENTA | HU-14 | sin actas PENDIENTE_VALIDACION, VALIDADA sin imputar; sin préstamo ni service abiertos |
| EN_VENTA | BAJA | BAJA | HU-14 | motivo: venta como usado o devolución a la terminal |
| cualquiera | POSICION, INFRACCION | sin cambio | HU-10, HU-11 | eventos informativos |

Los tipos REASIGNACION, LIBERACION, INGRESO_SERVICE y FIN_SERVICE no figuran en el diccionario de datos del TFG pero los requieren HU-03 y HU-07: agregalos y registralo en `docs/decisiones.md`.

## Responsable vigente en una fecha y hora

`core/historial.py` expone `responsable_vigente(id_unidad, instante) -> Responsable | None`, que devuelve el tipo (usuario o cliente), su identificador, el evento que lo justifica y el período. Orden de búsqueda: préstamo cuyo intervalo de entrega a devolución contenga el instante; si no, uso comercial cuyo intervalo de salida a regreso lo contenga; si no, asignación vigente en ese instante; si no, `None`. Los intervalos abiertos se toman hasta el momento actual. Esta función la usan HU-07 (criterio 4) y HU-10, y tiene pruebas con bordes exactos (instante igual a la salida, igual al regreso, sin datos).

## API de esta etapa

Prefijo `/api/v1`, documentación en `/api/v1/docs`. Toda ruta exige token y rol salvo `salud` y `auth/ingresar`. Errores con un formato común `{codigo, mensaje, detalle}`.

| Método | Ruta | HU | Roles |
| --- | --- | --- | --- |
| POST | `/auth/ingresar` · `/auth/salir` · `/auth/cambiar-clave` · `/auth/recuperar` | HU-01 | público / autenticado |
| GET | `/yo` (usuario, rol, menú permitido) | HU-01 | autenticado |
| POST | `/unidades` | HU-02 | Resp. Marketing y Ventas (COMERCIAL), Resp. Posventa (POSVENTA) |
| GET | `/unidades/{id}` · `/unidades/{id}/historial` · `/unidades/{id}/responsable?en=` | HU-07 | lectura según perfil |
| POST | `/unidades/{id}/asignaciones` · `/reasignar` · `/liberar` | HU-03 | Resp. Marketing y Ventas |
| POST | `/unidades/{id}/service/ingreso` · `/service/fin` | HU-07 | Resp. Posventa, Resp. Marketing y Ventas |
| POST | `/sincronizacion/dms` | HU-15 | Administrador del sistema |
| GET | `/salud` | — | público |

Todas las operaciones que registran un movimiento aceptan `fecha_hora` opcional para la carga diferida: si se envía, el evento se guarda con ese instante y `carga_diferida = true`; nunca puede ser futura ni anterior al último evento de la unidad.

## Seguridad

- Contraseñas con bcrypt costo 12; política: mínimo 10 caracteres, mayúscula, minúscula y número, sin nombre ni correo, rechazo de las 1.000 contraseñas más comunes (lista incluida en el repo).
- Contraseña temporal de un uso válida 48 h y cambio obligatorio en el primer ingreso.
- JWT firmado (HS256, clave en `.env`) con vencimiento de 8 h; cierre por 30 minutos de inactividad controlado en el servidor con la marca de última actividad.
- Bloqueo de 15 minutos tras 5 intentos fallidos; mensaje único "Usuario o contraseña incorrectos" con el número de intento.
- Control de rol en cada endpoint con una dependencia de FastAPI; la interfaz oculta opciones, pero el control real está en el backend.
- Auditoría de ingresos, intentos fallidos y operaciones con usuario, fecha, hora e IP.
- Usuario técnico para n8n con API key por cabecera, limitado a la ruta de ingesta.
- CORS cerrado, cabeceras de seguridad en Nginx, sin datos personales en URLs ni en logs.

## Datos de esta etapa

- **DMS simulado:** empleados con legajo, nombre, correo `@demo.local`, sucursal, rol y activo; incluir uno dado de baja. Unidades con VIN, patente, modelo y sucursal. Fallar a pedido (`?fallar=1`) para probar HU-15 criterio 3. Respaldo `datos_demo/dms_respaldo.csv` leído por `DMSDesdeCSV`.
- **Semilla inicial:** 4 sedes, 15 unidades Ford del mercado argentino (Ranger, Territory, Maverick, Bronco Sport, Kuga Hybrid, Everest, Transit) repartidas entre los circuitos COMERCIAL y POSVENTA, y usuarios de los seis perfiles de la Tabla 30 con contraseñas de demo documentadas en el README. Todo ficticio (Ley 25.326). Los eventos de la semilla se generan a través del motor de estados, nunca con inserts directos. Las etapas siguientes amplían esta semilla.

## Usuarios de prueba y entorno de demostración

Las credenciales de prueba van a quedar a la vista en el README y en el material público de Google Drive, así que
tienen que ser inofensivas fuera de la demo:

1. **Solo de demo y reconocibles como tales.** Correos `@demo.local` y contraseñas que no se parezcan a ninguna real,
   por ejemplo `Demo-Gerencia-2026`. Que cumplan igual la política de contraseñas de la sección Seguridad.
2. **La semilla no corre en producción.** Variable `ENTORNO` en `.env` con valores `demo` o `produccion`. La semilla
   de usuarios y datos de prueba se ejecuta solo si `ENTORNO=demo`; con `produccion`, `make seed` se niega a correr
   con un mensaje claro y las cuentas se crean solo desde el DMS con contraseña temporal, como indica el TFG. Agregá
   una prueba que lo verifique.
3. **Contraseñas en variables, no en el código.** La semilla lee las contraseñas de demo desde `.env`
   (`DEMO_CLAVE_GERENCIA`, `DEMO_CLAVE_ADMIN`, etc.). En `.env.example` van con los valores de demo; el `.env` real
   queda fuera del repositorio y del paquete.
4. **Excepción documentada.** Marcá las cuentas de demo con `es_demo = true` para que no exijan cambiar la contraseña
   en el primer ingreso, así el guion no se corta. El resto de la política (bloqueo por intentos, vencimiento del
   token, inactividad, auditoría) se aplica igual. Registrá la excepción en `docs/decisiones.md`: vale solo para
   `ENTORNO=demo` y no existe en producción. Si `ENTORNO=produccion`, una cuenta con `es_demo = true` no puede
   ingresar.

## Pantallas de esta etapa

Streamlit con navegación multipágina y menú lateral según el rol. Cada pantalla replica su imagen de referencia en contenido, disposición y estilo. El cliente de la API vive en `frontend/cliente_api.py`, maneja el token en `st.session_state` y redirige al ingreso si la sesión vence.

| Pantalla | Imagen | HU | Rol principal | Navegación |
| --- | --- | --- | --- | --- |
| P1 Inicio de sesión | `P1_inicio_sesion.png` | HU-01 | todos | → P2 (asesor → P7) |
| P3 Ficha e historial | `P3_ficha_historial.png` | HU-07, HU-11 | todos con permiso | botones según estado → P4, P7, P10, service |
| P4 Asignación | `P4_asignacion.png` | HU-03 | Resp. Marketing y Ventas | al confirmar → P3 |
| P8 Alta de unidad | `P8_alta_unidad.png` | HU-02 | responsables | al confirmar → P3 |

Abrí cada imagen antes de programar su pantalla; replicá su contenido, disposición y estilo. Rutas relativas a `docs_referencia/`.

**P1. Inicio de sesión**

![P1. Inicio de sesión](referencia_pantallas/P1_inicio_sesion.png)

**P3. Ficha e historial de la unidad**

![P3. Ficha e historial de la unidad](referencia_pantallas/P3_ficha_historial.png)

**P4. Asignación de unidad**

![P4. Asignación de unidad](referencia_pantallas/P4_asignacion.png)

**P8. Alta de unidad demo**

![P8. Alta de unidad demo](referencia_pantallas/P8_alta_unidad.png)

**Estilo común** (tomado de las referencias): menú lateral gris claro (`#F0F2F6`) con "Parque Demo" y "Trazabilidad de unidades demo"; títulos azul marino (`#1F3864`); contenido en tarjetas blancas con borde `#DDE1E7` y radio 10 px; chips de estado (DISPONIBLE verde, ASIGNADA azul, EN USO ámbar, EN PRÉSTAMO violeta, EN SERVICE gris, EN VENTA rojo, BAJA oscuro); botón primario azul marino, secundario con borde gris y destructivo con borde y texto rojo; alertas con barra lateral roja, ámbar o azul. Tema en `.streamlit/config.toml` (`[theme]`) y detalles en `estilos.css`, inyectado una vez. Ocultá el menú, el pie y la barra de despliegue de Streamlit. Sin logos ni colores de Ford.

En P3, por ahora, mostrá los datos actuales, la línea de tiempo y los botones de asignación y service; el mapa y los
botones de uso, préstamo y pase a venta se completan en las etapas siguientes.

Si se cuenta con Figma conectado, crear primero el sistema de diseño y las pantallas en un archivo "Unidades Demo — UI" a partir de las referencias, con el prototipo navegable, y exportar los frames a `docs/diseno/`. Si no, las imágenes de referencia son la fuente del diseño.

## Historias de usuario de esta etapa

Cada criterio de aceptación se implementa y tiene al menos una prueba.

### HU-15. Sincronización de empleados y unidades con el DMS simulado

Como responsable de Sistemas quiero que los empleados y las unidades se tomen del DMS para que los responsables registrados coincidan con la estructura real de la concesionaria.

1. Dada la API simulada del DMS disponible, cuando se ejecuta la sincronización programada, entonces se crean o actualizan los empleados con legajo, sucursal y rol.
2. Dado un empleado dado de baja en el DMS, cuando se sincroniza, entonces su usuario queda inactivo sin borrar su historial.
3. Dado un error de comunicación con el DMS, cuando falla la sincronización, entonces se registra el error y se reintenta en el siguiente ciclo.

### HU-01. Inicio de sesión según rol

Como usuario de la concesionaria quiero ingresar con mi correo corporativo y contraseña para acceder solo a las funciones que corresponden a mi rol.

1. Dado un usuario activo, cuando ingresa correo y contraseña correctos, entonces el sistema muestra el menú correspondiente a su rol.
2. Dado un correo o contraseña incorrectos, cuando se intenta ingresar, entonces el sistema informa el error sin indicar cuál de los dos datos falló.
3. Dados cinco intentos fallidos consecutivos, cuando se intenta un sexto ingreso, entonces la cuenta queda bloqueada quince minutos.
4. Dado un usuario dado de baja en el DMS, cuando intenta ingresar, entonces el acceso es rechazado.

### HU-02. Alta de unidad demo

Como responsable de Marketing y Ventas o de Posventa quiero registrar una nueva unidad demo con sus datos identificatorios para que comience su historial dentro del sistema.

1. Dado un VIN de 17 caracteres y una patente que no existen en el sistema, cuando se confirma el alta, entonces la unidad queda en estado DISPONIBLE y se registra el evento ALTA.
2. Dado un VIN o una patente ya registrados, cuando se intenta el alta, entonces el sistema lo impide e informa la unidad existente.
3. Dado un campo obligatorio vacío (circuito, sucursal, kilometraje inicial), cuando se confirma, entonces el sistema indica los campos faltantes.
4. Dada una unidad dada de alta, cuando se calcula su fecha límite de rotación, entonces se toma el plazo configurado según la política de la marca.

### HU-03. Asignación de unidad a sucursal y responsable

Como responsable de Marketing y Ventas quiero asignar una unidad disponible a una sucursal y a un asesor responsable para dejar registrado quién responde por ella.

1. Dada una unidad en estado DISPONIBLE, cuando se confirma la asignación, entonces pasa a ASIGNADA y se registra el evento con sucursal, responsable y fecha.
2. Dada una unidad en préstamo, en service o en venta, cuando se intenta asignarla, entonces el sistema no lo permite e indica el estado actual.
3. Dado un responsable inactivo o de otra sucursal, cuando se lo selecciona, entonces el sistema advierte la inconsistencia y no confirma la operación.
4. Dada una reasignación, cuando se confirma, entonces se cierra la asignación anterior con fecha y hora y se abre la nueva.
5. Dada una unidad ASIGNADA, cuando se registra su liberación o su rotación, entonces se cierra la asignación vigente con fecha y hora y la unidad vuelve a DISPONIBLE.

### HU-07. Consulta de ficha e historial de la unidad

Como usuario autorizado quiero consultar la ficha de una unidad con su estado actual y su historial de eventos para conocer su trayectoria completa.

1. Dada una unidad existente, cuando se abre su ficha, entonces se muestran estado, responsable actual, kilometraje, próximo service y límite de rotación.
2. Dado el historial, cuando se consulta, entonces los eventos aparecen en orden cronológico inverso con fecha, hora, usuario y origen.
3. Dado cualquier evento registrado, cuando alguien intenta modificarlo o eliminarlo, entonces el sistema no lo permite.
4. Dada una fecha y hora, cuando se consulta el responsable vigente en ese momento, entonces el sistema lo devuelve a partir de los eventos.
5. Dada una unidad DISPONIBLE, cuando desde la ficha se registra su ingreso al taller, entonces pasa a EN_SERVICE, y cuando se registra el fin del service vuelve a DISPONIBLE con el kilometraje actualizado.

Agregá a `docs/especificacion.md` el modelo de datos, el motor de estados, la función de responsable vigente, la tabla
completa de la API y las reglas de seguridad de este prompt.

## Objetivo y cierre de esta etapa

**Etapa 1. Núcleo de trazabilidad (TT-01, TT-02, HU-15, HU-01, HU-02, HU-03, HU-07)**
- DMS simulado, sincronización programada y manual, adaptador CSV.
- Identidad completa con las reglas de seguridad; auditoría.
- Tablas del núcleo, trigger y permisos del historial, motor de estados, `responsable_vigente`.
- Endpoints y pantallas P1, P3, P4 y P8.
- Cierre: prueba de cada transición válida e inválida de la tabla de transiciones, del trigger (UPDATE y DELETE fallan) y de los bordes de `responsable_vigente`. Commit: `etapa 1: núcleo de trazabilidad`.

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
