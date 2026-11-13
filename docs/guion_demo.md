# Guion de la demo (10 minutos)

Un asesor de Formosa saca una unidad para un test drive, llega una multa por correo, Administración la
valida y la imputa con ayuda del GPS, Posventa presta otra unidad que vuelve con daños, la gerencia ve todo
en el tablero y el sistema impide pasar a venta una unidad con actas pendientes.

## Antes de empezar

Con la demo levantada (`make demo` o `scripts\demo.ps1`, ver `README.md`), abrir `https://localhost` y aceptar
la advertencia del certificado. Las contraseñas están en la tabla de usuarios del README. Tras cada paso,
**Cerrar sesión** y entrar con el usuario siguiente.

## 1. Test drive · P7 · `asesor@demo.local`

1. Al ingresar se abre **Registrar uso**. Elegir **AC003DE**.
2. En **Salida**, dejar *Test drive*, completar cliente y teléfono, y pulsar **Confirmar salida**. La unidad
   pasa a EN USO.
3. Esperar un minuto, para que la hora del acta caiga dentro del test drive.
4. En **Regreso**, indicar un kilometraje mayor y pulsar **Confirmar regreso**. La unidad vuelve a ASIGNADA.

## 2. Llega la multa por correo · consola

Se envía la posición actual de las unidades y luego las actas. Con `make`:

```bash
make gps
make actas
```

En Windows, en PowerShell:

```powershell
docker compose exec -T api python /srv/scripts/simular_gps.py
docker compose exec -T api python /srv/scripts/generar_actas.py
docker compose exec -T api python /srv/scripts/enviar_actas.py
```

n8n lee el correo: el acta del test drive aparece en menos de un minuto. Se reenvían todas las actas de prueba:
las que ya existen no se duplican y la ilegible suma una fila más para carga manual.

## 3. Validar e imputar · P6 y P3 · `administracion.usuario@demo.local`

1. Abrir **Infracciones**. En **Abrir acta**, elegir la de la patente **AC003DE** con el número más alto.
2. Comparar el PDF con los datos leídos y su confianza, y pulsar **Confirmar datos**.
3. En **Responsable sugerido** se ve el uso comercial vigente, a Alberto Asesor y la posición de Traccar:
   *Formosa (coincide)*. Pulsar **Confirmar e imputar**.
4. Abrir **Unidades demo** y buscar **AC003DE**: el historial muestra la infracción, con el acta y el responsable.

## 4. Préstamo y devolución con daños · P5 y P9 · `posventa@demo.local`

1. Abrir **Préstamos Posventa**. En **Nueva entrega**, completar orden de reparación, documento y nombre del
   cliente, elegir **AN014OP**, marcar los cuatro controles y pulsar **Confirmar entrega**.
2. En la pestaña **Devolución**, elegir ese préstamo, marcar **La unidad vuelve con daños**, describirlos y pulsar
   **Confirmar devolución**. La unidad vuelve a DISPONIBLE.
3. Abrir **Alertas**: aparece **Devolución con daños** de AN014OP, que se puede cerrar indicando la acción realizada.

## 5. El tablero · P2 · `gerencia@demo.local`

Al ingresar aparecen los avisos de alertas y se abre el **Tablero**: indicadores, unidades con su responsable actual y las
alertas abiertas más graves, con filtros por sucursal y circuito. La burbuja del menú indica cuántas hay: en **Alertas**,
Gerencia las consulta, pero no las cierra.

## 6. Pase a venta bloqueado · P10 · `mkt@demo.local`

Abrir **Pase a venta y baja** y elegir **AG007HI**. **Controles previos** indica el acta pendiente 2026-110003 y
**Confirmar pase a venta** queda deshabilitado.

## 7. Administración del sistema · P12 · `admin@demo.local` (opcional)

Abrir **Administración**. En **Respaldos** está la copia del día; en **Auditoría**, los ingresos y operaciones del
recorrido con su IP; en **Parámetros**, los plazos y umbrales con su rango; y en **Usuarios**, el rol, el desbloqueo y el
restablecimiento forzado de cada cuenta. No hace falta confirmar nada.
