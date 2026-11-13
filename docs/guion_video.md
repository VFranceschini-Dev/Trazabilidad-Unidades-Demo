# Guion del video de presentación

Video de unos 3 minutos que presenta el problema y recorre la interfaz y la navegación del prototipo, como pidió la cátedra
en el encuentro de cierre del 05/11/2026 (entre 3 y 5 minutos, relatado). El relato se graba aparte, una escena por archivo.

- **Video sin sonido:** `video/DemoTrak_presentacion_TFG.mp4`, 1080p con relato (3:04); versión muda: `video/presentacion_demotrak_mudo.mp4` (1280 × 720), montado a partir de `video/recorrido_mudo.mp4`.
- **Audios:** en `video/audio/`, con el nombre de la primera columna y un segundo de silencio al inicio y al final.
- **Duración con la voz:** unos 3:08. Los minutos de la tabla ya contemplan la apertura de 32 segundos; al unir la voz, la
  imagen de cada escena se ajusta a lo que dure cada toma.
- **Pronunciación:** decir con claridad «Siglo veintiuno», «n8n» (ene ocho ene), «OCR», «Tesseract» y «Traccar».

## Relato por escena

| Archivo | Desde | Dura | Pantalla | Relato |
| --- | --- | --- | --- | --- |
| `01_portada` | 0:00 | 32 s | Portada, problema e ingreso | Soy Verónica Franceschini, alumna de la Licenciatura en Informática de la Universidad Siglo 21, y este es el prototipo de mi Trabajo Final de Grado: DemoTrak, una plataforma web para la gestión y trazabilidad de unidades demo en concesionarias. Permite saber en todo momento quién tiene cada unidad, dónde está y en qué estado, a partir de un único historial inalterable. Cada perfil accede solo a sus funciones. |
| `02_tablero` | 0:32 | 16,5 s | P2 Tablero | El tablero resume el estado de toda la flota: unidades por estado, multas pendientes, responsables y alertas. Se puede filtrar por sucursal o circuito, y desde aquí se accede a cualquier ficha. |
| `03_ficha` | 0:49 | 12 s | P3 Ficha | Cada ficha reúne los datos, el responsable y la última posición GPS. El historial registra cada evento con fecha, hora, usuario y origen, y no se puede modificar. |
| `04_uso` | 1:01 | 24 s | P7 Uso comercial | Las planillas de guardias y giras quedan atrás. El asesor registra cada salida desde el celular, y la unidad pasa a En uso. Al volver, informa el kilometraje, que el sistema controla. Así se conoce quién tenía cada unidad, cuándo y para qué, un dato clave cuando llega una multa. |
| `05_actas` | 1:25 | 31 s | P6 Actas | Las multas ya no se cruzan a mano. Cuando un acta llega al correo institucional, n8n y Tesseract extraen sus datos. Administración los revisa junto al PDF original, con los datos de baja confianza resaltados. El sistema sugiere a quien tenía la unidad al momento de la infracción y lo contrasta con la posición GPS. Al confirmar, la multa queda imputada. |
| `06_prestamo` | 1:56 | 30 s | P5 Préstamo | En Posventa, cada préstamo queda vinculado a su orden de reparación, con una lista de control antes de la entrega. El sistema no permite prestar una unidad con el service vencido. En la devolución se registran la hora, el kilometraje, el combustible y el estado, incluidos los daños, como este rayón. |
| `07_alertas` | 2:26 | 10 s | P9 Alertas | Las alertas avisan sobre rotaciones vencidas, préstamos demorados, service próximo y multas por vencer. Cada área cierra las suyas indicando la acción realizada. |
| `08_asignacion` | 2:35 | 12,5 s | P4 Asignación | Marketing y Ventas asigna las unidades. El sistema calcula la fecha límite de rotación y no permite confirmar si no se cumplen las reglas. |
| `09_venta` | 2:48 | 7 s | P10 Pase a venta | Con un acta pendiente, la unidad no puede pasar a venta. Su historial se conserva. |
| `10_admin` | 2:55 | 8 s | P12 Administración | Sistemas gestiona roles, cuentas y parámetros, supervisa los respaldos y consulta la auditoría de cada operación. |
| `11_cierre` | 3:03 | 5 s | Cierre | El código y la guía están en el enlace. Gracias. |

## Cómo agregar la voz

**Con Clipchamp**, que viene con Windows 11:

1. Abrir Clipchamp → **Crear un video nuevo** → **Importar medios** y elegir `presentacion_demotrak_mudo.mp4`.
2. Arrastrar el video a la línea de tiempo.
3. Importar los audios y acomodar cada uno en su escena, o grabarlos desde **Grabar y crear**.
4. **Exportar** en 1080p o 720p.

**Con otro editor** (CapCut, Shotcut, el editor de Fotos): el procedimiento es el mismo: video en una pista y la voz en
otra.

## Volver a grabar la imagen

La grabación opera de verdad sobre la demo: registra un test drive, imputa el acta 2026-200025 y presta AN014OP. Por eso
conviene hacerla con una demo recién creada (`scripts\demo.ps1`) o guardar antes una copia de la base.

```powershell
docker compose exec -T api python /srv/scripts/simular_gps.py
$env:VIDEO_AUTORA = "Verónica Luciana Franceschini"
docker compose --profile video run --rm video
```

El primer comando carga las posiciones GPS, para que la sugerencia de P6 muestre la posición. El video queda en
`video/recorrido.webm`. El reloj del video de Playwright se atrasa unos segundos, así que el script pinta en la esquina
superior izquierda una marca de gris distinto en cada escena: con ella se leen los segundos reales de cada escena, y
después se recortan la carga inicial y esa esquina al convertir a MP4.
