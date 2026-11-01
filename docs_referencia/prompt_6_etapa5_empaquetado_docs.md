# Demo — Plataforma de Trazabilidad de Unidades Demo
# Prompt 6 de 6 · Etapa 5: empaquetado y documentación

## Rol y objetivo general

Actuá como **ingeniero de software senior en Python** con experiencia en FastAPI, PostgreSQL, Docker y automatización con n8n. Vas a construir la **demo funcional** del prototipo del Trabajo Final de Graduación *"Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias"* (Licenciatura en Informática, Universidad Siglo 21).

La demo responde a la consigna de la cuarta entrega: codificar los procesos de negocio que forman el núcleo del sistema (no los ABM de tablas generales) y entregar un paquete con el prototipo ejecutable, el código fuente y un instructivo de puesta en marcha, para publicarlo en Google Drive.

**Criterio de éxito.** En una máquina limpia con Docker, alguien que no conoce el proyecto ejecuta `make demo`, abre el navegador y recorre en unos 10 minutos el ciclo completo: un test drive, la llegada de una multa por correo, su lectura automática, la validación, la imputación al responsable confirmada con GPS, un préstamo de Posventa con devolución con daños y el bloqueo de un pase a venta por actas pendientes.

Leé completos los documentos de `docs_referencia/` antes de escribir código: la tercera entrega del TFG (`*3ra_Entrega.docx`), el plan de desarrollo por etapas y las imágenes de `referencia_pantallas/`. Si algo de este prompt contradice al TFG, gana el TFG y la diferencia se anota en `docs/decisiones.md`.

**Punto de partida.** Las etapas 0 a 4 ya están hechas en este repositorio. Antes de empezar, leé `docs/decisiones.md`, `docs/especificacion.md` y el código existente, corré `make test` y confirmá que todo pasa. No reescribas lo que ya funciona: extendelo.

## Qué hay que lograr

El criterio de éxito general de este proyecto es el que figura en "Rol y objetivo general". En esta etapa no se
agregan historias: se verifica que todo funcione de punta a punta, se corrige lo que falle y se arma el material para
subir a Google Drive.

1. Corré `make reset` y después `make demo` en una copia limpia del repositorio, siguiendo solo el README. Anotá y
   corregí cada paso que falle o que no esté documentado.
2. Recorré el guion completo con los usuarios de prueba y verificá cada paso en la interfaz.
3. Generá las capturas de P1 a P10 con Playwright sobre los datos semilla (`make capturas`).
4. Revisá cada pantalla contra su imagen de referencia en `docs_referencia/referencia_pantallas/` y ajustá
   diferencias de contenido, espaciado o color.

![Navegación general](referencia_pantallas/00_encadenamiento_pantallas.png)

## Entregables

1. Repositorio completo con la estructura descrita en `docs/especificacion.md`.
2. `README.md` como instructivo de puesta en marcha para alguien que no conoce el proyecto: requisitos (Docker Desktop en Windows o Docker en Linux), pasos, una tabla de usuarios de prueba con rol, sucursal, correo y contraseña bajo el título "Usuarios de prueba (solo para la demo)" con una advertencia de que no deben usarse en una instalación real y de que en producción (`ENTORNO=produccion`) no existen, direcciones de cada servicio (aplicación, documentación de la API, n8n, Traccar), cómo enviar actas de prueba, cómo reiniciar desde cero y solución de problemas frecuentes.
3. `docs/guion_demo.md`: recorrido de 10 minutos con este hilo: un asesor de Formosa saca una unidad para un test drive (P7); llega por correo un acta de esa patente; Administración la valida (P6), el sistema sugiere al asesor y lo confirma con la posición GPS; se imputa y aparece en la ficha (P3); en paralelo Posventa presta otra unidad (P5) y la devuelve con daños, lo que genera una alerta (P9); la gerencia ve todo en el tablero (P2); por último se intenta pasar a venta una unidad con actas pendientes y el sistema lo impide (P10). Indicar con qué usuario se hace cada paso.
4. `docs/navegacion.md`: una sección por pantalla con su captura, rol, historias que cubre, acciones disponibles y a qué pantallas lleva.
5. `docs/decisiones.md`: decisiones tomadas, diferencias con el TFG y escalamiento futuro (DMS real, FordPass Pro, custodia de llaves con BLE y ESP32, PWA móvil).
6. `docs/texto_demo_tfg.md`: el párrafo del apartado "Demo" del TFG, en pasado, natural y sin fórmulas de texto automático, que diga qué contiene el material subido y deje el lugar del enlace como `[ENLACE A GOOGLE DRIVE]`.
7. `tests/` con el resultado de la última corrida y el reporte de cobertura.
8. `scripts/empaquetar.sh` que genere `demo_unidades_demo.zip` con código, instructivo, actas de prueba, capturas y documentación, sin `.env`, volúmenes ni carpetas de entorno virtual.

## Definición de terminado

- [ ] `make demo` funciona desde cero en una máquina limpia y deja la aplicación lista con datos.
- [ ] Las 15 historias cumplen todos sus criterios de aceptación, cada uno con al menos una prueba.
- [ ] El historial de eventos no se puede modificar ni borrar, ni desde la API ni desde la base.
- [ ] Cada rol ve y puede hacer solo lo que indica la Tabla 30; probado por API, no solo por interfaz.
- [ ] El guion de la demo se puede recorrer completo sin pasos manuales fuera de los documentados.
- [ ] Las pantallas P1 a P10 coinciden con sus referencias en contenido y estilo.
- [ ] README, guion, navegación, decisiones y texto para el TFG terminados.
- [ ] Paquete zip generado y probado descomprimiéndolo en otra carpeta.
- [ ] Con `ENTORNO=produccion`, la semilla no corre y las cuentas de demo no pueden ingresar.
- [ ] Revisión de datos antes de publicar: el paquete no contiene `.env`, claves, tokens, correos, IP ni nombres
      reales de la empresa o de su personal. Buscalo con `grep` sobre el contenido del zip y dejá el resultado en
      `docs/revision_publicacion.md`.

## Fuera de alcance

Conexión real con el DMS, Strix Flotas y FordPass Pro; custodia de llaves con llaveros BLE y receptores ESP32; aplicación móvil nativa o PWA; envío real de correos a usuarios; publicación en internet. Mencionalos solo en `docs/decisiones.md`.

## Objetivo y cierre de esta etapa

**Etapa 5. Empaquetado y documentación**
- `make demo` desde cero en un entorno limpio, siguiendo solo el README.
- Capturas automáticas con Playwright de P1 a P10, guion, navegación, texto para el TFG y paquete zip.
- Cierre: Definición de terminado de "Definición de terminado" completa. Commit: `etapa 5: demo lista para entregar`.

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
