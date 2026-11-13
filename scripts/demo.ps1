# Levanta la demo desde cero en Windows, sin make ni bash. Equivalente a `make demo`.
$ErrorActionPreference = "Stop"
Set-Location -Path (Join-Path $PSScriptRoot "..")

function Paso {
    param([string]$Titulo, [scriptblock]$Comando)
    Write-Output "== $Titulo =="
    & $Comando
    if ($LASTEXITCODE -ne 0) {
        Write-Output "== fallo: $Titulo =="
        exit $LASTEXITCODE
    }
}

if (-not (Test-Path ".env")) {
    Write-Output "== copiando .env desde .env.example =="
    Copy-Item ".env.example" ".env"
}

# El certificado se genera con el openssl de la imagen de la base, ya necesaria para la demo
$nginx = Join-Path (Get-Location) "nginx"
Paso "certificado" { docker run --rm -v "${nginx}:/nginx" postgres:16.4 bash /nginx/generar_certificado.sh }
Paso "servicios" { docker compose up -d --build }
Paso "migraciones" { docker compose exec -T api alembic upgrade head }
Paso "datos de prueba" { docker compose exec -T api python /srv/scripts/seed.py }
Paso "posiciones GPS" { docker compose exec -T api python /srv/scripts/simular_gps.py }
Paso "actas: generar" { docker compose exec -T api python /srv/scripts/generar_actas.py }
Paso "actas: enviar" { docker compose exec -T api python /srv/scripts/enviar_actas.py }
Paso "respaldo inicial" { docker compose exec -T respaldo python3 /srv/respaldo.py --ahora }
Write-Output "== demo lista: https://localhost - https://localhost/api/v1/docs - http://localhost:5678 (n8n) =="
exit 0
