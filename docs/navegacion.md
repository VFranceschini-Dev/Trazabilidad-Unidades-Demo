# Navegación de la demo

Cada sección indica qué roles usan la pantalla, qué historias cubre, qué se puede hacer y a qué pantallas lleva. Las
capturas están en modo claro; las de modo oscuro, en `capturas/oscuro/`. El recorrido completo está en `guion_demo.md`.

El ingreso lleva al asesor comercial a P7 y a los demás roles a P2. El menú lateral muestra a cada rol solo las pantallas
que puede usar, con **Modo oscuro** y **Cerrar sesión**. La API aplica los mismos permisos.

| Pantalla | Admin. del sistema | Marketing y Ventas | Asesor | Posventa | Administración | Gerencia |
| --- | --- | --- | --- | --- | --- | --- |
| P2 Tablero | Sí | Sí | | Sí | Sí | Sí |
| P3 Ficha | Sí | Sí | Sí | Sí | Sí | Sí |
| P4 Asignación | | Sí | | | | |
| P5 Préstamo | | | | Sí | | |
| P6 Actas | | | | | Sí | |
| P7 Registro de uso | | | Sí | | | |
| P8 Alta | | Sí | | Sí | | |
| P9 Alertas | Sí | Sí | | Sí | Sí | Sí |
| P10 Pase a venta | | Sí | | | | |
| P11 Restablecer contraseña | Sí | Sí | Sí | Sí | Sí | Sí |
| P12 Administración | Sí | | | | | |

La sincronización con el DMS (HU-15) corre en segundo plano y no tiene pantalla.

## P1 · Inicio de sesión

![P1](capturas/claro/P1_inicio_sesion.png)

- **Rol:** todos, antes de ingresar.
- **Historias:** HU-01.
- **Acciones:** ingresar, elegir el modo claro u oscuro y pedir un enlace para recuperar la contraseña.
- **Lleva a:** P7 (asesor), P2 (demás roles) o el cambio de contraseña si es obligatorio. El enlace del correo abre
  la pantalla para restablecerla.

## P2 · Tablero

![P2](capturas/claro/P2_tablero.png)

- **Rol:** Administrador del sistema, Marketing y Ventas, Posventa, Administración y Gerencia.
- **Historias:** HU-12 y HU-13.
- **Acciones:** filtrar por sucursal y circuito, ver indicadores, unidades con su responsable y las cinco alertas abiertas
  más graves, y abrir una ficha. El Administrador del sistema también puede ejecutar el control de alertas. Al ingresar
  aparecen los avisos de alertas.
- **Lleva a:** P3; a P9, con el botón de las alertas o desde **Alertas** en el menú, con una burbuja que indica cuántas hay
  abiertas.

## P3 · Ficha e historial de la unidad

![P3](capturas/claro/P3_ficha_historial.png)

- **Rol:** todos los roles con sesión. El asesor ve solo sus unidades asignadas, y Posventa, solo las de su circuito.
- **Historias:** HU-07 y HU-11.
- **Acciones:** buscar por patente o VIN, y consultar datos, responsable, historial y ubicación. Según el rol y el estado
  de la unidad: asignar, reasignar, liberar, pasar a venta, registrar baja, registrar salida o regreso, prestar, registrar
  devolución, e ingresar a service o cerrarlo (solo Posventa, que también lo registra para las unidades comerciales en
  "Service de unidades del circuito comercial").
- **Lleva a:** P4 (asignar o reasignar), P5 (prestar o devolver), P7 (salida o regreso) y P10 (pase a venta o baja).

## P4 · Asignación

![P4](capturas/claro/P4_asignacion.png)

- **Rol:** Responsable de Marketing y Ventas.
- **Historias:** HU-03.
- **Acciones:** elegir unidad, sucursal, responsable y motivo; ver las reglas verificadas y las asignaciones anteriores;
  confirmar o cancelar.
- **Lleva a:** P3, al confirmar o cancelar.

## P5 · Préstamo por garantía

![P5](capturas/claro/P5_prestamo_garantia.png)

- **Rol:** Responsable de Posventa.
- **Historias:** HU-05 y HU-06.
- **Acciones:** registrar una entrega con su control previo, registrar una devolución, con o sin daños, y consultar los
  préstamos activos.
- **Lleva a:** P3, al cancelar una entrega. Una devolución con daños genera una alerta en P9.

## P6 · Validación de actas

![P6](capturas/claro/P6_validacion_acta.png)

- **Rol:** Administración.
- **Historias:** HU-08, HU-09 y HU-10.
- **Acciones:** filtrar la bandeja por estado, ver y descargar el PDF, corregir y confirmar los datos, rechazar un acta,
  confirmar e imputar al responsable sugerido y registrar el pago.
- **Lleva a:** se resuelve en la misma pantalla. Al imputar, la infracción aparece en el historial de P3.

## P7 · Registro de uso

![P7](capturas/claro/P7_registro_uso_movil.png)

- **Rol:** Asesor comercial. Pensada para el celular.
- **Historias:** HU-04.
- **Acciones:** elegir una unidad asignada, registrar la salida con su tipo de uso y registrar el regreso con el
  kilometraje. Admite carga diferida.
- **Lleva a:** se resuelve en la misma pantalla; desde el menú, a P3.

## P8 · Alta de unidad

![P8](capturas/claro/P8_alta_unidad.png)

- **Rol:** Responsable de Marketing y Ventas (circuito comercial) y Responsable de Posventa (circuito posventa).
- **Historias:** HU-02.
- **Acciones:** cargar los datos de la unidad, ver los controles en vivo y las altas recientes, y confirmar o cancelar.
  Admite carga diferida.
- **Lleva a:** P3, al confirmar o cancelar.

## P9 · Alertas

![P9](capturas/claro/P9_alertas.png)

- **Rol:** Administrador del sistema, Marketing y Ventas, Posventa, Administración y Gerencia. Cada área cierra las suyas;
  Gerencia y el Administrador del sistema las ven todas sin cerrarlas.
- **Historias:** HU-13.
- **Acciones:** filtrar por tipo y sucursal, cerrar una alerta indicando la acción realizada y ver las cerradas. El
  Administrador del sistema también puede ejecutar el control.
- **Lleva a:** P3 (ver ficha), P5 (ver préstamos, Posventa) y P6 (ver acta, Administración).

## P10 · Pase a venta y baja

![P10](capturas/claro/P10_pase_venta_baja.png)

- **Rol:** Responsable de Marketing y Ventas.
- **Historias:** HU-14.
- **Acciones:** elegir la unidad, ver los controles previos y las actas pendientes, confirmar el pase a venta y registrar
  la baja. El pase se bloquea con actas pendientes o con un uso, préstamo o service en curso.
- **Lleva a:** P3.

## P11 · Restablecer contraseña

![P11](capturas/claro/P11_restablecer_clave.png)

- **Rol:** cualquier usuario que pidió recuperar su contraseña desde P1. Es una pantalla pública: se abre con el enlace
  de un solo uso que llega al correo corporativo y vence a los 30 minutos.
- **Historias:** HU-01 (política de contraseñas del apartado Seguridad).
- **Acciones:** escribir dos veces la nueva contraseña y guardarla, o volver al ingreso sin cambiarla. Al guardarla se
  cierran todas las sesiones abiertas de la cuenta.
- **Lleva a:** P1.

## P12 · Administración del sistema

![P12](capturas/claro/P12_administracion.png)

- **Rol:** Administrador del sistema (Tabla 30).
- **Historias:** ninguna; cubre las funciones del administrador y los puntos 3, 5 y 7 de la seguridad del TFG.
- **Acciones:** asignar un rol (queda fijado frente al DMS), desbloquear una cuenta, forzar el restablecimiento de una
  contraseña, cambiar los parámetros (plazos de rotación, umbral del OCR, avisos de service y de multas), ver las copias
  de respaldo y los últimos registros de auditoría con su IP.
- **Lleva a:** las demás pantallas del administrador por el menú.
