# Decisiones de diseño

Registro de diferencias entre el prompt de cada etapa, el TFG y lo implementado.
Cuando algo contradice al TFG, gana el TFG y la diferencia queda anotada acá.

## Etapa 1 — núcleo de trazabilidad

### Origen de los eventos: solo WEB, N8N, TRACCAR y DMS

El diccionario de datos del TFG (`evento_unidad.origen`) define exactamente esos cuatro
valores. El código de la etapa 0 usaba un valor propio `API` para las operaciones
registradas desde la interfaz/API; se eliminó del enum `Origen` y se reemplazó por `WEB`
en servicios, rutas, semilla y pruebas. Una prueba (`test_origen_solo_valores_del_tfg`)
fija el enum en esos cuatro valores.

### Plazos de rotación: 6 meses (COMERCIAL) y 12 meses (POSVENTA)

El TFG indica rotación de entre seis meses y un año según la política de la marca. La
semilla de la etapa 0 cargaba 24 y 18 meses, fuera de ese rango. Se fijó
`plazo_rotacion_meses` en 6 (COMERCIAL) y 12 (POSVENTA) en la semilla, en las pruebas y
en los valores por defecto de `unidades.service.fecha_limite_rotacion`.

### Tipos de evento agregados al diccionario de datos

`REASIGNACION`, `LIBERACION`, `INGRESO_SERVICE` y `FIN_SERVICE` no figuran en el
diccionario de datos del TFG pero los requieren HU-03 y HU-07; se agregan al enum
`TipoEvento` y a la tabla de transiciones del motor de estados.

### Permisos del rol de aplicación sobre el historial (capa 2 de inmutabilidad)

Los privilegios por defecto que `scripts/init_db_roles.sh` otorga a `demo_app` incluyen
`UPDATE` y `DELETE` sobre todas las tablas futuras. La migración `0002_permisos_historial`
los revoca sobre `evento_unidad` (queda solo `SELECT, INSERT`) y otorga `USAGE, SELECT`
sobre todas las secuencias del esquema, sin las cuales los inserts del rol de aplicación
en tablas con columnas seriales fallarían. El entorno de pruebas replica el mismo orden
que producción: privilegios por defecto antes de migrar, `REVOKE` en la migración.

### Credenciales del rol de aplicación desde `.env`

El init de roles de la etapa 0 dejaba la clave de `demo_app` hardcodeada en el SQL y no
coincidía con `DEMO_DB_APP_PASSWORD` de `.env` (la API no podía autenticar). Se reemplazó
`init_db_roles.sql` por `init_db_roles.sh`, que lee `DEMO_DB_APP_USER` y
`DEMO_DB_APP_PASSWORD` del entorno del servicio `db`. Los volúmenes ya inicializados se
alinean con `ALTER ROLE` desde el entorno de pruebas.

### ENTORNO con valor por defecto `produccion`

El prompt pide la variable `ENTORNO` (`demo` o `produccion`) para que la semilla y las
cuentas de demo solo funcionen en la demostracion. Si `.env` no la define, `core/config.py`
asume `produccion`: una instalacion sin configurar nunca expone las cuentas con
credenciales publicas. `.env.example` trae `ENTORNO=demo`, asi que `make demo` no cambia.
Con `produccion`, `scripts/seed.py` termina con un mensaje y sin tocar la base.

### Cuentas `es_demo`: excepcion al cambio de clave del primer ingreso

Columna `usuario.es_demo` (migracion `0003_usuario_es_demo`). Las cuentas de la semilla
quedan con `es_demo = true` y `debe_cambiar_clave = false` para que el guion de la demo no
se corte; las cuentas creadas antes de esta columna se marcan al volver a correr la semilla.
El resto de la politica (bloqueo por intentos, vencimiento del token, inactividad,
auditoria) se aplica igual. La excepcion vale solo con `ENTORNO=demo`: con `produccion`
una cuenta `es_demo` no puede ingresar y recibe el mismo mensaje generico que una cuenta
inactiva. Una clave temporal emitida por recuperacion sigue exigiendo el cambio.

### Claves de demo en `DEMO_CLAVE_*` con los valores del README

El prompt nombra las variables `DEMO_CLAVE_*` y da como ejemplo `Demo-Gerencia-2026`. Se
adopto el nombre de las variables pero se mantuvieron las claves ya documentadas en el
README (`DemoMkt2026!`, etc.), que cumplen la politica. Si una variable falta, la semilla
usa la clave del README.

### Lista de contraseñas comunes

`backend/datos/contrasenas_comunes.txt` contiene las primeras 1.000 lineas de
`Passwords/Common-Credentials/10k-most-common.txt` de SecLists (danielmiessler/SecLists).
Ninguna llega a 10 caracteres, por lo que la regla de longitud minima ya las rechaza; la
lista se mantiene porque la exige la politica y cubre cambios futuros del minimo.

### "DemoTrak" sin marca

La demo no muestra logos de la marca ni de la concesionaria, como las referencias: el paquete
no debe contener nombres reales de la empresa. La identidad es el texto "DemoTrak" y el
favicon, una "D" neutra con los colores de las referencias.

### Pantallas P3, P4 y P8: diferencias con las referencias

- **Menu lateral:** muestra solo las opciones construidas, habilitadas por `menu_permitido`
  de `/yo`. Tablero, Uso comercial, Prestamos, Infracciones, Alertas y Reportes se agregan
  en sus etapas. Se sumo "Altas" al menu de Resp. Posventa, que HU-02 habilita y faltaba.
- **Asesor:** el prompt lo envia a P7, que corresponde a la etapa 2; hasta entonces entra a P3.
- **P3:** sin mapa de Traccar (etapa 4).
- **P4:** sin la regla de infracciones pendientes (etapa 3). "Desde" es informativo: la
  asignacion se registra en el momento de confirmar. El motivo se guarda en
  `evento_unidad.datos`, sin columna nueva; la lista de motivos es propia, porque la
  referencia solo muestra un ejemplo.
- **P8:** sin dispositivo Traccar (etapa 4) ni busqueda en el DMS: el DMS simulado no publica
  unidades, y agregarlas haria que la sincronizacion les de el alta sola, sin pasar por esta
  pantalla. Modelo y version quedan en dos campos, como en `unidad_demo`. El circuito se
  deduce del rol, que solo puede dar de alta en el suyo.

Rutas de lectura agregadas para estas pantallas, no listadas en el prompt: `GET /unidades`,
`/unidades/recientes`, `/unidades/limite-rotacion`, `/unidades/{id}/asignaciones`,
`/sucursales` y `/responsables`.

### Stack y estructura: diferencias con el prompt de la etapa 0

- **JWT con PyJWT** en lugar de `python-jose`.
- **Sincronizacion programada con una tarea `asyncio`** en `main.py` en lugar de APScheduler,
  por ser la unica tarea programada de esta etapa.
- **Rutas en `app/rutas_*.py`** y esquemas en `esquemas.py`, en lugar de `router.py` y
  `schemas.py` por modulo. Los adaptadores del DMS estan en `sincronizacion/dms.py`, sin
  carpeta `integraciones/`.
- **Puerto 80 publicado en Nginx**, ademas del 443, para redirigir a HTTPS.
- **ruff y mypy** todavia no estan configurados, aunque el prompt los pide en la etapa 0.

### Objetivos del Makefile de etapas siguientes

`actas`, `gps`, `capturas` y `paquete` existen porque los pide el prompt, pero sus scripts
llegan en etapas posteriores: mientras tanto avisan y terminan sin error.

### Recarga en modo desarrollo

Streamlit solo invalida su cache de paginas y modulos si hay una sesion conectada al guardar.
Con `RECARGA_DESARROLLO` (solo en `docker-compose.dev.yml`) `frontend/app.py` la limpia en cada
ejecucion usando `Runtime.instance()._script_cache`, una API privada de Streamlit 1.38 que
hay que revisar si se actualiza la version.

### Imagen de n8n 1.53.2

La etiqueta `1.53.4` del prompt de versiones no existe en Docker Hub y hacia fallar la
instalacion limpia. Se usa `1.53.2`, la ultima publicada de esa version menor.

## Etapa 2 — operación diaria

### Alerta `DEVOLUCION_CON_DANOS`

HU-06 pide una alerta por devolucion con danos, pero la Tabla 29 del TFG no tiene ese tipo.
Se agrega al diccionario. La alerta se guarda en `alerta` con referencia a la unidad; su
pantalla (P9) llega en la etapa 4. Los danos no tienen columna propia en `prestamo`: quedan
en `estado_devolucion`, en la alerta y en los datos del evento.

### Prospecto del test drive: nombre y telefono

La Tabla 26 vincula el test drive a un cliente y P7 muestra un solo dato de contacto. La
migracion `0004` vuelve opcional `cliente.documento` y P7 pide nombre y telefono, en dos
campos para validar cada uno. Cada test drive crea un cliente: sin documento no hay con que
reconocer a un prospecto que vuelve. En el prestamo, en cambio, el cliente se identifica
por documento y se reutiliza.

### Control previo

Los cuatro items de P5 se guardan en `prestamo.control_previo` (JSONB, como pide el prompt) y
las observaciones en `estado_entrega`, el campo de la Tabla 27.

### Service vencido segun el km mayor

HU-05.2 bloquea por kilometraje. Se compara el proximo service con el mayor entre el km actual
y el declarado en la entrega. Una unidad sin proximo service cargado no se considera vencida.

### Bloqueo de la unidad antes de validar

`transicionar` usaba el estado leido antes de esperar el `FOR UPDATE`: con dos pedidos
simultaneos, el segundo podia aplicar una transicion invalida. Ahora refresca la fila, y las
operaciones toman el bloqueo con `obtener_unidad_bloqueada` antes de evaluar precondiciones.
Corrige tambien las operaciones de la etapa 1.

### Asesores por sucursal

Se suman dos asesores ficticios (Casa Central y Saenz Pena) al DMS simulado, la semilla y el
CSV, para que la historia de la semilla no quede toda en Formosa. La Division Usados sigue sin
asesor y su unidad comercial (AI009JK) queda DISPONIBLE.

### Semilla: historia solo en unidades sin movimientos

La historia de 30 dias usa fechas pasadas y el motor rechaza eventos anteriores al ultimo de
cada unidad, por lo que la semilla saltea las unidades con movimientos. Para verla completa
hay que partir de una base nueva. La fecha prevista del prestamo demorado queda 2 dias antes
de la ejecucion de la semilla.

### Asesor: entra a P7

El arreglo provisional de la etapa 1 (entrar a P3) se retira: P7 ya existe.

### Revision con Qwen

El codigo de esta etapa se reviso con `qwen3.8-flash`, enviando solo fragmentos de codigo y
reglas de negocio, sin credenciales ni datos del TFG. Se aplicaron la correccion del bloqueo
y la del service vencido. Se descartaron, entre otras, las validaciones de fecha diferida en
la pantalla: `st.time_input` no admite limites y la API ya rechaza esas fechas con un mensaje.

## Etapa 3 — circuito de infracciones

### Perfiles alineados con la Tabla 30 (correccion)

Hasta la etapa 2 el codigo tenia Tecnico de Taller y Resp. Division Usados, que el TFG no
define, y le faltaban Administracion y Gerencia. Esta decision corrige tambien una afirmacion
erronea de este documento ("no existe un perfil Gerencia"). La migracion `0005` deja inactivas
las cuentas con los perfiles quitados. Division Usados sigue existiendo como sucursal. Tambien
se aplica lo que la Tabla 30 dice sobre la consulta: el Asesor solo ve sus unidades y el
Resp. Posventa, las de su circuito.

### OCR y PDF en n8n, como dice el TFG

El prompt ubica el OCR en el backend y una ingesta multipart. El TFG dice que n8n guarda el PDF, lo
procesa con Tesseract y envia los datos a la API, y gana el TFG. El flujo guarda el adjunto en el
volumen `actas_pdf` (`/actas`), ejecuta `n8n/lector_actas.py` y envia a `POST /infracciones/ingesta`
los datos con el nombre del archivo. La API comparte el volumen solo para leer el PDF en P6 y borrar
el repetido. n8n usa una imagen propia (`n8n/Dockerfile`) con Tesseract, poppler y Python.

### Responsable del circuito cuando no hay responsable identificable

HU-10.4 habla del responsable de la sucursal, dato que el modelo no tiene. Se imputa al primer
usuario activo con el perfil del circuito: Resp. Marketing y Ventas (COMERCIAL) o Resp. Posventa
(POSVENTA), y se genera la alerta `SIN_RESPONSABLE`.

### Lectura del correo en n8n: se marca como leido al recibirlo

El prompt pide dejar el correo sin leer si la API falla despues de tres reintentos. El nodo IMAP
de n8n 1.53 marca el correo al leerlo y no hay un nodo para hacerlo despues, asi que ese caso no
se cumple: un acta que falle los tres intentos queda como ejecucion con error en n8n y hay que
reenviarla. Los reintentos si estan, y reenviar no duplica porque la ingesta es idempotente.

### Vista del acta como imagen

Streamlit 1.38 no trae visor de PDF. La API agrega `GET /infracciones/{id}/vista` con la primera
pagina en PNG, y P6 permite ademas descargar el PDF original.

### Corregir datos en la misma pantalla

La referencia tiene un boton "Corregir datos". Aca los campos ya se editan mientras el acta esta
pendiente, y al validarla quedan fijos. La validacion y la imputacion son dos pasos separados, como
en HU-09 y HU-10. El aviso de baja confianza marca el rotulo, sin el borde de color de la referencia.

### Revision con Qwen

Se reviso la imputacion y la ingesta con `qwen3.8-flash`. Se aplico el manejo de dos ingestas
simultaneas del mismo numero. La revision de las expresiones regulares fallo por error del servicio
y quedo sin hacer; esas expresiones se cubren con pruebas.

## Etapa 4 — ubicación, tablero y alertas

### Alertas por area

Las ve y las cierra el area que las resuelve: Marketing y Posventa, rotacion y service de su circuito;
Posventa, prestamos y danos; Administracion, actas, multas y sin responsable. Gerencia y el
Administrador del sistema ven todas sin cerrarlas, por la Tabla 30. Si el problema sigue, el control
siguiente vuelve a generar la alerta cerrada. Una alerta no se cierra sola al resolverse el problema.

### Multas pendientes

El indicador cuenta las actas sin validar, validadas e imputadas sin pagar. Un acta sin unidad (ilegible
o de otra patente) solo se cuenta sin filtros, y no para Resp. Posventa.

### APScheduler

Reemplaza a la tarea `asyncio` de la etapa 1, tambien para la sincronizacion con el DMS. El control corre
a las 07:00 (`HORA_CONTROL_ALERTAS`). Con `PLANIFICADOR_ACTIVO=false` no corre nada, como en las pruebas.
En una instalacion nueva no hay alertas de control hasta esa hora o hasta "Ejecutar control ahora".

### Mapa con fondo de internet

P3 usa `st.map`, cuyo fondo se descarga de internet; sin red se ve sin fondo, y la localidad, las
coordenadas y la fecha siguen en texto. Streamlit 1.38 no permite fijar su altura.

### Comparacion de la posicion con el acta (HU-10.2)

El acta no tiene un campo de localidad: se busca el nombre de la localidad de la demo mas cercana a la
posicion en `jurisdiccion`. Si el texto no nombra ninguna (por ejemplo, Vialidad Nacional), se informa
que no se puede comparar.

### Simulador en lugar de rastreadores

El TFG presupuesta rastreadores Teltonika FMC920; la demo usa `scripts/simular_gps.py` por OsmAnd, como
pide el prompt. La ficha consulta a Traccar al abrirse y la ultima posicion se guarda en `posicion_cache`.

### Evento POSICION en el historial

El TFG guarda la posicion informada en el mismo registro de eventos que el resto del historial, sin fijar la
frecuencia. Una tarea revisa las unidades cada 15 minutos y registra el evento solo si la posicion es nueva y la
unidad se movio al menos 500 m o pasaron 6 horas desde el ultimo evento; asi el historial, que no se puede borrar,
no se llena. Los valores son propios y configurables. El evento lleva la fecha del rastreador, no cuenta como carga
diferida y no impide cargar una operacion anterior a esa posicion.

### IP de origen en la auditoria

El TFG registra la IP de cada operacion. Nginx sobrescribe `X-Forwarded-For` con la IP real y Streamlit la reenvia
a la API, que descarta lo que no sea una IP. En modo desarrollo (`localhost:8501`) no hay Nginx, por lo que la
auditoria muestra la IP interna del contenedor web. Cerrar una alerta y ejecutar el control tambien se auditan.

### P10 y diferencias con las referencias

La lista de motivos de pase es propia. El kilometraje se muestra sin editar: lo actualiza el ultimo
movimiento. "Ir a infracciones" no aparece, porque Marketing no accede a las actas (Tabla 30). "Reportes"
del menu no tiene historia de usuario y no se construye. Marketing ve todo el tablero, incluido Posventa,
porque la Tabla 30 le da las fichas de todas las sucursales.

### Revision con Qwen

Qwen propuso casos limite, que se sumaron a las pruebas, y el borrador de `recorrido` del simulador,
completado aqui porque llego cortado. De sus revisiones se aplicaron el filtro de circuito en las alertas
de P2 y guardar el acta solo al ir a P6. El resto no aplicaba al codigo real.

## Correcciones de la revision contra el TFG

### Recuperacion de contraseña y clave temporal

Corrige lo anterior, que emitia una clave temporal que no llegaba a nadie y dejaba la cuenta sin acceso.
Como pide el TFG: enlace de un solo uso que vence a los 30 minutos; al restablecer se cierran todas las
sesiones (`version_sesion` en el usuario y en el token). Las cuentas nuevas del DMS reciben una clave
temporal de 48 horas por correo. Si ese envio falla, la persona puede pedir el enlace. El correo llega a
GreenMail, sin casillas reales, y se lee con `make correo PARA=...`. Las cuentas `es_demo` tambien pueden
recuperar la clave, y entonces deja de coincidir con la del README.

Agregados que el TFG no pide: un limite de 3 enlaces por cuenta por hora, sin IP ni espera creciente; pedir
un enlace anula el anterior; el enlace entra por la raiz con `?restablecer=`, y el codigo se quita de la
barra de direcciones al llegar. La renovacion cada 180 dias usa `clave_cambiada_en` (ver "Ajustes al TFG
final"). El bloqueo de la cuenta se levanta al restablecer, porque el enlace prueba el acceso al correo.

Con Qwen se coincidio en la tabla con hash, la version de sesion y la respuesta generica. No se aplico su
valor secreto adicional para el hash, porque el codigo ya es aleatorio y largo, ni el enlace para cuentas
nuevas en produccion, porque el TFG pide clave temporal.

## Etapa 5: empaquetado y documentacion

### Puesta en marcha en Windows

El prompt pide que la demo funcione con Docker Desktop en Windows, donde no suele haber `make`.
`scripts/demo.ps1` hace lo mismo que `make demo` y genera el certificado con el openssl de la imagen de la
base, sin instalar nada mas. El Makefile desactiva la conversion de rutas de Git Bash, que rompia los
scripts de `/srv/scripts`. Una copia de la demo usa el `COMPOSE_PROJECT_NAME` de `.env` y comparte la base
con otra del mismo nombre, por lo que para probarla aparte hay que cambiarlo.

### Recorrido del guion

Para que el guion se pueda hacer en vivo, el acta del ultimo test drive toma su numero del uso, asi cada test drive
genera un acta nueva, y su lugar de la posicion de la unidad, asi el GPS puede confirmar al responsable. Por eso el
guion envia las posiciones antes que las actas. Sin una posicion cercana, el acta indica Resistencia. El reenvio
vuelve a leer todas las actas: las repetidas no se duplican y la ilegible suma una fila.

La semilla ejecuta el primer control, porque las alertas de gestion no aparecerian hasta las 07:00 del dia siguiente.
El guion presta AN014OP porque AK011LM ya tiene abierta una alerta de danos de la semilla: una alerta abierta del
mismo tipo y unidad no se duplica y conserva su fecha. En los danos, el texto nuevo se agrega al anterior hasta el
limite de 200 caracteres del mensaje, porque cada devolucion es un hecho distinto; el detalle completo queda en el
prestamo.

### Paleta y modo oscuro

A pedido de la autora, la paleta deja el azul marino de las referencias por celestes y azules mas vivos, al estilo de
Figma: es la unica diferencia de color buscada con las referencias, que siguen rigiendo el contenido y la disposicion.
Se agrega un selector claro/oscuro, que no esta en el TFG. La eleccion se guarda en `usuario.tema`, sin auditar porque no
es una operacion de negocio. Al ingresar vale el modo que muestra la pantalla, que se guarda para el usuario: asi se
entra con lo que se ve. Esa pantalla abre con el ultimo modo usado en el navegador, en la cookie `tema`, que no tiene
datos personales; en un navegador nuevo abre en claro. El modo oscuro usa grises. El fondo
del mapa lo da Mapbox y queda claro en los dos modos. Los colores se definen como variables en `TEMAS` (`ui.py`).

### Ajustes al TFG final

A pedido de la autora, la demo se ajusto a lo que afirma el TFG entregado, en lugar de dejar diferencias anotadas:

- **Claves (Seguridad, punto 3):** la clave vence a los 180 dias del ultimo cambio o del alta, y al ingresar se pide
  cambiarla como en el primer ingreso. No se puede elegir ninguna de las tres anteriores: la vigente y las dos guardadas en
  `clave_anterior` (solo hashes). Las cuentas `es_demo` no vencen, por la misma razon que no cambian la clave al primer
  ingreso.
- **Aviso de bloqueo (punto 5):** al quinto intento fallido, ademas del bloqueo de 15 minutos, llega un correo a
  `sistemas@demo.local` con la cuenta y la IP. Se envia en un hilo para no demorar la respuesta.
- **Administrador del sistema (Tabla 30 y punto 7):** P12 reune parametros (con rango y auditoria), roles, desbloqueo,
  restablecimiento forzado, respaldos y auditoria. Un rol asignado queda fijado (`usuario.rol_fijado`) y el DMS ya no lo
  cambia; asignarlo cierra las sesiones abiertas. El administrador no cambia su propio rol. El restablecimiento forzado
  anula la clave (no se puede volver a usar), cierra las sesiones y envia el enlace de 30 minutos. Los parametros que
  existen en la tabla pero no usa el sistema (`duracion_token_horas`, `intentos_maximos`) no se muestran: rigen los del
  `.env`.
- **Respaldo:** el contenedor `respaldo` hace a las 23:30 la copia diaria de la Tabla 31: `pg_dump` y los PDF nuevos, en
  un `.tar.gz`, siete copias, aviso por correo a Sistemas y `ultimo.json` para P12. Al arrancar hace una si no hay copia
  del dia, y `make respaldo` o el paso final de `demo.ps1` hace otra con los datos de la semilla. La copia semanal de la
  maquina virtual, la copia cifrada en la Division Usados y la restauracion trimestral son del entorno real.
- **Service:** como la Tabla 30, solo Posventa registra el ingreso y la salida de service. Para que las unidades comerciales
  no queden sin quien las lleve, Posventa las ve en P3, en "Service de unidades del circuito comercial", solo si estan
  disponibles o en service (`/unidades/para-service`); el resto del circuito comercial sigue fuera de su vista.
- **Alertas en P2:** el TFG dice que el tablero muestra las alertas: P2 vuelve a listar las cinco mas graves, con los
  filtros de sucursal y circuito, y un boton a P9 con el total. La burbuja y los avisos siguen.
- **P4:** las reglas controladas y las asignaciones anteriores van a la derecha, como describe la Figura 9.
- **Diccionario de datos (Tablas 23 y 25):** `patente` 9, `version` 60 y `circuito` 10, y la asignacion guarda su
  `motivo` (200), copiado tambien de las asignaciones existentes. No se cambiaron, por el riesgo a esta altura: los nombres
  de las claves primarias (`id` en lugar de `id_unidad` o `id_asignacion`), `id_sucursal` como codigo de texto, y
  `fecha_alta` y `fecha_limite_rotacion` con hora. Esas filas del TFG se ajustan al software.

### Burbuja y avisos de alertas

A pedido de la autora, el menu muestra una burbuja con las alertas abiertas de cada area y, al ingresar o al aparecer una
nueva, avisos emergentes: hasta 3, las mas graves primero, y un resumen del resto. P2 lista las mas graves (ver arriba).
Las alertas se consultan al dibujar cada pantalla: una alerta nueva se avisa en la siguiente accion, no al instante.

### Diferencias finales de P1 a P12 con las referencias

Comparadas las capturas con `referencia_pantallas/`, quedan estas diferencias a proposito. Las anteriores de estas notas
que anunciaban un agregado en una etapa siguiente se resolvieron como dice aqui.

- **Todas:** paleta propia (ver arriba), selector de modo, y el usuario y "Cerrar sesion" van a continuacion del menu, no
  al pie: Streamlit no permite fijarlos abajo sin alterar la barra lateral. "Reportes" no se construye: no tiene historia.
- **P1:** suma la recuperacion de contraseña y el aviso de datos ficticios.
- **P2 y P9:** el Administrador del sistema ve "Ejecutar control ahora" en la cabecera. P2 muestra tambien en service y en
  venta, y de las alertas solo las cinco mas graves, con un boton a P9.
- **P12:** no tiene referencia: es la pantalla del Administrador del sistema que pide la Tabla 30.
- **P3:** el historial y los botones responden al estado real de la unidad; el mapa usa el fondo de Mapbox.
- **P5:** la fecha es la del momento, salvo que se elija "Registrar con otra fecha y hora", y se agregan el nombre de un
  cliente nuevo y la pestaña de prestamos activos.
- **P6:** suma la bandeja de actas arriba. Muestra los datos a validar y, una vez confirmados, el responsable sugerido: no
  ambas cosas a la vez como la referencia.
- **P7:** se sale con la fecha del momento, salvo carga diferida, y cliente y telefono van en dos campos.
- **P8:** sin busqueda en el DMS ni dispositivo Traccar: las unidades del DMS entran por la sincronizacion y el dispositivo
  lo asigna `scripts/simular_gps.py`. Una unidad cargada a mano no tiene posicion hasta tener dispositivo.
- **P10:** el estado de las actas va en texto, sin chip.

### Error transitorio en la ingesta (resuelto)

En una corrida, una ingesta simultanea de actas devolvio 500 (`cannot adapt type 'date'`, de psycopg 3.2.1) y el acta
entro poco despues. La causa es una carrera de psycopg: `date` y `datetime` se registran por nombre y, la primera vez
que se usan, el nombre se reemplaza por la clase; si dos hilos lo hacen a la vez, uno no encuentra el adaptador. Se
corrigio en psycopg 3.3.2 (ticket #1230). Un primer intento de reproducirlo, solo con consultas de lectura, no fallo
porque no enviaba fechas. Con procesos nuevos de 8 hilos que envian una fecha a la vez y cambio de hilo forzado,
3.2.1 fallo en 2 de 300 procesos con el mismo mensaje y 3.3.9 en 0 de 600. Se fijo psycopg 3.3.9 y
`test_psycopg_sin_la_carrera_de_adaptadores` impide volver a una version afectada. El reintento de n8n (3 veces, cada 5
segundos) y la ingesta sin duplicar numeros se mantienen.
