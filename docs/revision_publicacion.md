# Revisión de datos antes de publicar

Revisión de `demotrack.zip`, generado con `scripts/empaquetar.sh`, antes de subirlo a un enlace público.

## Qué se buscó

Sobre el contenido del zip se revisaron las rutas de todos los archivos y el texto de los que no son imágenes ni PDF, con
expresiones regulares equivalentes a `grep`. El texto de las actas PDF, de `INSTRUCTIVO_DemoTrak.pdf` se extrajo
con `pdftotext`; las actas escaneadas no tienen texto extraíble. Se miraron a la vista las 11 capturas en claro
(P1 a P10 y P12) y 2 de las 11 en oscuro, que muestran los mismos datos. Última revisión: paquete del 12 de noviembre de 2026, comparado archivo por archivo con el anterior (cambian el código de seguridad, el resultado de las pruebas, el texto del TFG y los finales de línea).

| Búsqueda | Resultado |
| --- | --- |
| `.env`, certificados y claves (`.key`, `.crt`), `nginx/certs` | Ninguno |
| `docs_referencia`, documentos `.docx`, `.claude`, `.qwen`, `.vscode` | Ninguno |
| Cachés, cobertura, entornos virtuales, `.git` | Ninguno |
| Nombre de la empresa | Sin coincidencias, tampoco en actas ni capturas |
| Nombre de la autora | Solo la palabra `veronica` en la lista pública de contraseñas comunes y en este documento, que lo explica |
| Correos | Solo dominios ficticios: `demo.local` (y `transito.demo.local`), `pruebas.local`, `x.local`, `example.com`, `elfaro.example` |
| IP públicas | Ninguna; solo rangos locales y de documentación |
| Claves privadas y tokens con formato de proveedor | Ninguno |

## Qué contiene a propósito

- **Credenciales de demostración:** el README y `.env.example` traen las claves de los usuarios de prueba, y `.env.example`
  valores `cambiar_...`. Solo sirven para esta demo local; con `ENTORNO=produccion` esas cuentas no ingresan.
- **Datos de prueba:** personas, clientes, patentes, VIN y actas son ficticios (Ley 25.326).
- **Marcas de vehículos:** los modelos de la semilla son de una marca real, sin logos, porque describen el parque simulado.

## Límites de esta revisión

Las búsquedas detectan formatos conocidos, no cualquier dato. El historial de Git y el repositorio no van en el paquete.
El documento del TFG se publica aparte: esta revisión no lo cubre.
