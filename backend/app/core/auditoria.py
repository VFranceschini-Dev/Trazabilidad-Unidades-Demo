"""Registro de auditoría: ingresos, intentos fallidos y operaciones (sin datos personales)."""

from __future__ import annotations

from ipaddress import ip_address
from typing import Any

from sqlalchemy.orm import Session

from app.tablas_generales.models import Auditoria


def registrar(
    sesion: Session,
    *,
    id_usuario: int | None,
    accion: str,
    recurso: str,
    ip: str | None,
    resultado: str,
) -> None:
    """Inserta una fila de auditoria; nunca lanza excepciones al llamador."""
    sesion.add(
        Auditoria(
            id_usuario=id_usuario,
            accion=accion,
            recurso=recurso,
            ip=ip,
            resultado=resultado,
        )
    )
    sesion.flush()


def ip_desde_request(request: Any) -> str | None:
    """IP real: Nginx sobrescribe la cabecera y Streamlit la reenvia; un valor que no es IP se descarta."""
    if request is None:
        return None
    cabecera = request.headers.get("x-forwarded-for")
    if cabecera:
        candidata = cabecera.split(",")[0].strip()
        try:
            return str(ip_address(candidata))
        except ValueError:
            pass
    return request.client.host if request.client else None
