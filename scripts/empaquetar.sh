#!/usr/bin/env bash
# Genera demotrack.zip con el estado actual del proyecto, sin hacer commit.
# Parte de Git: lo ignorado (.env, certificados, volumenes, entornos virtuales) no entra.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

ZIP=demotrack.zip
CARPETA=demo_unidades_demo
ACTAS=datos_demo/actas_prueba

if ! ls "$ACTAS"/*.pdf >/dev/null 2>&1; then
  echo "Faltan las actas de prueba: ejecute primero la demo o generar_actas.py." >&2
  exit 1
fi

INDICE="$(git rev-parse --git-dir)/indice_paquete"
trap 'rm -f "$INDICE"' EXIT
rm -f "$INDICE"
GIT_INDEX_FILE="$INDICE" git -c core.safecrlf=false add -A
ARBOL=$(GIT_INDEX_FILE="$INDICE" git write-tree)

# Las actas estan ignoradas porque se generan: se agregan aparte, con su ruta dentro del paquete
actas=()
for archivo in "$ACTAS"/*.pdf; do
  actas+=("--add-file=$archivo")
done

# autocrlf apagado: los archivos conservan los finales de linea de Linux, en cualquier sistema
rm -f "$ZIP"
git -c core.autocrlf=false archive --format=zip -o "$ZIP" \
  --prefix="$CARPETA/$ACTAS/" "${actas[@]}" \
  --prefix="$CARPETA/" "$ARBOL" \
  -- . ':(exclude)docs_referencia' ':(exclude).claude' ':(exclude)demotrack.zip' \
  ':(exclude)docs/comparacion_correcciones_entrega3.md' ':(exclude)docs/verificacion_tfg_lineamientos.md'   ':(exclude)docs/guion_video.md'
# Las dos notas de docs/ son la revision del texto del TFG con la catedra, y el guion del video es el relato de la
# autora (lleva su nombre): no son parte de la demo

echo "== $ZIP generado"
