#!/bin/sh
# Libera el bloqueo que deja Traccar en su base H2 cuando Docker se cierra de golpe.
# Sintoma: el contenedor traccar se detiene al iniciar y su registro dice "Database is in a locked state".
# Corre dentro de la imagen de Traccar, con el servicio detenido (ver docs/guia_evaluacion.md, punto 10).
set -e
H2=$(ls /opt/traccar/lib/h2-*.jar)
java -cp "$H2" org.h2.tools.Shell -url jdbc:h2:/opt/traccar/data/database -user sa -password "" \
  -sql "UPDATE DATABASECHANGELOGLOCK SET LOCKED = FALSE, LOCKGRANTED = NULL, LOCKEDBY = NULL"
echo "== Traccar desbloqueado: ejecutar docker compose up -d traccar"
