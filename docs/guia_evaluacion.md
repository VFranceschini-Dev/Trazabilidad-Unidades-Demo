# Guía de evaluación del prototipo

Esta guía explica cómo descargar y poner en marcha la demo desde el enlace del TFG, qué hace cada pantalla y cómo
probarla. Todos los datos son ficticios. La demo corre en la computadora de quien la evalúa: no necesita servidores
externos y cada instalación crea su propia base de datos.

## 1. Requisitos

| Requisito | Detalle |
| --- | --- |
| Sistema operativo | Windows 10 u 11 (también Linux o macOS, ver el punto 3) |
| Docker Desktop | Instalado y abierto. Se descarga gratis de docker.com. En Windows usa WSL 2 |
| Memoria y disco | 8 GB de RAM recomendados y unos 6 GB libres para las imágenes |
| Internet | Solo la primera vez, para descargar las imágenes; el fondo de los mapas también se descarga |
| Puertos libres | 80 y 443 (la aplicación), 5678 (n8n), 8082 (Traccar) y 5055 (recepción de posiciones GPS) |
| Navegador | Chrome, Edge o Firefox |

## 2. Descargar desde Drive

1. Abrir el enlace del título **Demo** del TFG y pulsar **Descargar**. Si Drive avisa que no puede analizar el
   archivo en busca de virus, pulsar **Descargar de todos modos**.
2. Copiar `demotrack.zip` a una carpeta corta, por ejemplo `C:\demo`, y hacer clic derecho → **Extraer todo**.
3. Queda la carpeta `C:\demo\demo_unidades_demo`. Ahí están esta guía, el `README.md` y el código fuente.

## 3. Poner en marcha

**En Windows**, con Docker Desktop abierto, abrir **PowerShell** y ejecutar:

```powershell
cd C:\demo\demo_unidades_demo
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1
```

**En Linux o macOS**, con Docker y `make`:

```bash
cd demo_unidades_demo
make demo
```

La primera vez tarda entre 5 y 15 minutos según la conexión: descarga las imágenes, crea la base, carga las unidades,
los usuarios, las posiciones GPS y las actas de prueba. Termina con el mensaje **"demo lista: https://localhost"**.

Abrir **https://localhost**. El navegador advierte que la conexión no es privada porque el certificado es de prueba:
en Chrome o Edge, **Configuración avanzada → Continuar a localhost**; en Firefox, **Avanzado → Aceptar el riesgo**.

## 4. Usuarios de prueba

| Perfil | Correo | Contraseña |
| --- | --- | --- |
| Administrador del sistema | admin@demo.local | `DemoAdmin2026!` |
| Responsable de Marketing y Ventas | mkt@demo.local | `DemoMkt2026!` |
| Asesor comercial (Formosa) | asesor@demo.local | `DemoAsesor2026!` |
| Responsable de Posventa | posventa@demo.local | `DemoPosventa2026!` |
| Administración | administracion.usuario@demo.local | `DemoAdministracion2026!` |
| Gerencia | gerencia@demo.local | `DemoGerencia2026!` |

Cada perfil ve en el menú lateral solo las pantallas que puede usar, y la API aplica los mismos permisos. Para
cambiar de perfil, pulsar **Cerrar sesión** al pie del menú. **Modo oscuro**, en el ingreso o en el menú, cambia la
apariencia.

## 5. Las pantallas

### P1 · Inicio de sesión

![P1](capturas/claro/P1_inicio_sesion.png)

- **Qué hace:** controla el ingreso con correo y contraseña (HU-01). Bloquea la cuenta por 15 minutos después de
  5 intentos fallidos, sin indicar cuál de los dos datos falló.
- **Quién la usa:** todos los perfiles.
- **Cómo probarla:** ingresar con un usuario de la tabla. Probar también una contraseña equivocada.
- **Qué se espera:** el asesor entra al registro de uso (P7) y los demás perfiles al tablero (P2). Con la contraseña
  equivocada aparece "Usuario o contraseña incorrectos (intento 1 de 5)".

### P2 · Tablero del parque demo

![P2](capturas/claro/P2_tablero.png)

- **Qué hace:** resume el estado de la flota (HU-12 y HU-13): unidades por estado, multas pendientes, cada unidad con su
  responsable actual y las alertas abiertas más graves.
- **Quién la usa:** Gerencia, los responsables de área, Administración y el Administrador del sistema.
- **Cómo probarla:** ingresar como Gerencia, cambiar los filtros de **Sucursal** y **Circuito**, elegir una unidad en
  **Abrir ficha de** y pulsar **Abrir ficha**.
- **Qué se espera:** los indicadores y la tabla cambian con los filtros, y el botón lleva a la ficha (P3). Al ingresar
  aparecen avisos con las alertas, y el menú muestra en **Alertas** una burbuja con la cantidad abierta.

### P3 · Ficha e historial de la unidad

![P3](capturas/claro/P3_ficha_historial.png)

- **Qué hace:** muestra los datos actuales de una unidad, su responsable, la última posición informada por Traccar en un
  mapa y la línea de tiempo de todos sus eventos (HU-07 y HU-11). Los eventos no se pueden modificar ni borrar.
- **Quién la usa:** todos. El asesor ve solo sus unidades y Posventa solo las de su circuito.
- **Cómo probarla:** abrir **Unidades demo**, buscar una patente (por ejemplo AE005FG) y revisar los datos, el mapa y el
  historial. Los botones cambian según el estado y el perfil.
- **Qué se espera:** el historial ordenado del más reciente al más antiguo, con fecha, hora, usuario y origen de cada
  evento. Posventa ve además el panel **Service de unidades del circuito comercial**.

### P4 · Asignación de unidad

![P4](capturas/claro/P4_asignacion.png)

- **Qué hace:** asigna o reasigna una unidad comercial a una sucursal y a un asesor (HU-03), controlando antes las reglas.
- **Quién la usa:** Responsable de Marketing y Ventas.
- **Cómo probarla:** ingresar como `mkt@demo.local`, abrir **Asignación**, elegir una unidad y probar un responsable de
  otra sucursal; después uno de la sucursal de destino.
- **Qué se espera:** con un responsable de otra sucursal, la regla en rojo explica el motivo y el botón queda
  deshabilitado. Con uno válido se confirma, y la ficha muestra la nueva asignación con su motivo.

### P5 · Préstamo por garantía

![P5](capturas/claro/P5_prestamo_garantia.png)

- **Qué hace:** reemplaza la planilla de Posventa (HU-05 y HU-06): registra la entrega de una unidad a un cliente con su
  orden de reparación, kilometraje, combustible y control previo, y luego la devolución.
- **Quién la usa:** Responsable de Posventa.
- **Cómo probarla:** ingresar como `posventa@demo.local`. En **Nueva entrega**, completar orden, documento y nombre del
  cliente, elegir **AN014OP**, marcar los cuatro controles y confirmar. En **Devolución**, elegir ese préstamo, marcar
  **La unidad vuelve con daños**, describirlos y confirmar.
- **Qué se espera:** la unidad pasa a EN PRÉSTAMO y luego vuelve a DISPONIBLE. La devolución con daños genera una
  alerta en **Alertas** (P9).

### P6 · Validación de actas de infracción

![P6](capturas/claro/P6_validacion_acta.png)

- **Qué hace:** muestra las actas que llegan por correo, leídas por OCR, junto al PDF original y la confianza de cada
  dato (HU-08 a HU-10). Después de confirmar los datos, sugiere al responsable según quién tenía la unidad en ese
  momento y lo compara con la posición GPS.
- **Quién la usa:** Administración.
- **Cómo probarla:** seguir los pasos 1 a 3 del recorrido del punto 6, que generan un acta nueva a partir de un test
  drive.
- **Qué se espera:** los datos con menos de 80 % de confianza aparecen resaltados para revisar. Al imputar, la infracción
  aparece en el historial de la unidad (P3) con su responsable.

### P7 · Registro de uso comercial

![P7](capturas/claro/P7_registro_uso_movil.png)

- **Qué hace:** permite al asesor registrar desde el celular la salida y el regreso de una unidad en un test drive, una
  gira, una guardia o un evento (HU-04).
- **Quién la usa:** Asesor comercial.
- **Cómo probarla:** ingresar como `asesor@demo.local`, elegir **AC003DE**, dejar **Test drive**, completar cliente y
  teléfono y confirmar la salida. Luego, en **Regreso**, indicar un kilometraje mayor y confirmar. Probar también un
  kilometraje menor al de salida.
- **Qué se espera:** la unidad pasa a EN USO y vuelve a ASIGNADA. Un kilometraje menor al de salida se rechaza.

### P8 · Alta de unidad

![P8](capturas/claro/P8_alta_unidad.png)

- **Qué hace:** da de alta una unidad demo (HU-02), controla en vivo que el VIN y la patente no existan y calcula la
  fecha límite de rotación según la política de la marca.
- **Quién la usa:** Responsable de Marketing y Ventas (circuito comercial) y Responsable de Posventa (circuito posventa).
- **Cómo probarla:** ingresar como `mkt@demo.local`, abrir **Alta de unidad**, cargar un VIN de 17 caracteres y una
  patente nuevos y confirmar. Probar también una patente existente, por ejemplo AA001BB.
- **Qué se espera:** la unidad nueva queda DISPONIBLE con su evento de alta. La patente repetida se rechaza indicando la
  unidad existente.

### P9 · Alertas de gestión

![P9](capturas/claro/P9_alertas.png)

- **Qué hace:** reúne las alertas de rotación vencida, préstamo demorado, service próximo, multa por vencer, acta a
  validar, devolución con daños y acta sin responsable identificado (HU-13). Cada área cierra las suyas indicando la acción realizada.
- **Quién la usa:** los responsables de área y Administración, que las cierran; Gerencia y el Administrador, que solo
  las consultan.
- **Cómo probarla:** como `posventa@demo.local`, elegir una alerta, escribir la acción realizada y pulsar
  **Cerrar alerta**. Luego ingresar como Gerencia y abrir **Alertas**.
- **Qué se espera:** la alerta pasa a cerradas con la acción y el usuario. Gerencia ve todas las alertas pero no puede
  cerrarlas.

### P10 · Pase a venta y baja

![P10](capturas/claro/P10_pase_venta_baja.png)

- **Qué hace:** pasa una unidad a venta como usado y luego registra su baja (HU-14). Antes controla que no tenga actas
  pendientes ni un uso, préstamo o service en curso. El historial se conserva después de la baja.
- **Quién la usa:** Responsable de Marketing y Ventas.
- **Cómo probarla:** ingresar como `mkt@demo.local`, abrir **Pase a venta y baja** y elegir **AG007HI**.
- **Qué se espera:** **Controles previos** indica el acta pendiente y **Confirmar pase a venta** queda deshabilitado.
  Con una unidad sin pendientes, el pase se confirma y la unidad pasa a EN VENTA.

### P11 · Restablecer contraseña

![P11](capturas/claro/P11_restablecer_clave.png)

- **Qué hace:** permite elegir una contraseña nueva desde el enlace de un solo uso que llega al correo corporativo y
  vence a los 30 minutos (seguridad, punto 7). Al restablecerla se cierran todas las sesiones de la cuenta.
- **Quién la usa:** cualquier usuario que olvidó su contraseña.
- **Cómo probarla:** en el ingreso, abrir **¿Olvidó su contraseña?** e indicar `mkt@demo.local`. El correo llega a un
  servidor de prueba interno: leerlo con el comando de abajo, abrir el enlace que aparece y elegir una contraseña nueva.
- **Qué se espera:** la contraseña nueva funciona y la anterior no. Una contraseña débil o igual a alguna de las tres
  anteriores se rechaza.

Comando para leer el correo de prueba (en PowerShell, desde la carpeta de la demo):

```powershell
docker compose exec -T api python /srv/scripts/ver_correo.py mkt@demo.local
```

### P12 · Administración del sistema

![P12](capturas/claro/P12_administracion.png)

- **Qué hace:** reúne las funciones del Administrador del sistema (Tabla 30): asignar roles, desbloquear cuentas, forzar
  el restablecimiento de una contraseña, configurar parámetros, supervisar los respaldos y consultar la auditoría.
- **Quién la usa:** Administrador del sistema.
- **Cómo probarla:** ingresar como `admin@demo.local` y abrir **Administración**. Recorrer las pestañas **Usuarios**,
  **Parámetros**, **Respaldos** y **Auditoría**.
- **Qué se espera:** en **Respaldos** figura la copia del día; en **Auditoría**, los ingresos y operaciones con su
  dirección IP; en **Parámetros**, cada valor con su rango permitido.

## 6. Recorrido sugerido (10 minutos)

Encadena las pantallas principales en el orden en que ocurren en la concesionaria. Entre un paso y otro, pulsar
**Cerrar sesión** e ingresar con el usuario indicado.

**Paso 1. Test drive** (`asesor@demo.local`): en **Registrar uso**, salida de **AC003DE** con cliente y teléfono.
Esperar un minuto y registrar el regreso con un kilometraje mayor.

**Paso 2. Llega la multa** (PowerShell, desde la carpeta de la demo, en este orden):

```powershell
docker compose exec -T api python /srv/scripts/simular_gps.py
docker compose exec -T api python /srv/scripts/generar_actas.py
docker compose exec -T api python /srv/scripts/enviar_actas.py
```

El correo con el acta del test drive se lee automáticamente con n8n y OCR en uno o dos minutos.

**Paso 3. Validar e imputar** (`administracion.usuario@demo.local`): en **Infracciones**, abrir el acta de **AC003DE**
con el número más alto, revisar los datos y pulsar **Confirmar datos**. El sistema sugiere a Alberto Asesor, con la
posición GPS *Formosa (coincide)*. Pulsar **Confirmar e imputar**.

**Paso 4. Préstamo con daños** (`posventa@demo.local`): prestar **AN014OP** y registrar la devolución con daños; en
**Alertas** aparece la alerta correspondiente.

**Paso 5. Tablero** (`gerencia@demo.local`): indicadores, responsables y alertas de toda la flota, sin poder modificar
nada.

**Paso 6. Pase a venta bloqueado** (`mkt@demo.local`): **AG007HI** no puede pasar a venta porque tiene un acta
pendiente.

**Paso 7. Administración** (`admin@demo.local`): respaldos, auditoría, parámetros y cuentas.

## 7. Simular una unidad en movimiento

Las posiciones GPS llegan a Traccar como lo haría un rastreador real. Este bucle de PowerShell lleva a **AC003DE** de
Formosa a Resistencia en unos 5 minutos:

```powershell
$patente = "AC003DE"; $desde = @(-26.1775, -58.1781); $hasta = @(-27.4512, -58.9866); $pasos = 30
$inv = [cultureinfo]::InvariantCulture
for ($i = 0; $i -le $pasos; $i++) {
  $f = $i / $pasos
  $lat = $desde[0] + ($hasta[0] - $desde[0]) * $f
  $lon = $desde[1] + ($hasta[1] - $desde[1]) * $f
  $t = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
  Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:5055/?id=$patente&lat=$($lat.ToString($inv))&lon=$($lon.ToString($inv))&timestamp=$t&speed=45" | Out-Null
  Start-Sleep -Seconds 10
}
```

En la ficha de **AC003DE** (P3), recargar la página para ver el avance en el mapa. Cada 15 minutos la demo registra en el
historial el evento **Posición recibida** si la unidad se movió más de 500 metros.

## 8. Otras herramientas de la demo

| Dirección | Qué es |
| --- | --- |
| https://localhost | La aplicación |
| https://localhost/api/v1/docs | Documentación interactiva de la API |
| http://localhost:5678 | n8n, con el flujo que lee las actas del correo |
| http://localhost:8082 | Traccar, con las posiciones GPS simuladas (usuario `admin@demo.local`, clave `demo-traccar`) |

## 9. Apagar y borrar

En PowerShell, desde la carpeta de la demo:

| Para | Comando |
| --- | --- |
| Apagar la demo y conservar los datos | `docker compose down` |
| Volver a encenderla | `docker compose up -d` |
| Borrar la demo y todos sus datos | `docker compose down -v` |

## 10. Si algo no funciona

| Qué pasa | Qué hacer |
| --- | --- |
| `failed to connect to the docker API` | Abrir Docker Desktop y esperar a que termine de iniciar |
| `port is already allocated` | Otro programa usa el puerto 80 o 443: cerrarlo y volver a ejecutar el script |
| PowerShell no permite ejecutar el script | Usar el comando exacto del punto 3, con `-ExecutionPolicy Bypass` |
| Las actas no aparecen en Infracciones | n8n tarda uno o dos minutos; esperar y recargar la página |
| La ficha no muestra el fondo del mapa | El fondo se descarga de internet; la localidad y las coordenadas se ven igual |
| Traccar (http://localhost:8082) no abre y P6 sugiere al responsable "sin posición" | Si Docker se cerró de golpe, Traccar queda bloqueado y se detiene al iniciar. Desbloquearlo con los comandos de abajo |

**Desbloquear Traccar.** En PowerShell, desde la carpeta de la demo:

```powershell
docker compose stop traccar
docker compose run --rm --no-deps -v ./scripts:/srv/scripts:ro --entrypoint sh traccar /srv/scripts/desbloquear_traccar.sh
docker compose up -d traccar
```

Las posiciones guardadas se conservan. Para volver a cargar las simuladas:
`docker compose exec -T api python /srv/scripts/simular_gps.py`.