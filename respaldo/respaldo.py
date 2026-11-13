"""Contenedor de respaldo (Politica de respaldo del TFG, copia diaria en la sala de sistemas).

Todos los dias a las 23:30 ejecuta pg_dump sobre la base, copia los PDF de actas nuevos, comprime
el resultado y conserva las siete copias diarias mas recientes. El resultado de cada copia se
avisa por correo al area de Sistemas y queda en ultimo.json, que el administrador ve en su pantalla.

La copia semanal de la maquina virtual (Proxmox) y la copia cifrada en otra sede son
infraestructura del entorno real y no forman parte de la demo.
"""

from __future__ import annotations

import json
import os
import shutil
import smtplib
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path
from zoneinfo import ZoneInfo

ZONA = ZoneInfo(os.environ.get("ZONA_HORARIA", "America/Argentina/Buenos_Aires"))
HORA = os.environ.get("HORA_RESPALDO", "23:30")
CONSERVAR = int(os.environ.get("COPIAS_DIARIAS", "7"))
DESTINO = Path(os.environ.get("RESPALDOS_DIR", "/respaldos"))
ACTAS = Path(os.environ.get("ACTAS_DIR", "/actas"))
COPIA_ACTAS = DESTINO / "actas"
ESTADO = DESTINO / "ultimo.json"


def log(mensaje: str) -> None:
    print(f"{datetime.now(ZONA):%Y-%m-%d %H:%M:%S} {mensaje}", flush=True)


def avisar(resultado: dict) -> None:
    """El responsable de Sistemas recibe el resultado de cada copia. Una falla de correo no anula la copia."""
    mensaje = EmailMessage()
    mensaje["From"] = os.environ.get("CORREO_REMITENTE", "sistemas@demo.local")
    mensaje["To"] = os.environ.get("CORREO_SISTEMAS", "sistemas@demo.local")
    mensaje["Subject"] = f"Respaldo diario {resultado['resultado']} — DemoTrak"
    mensaje["Date"] = formatdate(localtime=True)
    mensaje.set_content("\n".join(f"{clave}: {valor}" for clave, valor in resultado.items()))
    try:
        with smtplib.SMTP(os.environ.get("SMTP_HOST", "mail"), int(os.environ.get("SMTP_PORT", "3025")), timeout=10) as smtp:
            smtp.send_message(mensaje)
    except (OSError, smtplib.SMTPException) as exc:
        log(f"no se pudo enviar el aviso: {type(exc).__name__}")


def copiar() -> dict:
    inicio = datetime.now(ZONA)
    archivo = DESTINO / f"diaria_{inicio:%Y%m%d_%H%M}.tar.gz"
    resultado = {"fecha": inicio.isoformat(timespec="seconds"), "archivo": archivo.name}
    try:
        DESTINO.mkdir(parents=True, exist_ok=True)
        COPIA_ACTAS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            volcado = Path(tmp) / "base.dump"
            subprocess.run(["pg_dump", "--format=custom", f"--file={volcado}"], check=True, capture_output=True, text=True)
            # Solo los PDF que todavia no estaban copiados: el resto ya esta en copias anteriores
            nuevos = [pdf for pdf in sorted(ACTAS.glob("*.pdf")) if not (COPIA_ACTAS / pdf.name).exists()]
            with tarfile.open(archivo, "w:gz") as tar:
                tar.add(volcado, arcname="base.dump")
                for pdf in nuevos:
                    tar.add(pdf, arcname=f"actas/{pdf.name}")
            for pdf in nuevos:
                shutil.copy2(pdf, COPIA_ACTAS / pdf.name)
        for vieja in sorted(DESTINO.glob("diaria_*.tar.gz"), reverse=True)[CONSERVAR:]:
            vieja.unlink()
        resultado.update(
            resultado="EXITO", tamano_kb=max(1, archivo.stat().st_size // 1024), pdf_nuevos=len(nuevos),
            copias_conservadas=len(list(DESTINO.glob("diaria_*.tar.gz"))),
        )
    except subprocess.CalledProcessError as exc:
        archivo.unlink(missing_ok=True)
        resultado.update(resultado="FRACASO", detalle=(exc.stderr or "pg_dump fallo").strip()[:300])
    except (OSError, tarfile.TarError) as exc:
        archivo.unlink(missing_ok=True)
        resultado.update(resultado="FRACASO", detalle=f"{type(exc).__name__}: {exc}"[:300])
    try:
        ESTADO.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:  # con el disco lleno tiene que salir igual el aviso y seguir la programacion
        log(f"no se pudo guardar el estado: {type(exc).__name__}")
    log(f"respaldo {resultado['resultado']}: {resultado.get('archivo')} {resultado.get('detalle', '')}")
    avisar(resultado)
    return resultado


def proxima_ejecucion(ahora: datetime) -> datetime:
    hora, minuto = (int(x) for x in HORA.split(":"))
    proxima = ahora.replace(hour=hora, minute=minuto, second=0, microsecond=0)
    return proxima if proxima > ahora else proxima + timedelta(days=1)


def hay_copia_de_hoy() -> bool:
    return any(DESTINO.glob(f"diaria_{datetime.now(ZONA):%Y%m%d}_*.tar.gz"))


def main() -> None:
    if "--ahora" in sys.argv:
        sys.exit(0 if copiar()["resultado"] == "EXITO" else 1)
    # Al arrancar, si todavia no hay copia de hoy se hace una: la demo no espera a las 23:30
    if not hay_copia_de_hoy():
        copiar()
    while True:
        proxima = proxima_ejecucion(datetime.now(ZONA))
        log(f"proxima copia: {proxima:%d/%m/%Y %H:%M}")
        while datetime.now(ZONA) < proxima:
            time.sleep(min(60, max(1, (proxima - datetime.now(ZONA)).total_seconds())))
        copiar()


if __name__ == "__main__":
    main()
