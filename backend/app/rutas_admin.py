"""Rutas del Administrador del sistema (Tabla 30 del TFG): parametros, roles, desbloqueo de
cuentas, restablecimiento forzado, supervision de respaldos y registro de auditoria.

Como dice la Tabla 30, el administrador no registra operaciones sobre las unidades.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import auditoria, correo
from app.core.config import settings
from app.core.db import get_session
from app.core.excepciones import ErrorDominio
from app.core.seguridad import requerir_rol
from app.identidad import service as identidad
from app.identidad.models import Rol, Usuario
from app.tablas_generales.models import Auditoria, Parametro

router = APIRouter(prefix="/admin", tags=["administracion"])
solo_admin = requerir_rol(Rol.ADMIN.value)

# Parametros que usa el sistema, con su nombre en pantalla y el rango aceptado
PARAMETROS_EDITABLES: dict[str, tuple[str, int, int]] = {
    "plazo_rotacion_meses": ("Plazo de rotación (meses)", 1, 24),
    "umbral_ocr": ("Umbral de confianza del OCR (%)", 50, 100),
    "aviso_service_km": ("Aviso de service próximo (km antes)", 100, 5000),
    "service_intervalo_km": ("Intervalo entre services (km)", 1000, 50000),
    "aviso_multa_dias": ("Aviso de multa por vencer (días antes)", 1, 30),
}
ROLES_ASIGNABLES = [r for r in Rol if r is not Rol.TECNICO]


class ParametroOut(BaseModel):
    id: int
    clave: str
    nombre: str
    circuito: Optional[str] = None
    valor: str
    minimo: int
    maximo: int


class ParametroIn(BaseModel):
    valor: int


class UsuarioAdminOut(BaseModel):
    id: int
    legajo: str
    nombre: str
    correo: str
    rol: Rol
    id_sucursal: Optional[str] = None
    activo: bool
    bloqueado_hasta: Optional[datetime] = None
    rol_fijado: bool
    clave_cambiada_en: Optional[datetime] = None


class RestablecimientoOut(UsuarioAdminOut):
    correo_enviado: bool


class RolIn(BaseModel):
    rol: Rol


class RespaldoOut(BaseModel):
    archivo: str
    tamano_kb: int
    fecha: datetime


class RespaldosOut(BaseModel):
    ultimo: Optional[dict[str, Any]] = None
    copias: list[RespaldoOut]


class AuditoriaOut(BaseModel):
    fecha: datetime
    usuario: Optional[str] = None
    accion: str
    recurso: str
    ip: Optional[str] = None
    resultado: str


def _usuario(sesion: Session, id_usuario: int) -> Usuario:
    usuario = sesion.get(Usuario, id_usuario)
    if usuario is None or usuario.rol is Rol.TECNICO:
        raise ErrorDominio(codigo="NO_ENCONTRADO", mensaje="El usuario no existe.", estado_http=404)
    return usuario


def _usuario_out(u: Usuario) -> UsuarioAdminOut:
    bloqueado = u.bloqueado_hasta if identidad.bloqueado_hasta(u) else None
    return UsuarioAdminOut(
        id=u.id, legajo=u.legajo, nombre=u.nombre, correo=u.correo, rol=u.rol, id_sucursal=u.id_sucursal,
        activo=u.activo, bloqueado_hasta=bloqueado, rol_fijado=u.rol_fijado, clave_cambiada_en=u.clave_cambiada_en,
    )


@router.get("/parametros", response_model=list[ParametroOut])
def listar_parametros(_: Any = Depends(solo_admin), sesion: Session = Depends(get_session)) -> list[ParametroOut]:
    filas = sesion.scalars(
        select(Parametro).where(Parametro.clave.in_(PARAMETROS_EDITABLES)).order_by(Parametro.clave, Parametro.circuito)
    )
    return [
        ParametroOut(
            id=p.id, clave=p.clave, nombre=PARAMETROS_EDITABLES[p.clave][0], circuito=p.circuito, valor=p.valor,
            minimo=PARAMETROS_EDITABLES[p.clave][1], maximo=PARAMETROS_EDITABLES[p.clave][2],
        )
        for p in filas
    ]


@router.put("/parametros/{id_parametro}", response_model=ParametroOut)
def cambiar_parametro(
    id_parametro: int,
    datos: ParametroIn,
    request: Request,
    admin: Any = Depends(solo_admin),
    sesion: Session = Depends(get_session),
) -> ParametroOut:
    """Rige para lo que se registre desde ahora: las fechas ya calculadas no se recalculan."""
    parametro = sesion.get(Parametro, id_parametro)
    if parametro is None or parametro.clave not in PARAMETROS_EDITABLES:
        raise ErrorDominio(codigo="NO_ENCONTRADO", mensaje="El parámetro no existe.", estado_http=404)
    nombre, minimo, maximo = PARAMETROS_EDITABLES[parametro.clave]
    if not minimo <= datos.valor <= maximo:
        raise ErrorDominio(
            codigo="VALOR_FUERA_DE_RANGO", mensaje=f"{nombre}: el valor debe estar entre {minimo} y {maximo}.", estado_http=422
        )
    anterior = parametro.valor
    parametro.valor = str(datos.valor)
    auditoria.registrar(
        sesion, id_usuario=admin.id, accion="CAMBIO_PARAMETRO",
        recurso=f"parametro:{parametro.clave}{':' + parametro.circuito if parametro.circuito else ''}:{anterior}->{parametro.valor}",
        ip=auditoria.ip_desde_request(request), resultado="EXITO",
    )
    sesion.commit()
    return ParametroOut(
        id=parametro.id, clave=parametro.clave, nombre=nombre, circuito=parametro.circuito, valor=parametro.valor,
        minimo=minimo, maximo=maximo,
    )


@router.get("/usuarios", response_model=list[UsuarioAdminOut])
def listar_usuarios(_: Any = Depends(solo_admin), sesion: Session = Depends(get_session)) -> list[UsuarioAdminOut]:
    usuarios = sesion.scalars(select(Usuario).where(Usuario.rol != Rol.TECNICO).order_by(Usuario.nombre))
    return [_usuario_out(u) for u in usuarios]


@router.put("/usuarios/{id_usuario}/rol", response_model=UsuarioAdminOut)
def asignar_rol(
    id_usuario: int,
    datos: RolIn,
    request: Request,
    admin: Any = Depends(solo_admin),
    sesion: Session = Depends(get_session),
) -> UsuarioAdminOut:
    """Tabla 30: el administrador asigna roles. El rol queda fijado y la sincronizacion con el DMS no lo pisa."""
    usuario = _usuario(sesion, id_usuario)
    if datos.rol not in ROLES_ASIGNABLES:
        raise ErrorDominio(codigo="ROL_INVALIDO", mensaje="Ese rol no se asigna a personas.", estado_http=422)
    if usuario.id == admin.id:
        raise ErrorDominio(
            codigo="PROPIO_ROL", mensaje="No puede cambiar su propio rol: lo hace otro administrador.", estado_http=409
        )
    anterior = usuario.rol.value
    usuario.rol = datos.rol
    usuario.rol_fijado = True
    # Un rol nuevo cambia los permisos: se cierran las sesiones abiertas con el anterior
    usuario.version_sesion += 1
    auditoria.registrar(
        sesion, id_usuario=admin.id, accion="ASIGNAR_ROL", recurso=f"usuario:{usuario.id}:{anterior}->{datos.rol.value}",
        ip=auditoria.ip_desde_request(request), resultado="EXITO",
    )
    sesion.commit()
    return _usuario_out(usuario)


@router.post("/usuarios/{id_usuario}/desbloquear", response_model=UsuarioAdminOut)
def desbloquear(
    id_usuario: int, request: Request, admin: Any = Depends(solo_admin), sesion: Session = Depends(get_session)
) -> UsuarioAdminOut:
    usuario = _usuario(sesion, id_usuario)
    usuario.bloqueado_hasta = None
    usuario.intentos_fallidos = 0
    auditoria.registrar(
        sesion, id_usuario=admin.id, accion="DESBLOQUEAR_CUENTA", recurso=f"usuario:{usuario.id}",
        ip=auditoria.ip_desde_request(request), resultado="EXITO",
    )
    sesion.commit()
    return _usuario_out(usuario)


@router.post("/usuarios/{id_usuario}/forzar-restablecimiento", response_model=RestablecimientoOut)
def forzar_restablecimiento(
    id_usuario: int,
    request: Request,
    admin: Any = Depends(solo_admin),
    sesion: Session = Depends(get_session),
) -> RestablecimientoOut:
    """El correo se envia antes de responder: el administrador tiene que saber si el enlace salio."""
    usuario = _usuario(sesion, id_usuario)
    if not usuario.activo:
        raise ErrorDominio(codigo="USUARIO_INACTIVO", mensaje="La cuenta está dada de baja en el DMS.", estado_http=409)
    mensaje = identidad.forzar_restablecimiento(sesion, usuario, admin, auditoria.ip_desde_request(request))
    enviado = correo.enviar(*mensaje)
    return RestablecimientoOut(**_usuario_out(usuario).model_dump(), correo_enviado=enviado)


@router.get("/respaldos", response_model=RespaldosOut)
def respaldos(_: Any = Depends(solo_admin)) -> RespaldosOut:
    """Supervision de las copias que deja el contenedor de respaldo (solo lectura)."""
    carpeta = Path(settings.respaldos_dir)
    copias = []
    if carpeta.is_dir():
        for archivo in sorted(carpeta.glob("diaria_*.tar.gz"), reverse=True):
            info = archivo.stat()
            copias.append(
                RespaldoOut(
                    archivo=archivo.name, tamano_kb=max(1, info.st_size // 1024),
                    fecha=datetime.fromtimestamp(info.st_mtime, tz=timezone.utc),
                )
            )
    ultimo = None
    estado = carpeta / "ultimo.json"
    if estado.is_file():
        try:
            ultimo = json.loads(estado.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ultimo = {"resultado": "ILEGIBLE"}
    return RespaldosOut(ultimo=ultimo, copias=copias)


@router.get("/auditoria", response_model=list[AuditoriaOut])
def registro_auditoria(
    limite: int = Query(default=50, ge=1, le=500),
    resultado: Optional[Literal["EXITO", "FRACASO"]] = None,
    _: Any = Depends(solo_admin),
    sesion: Session = Depends(get_session),
) -> list[AuditoriaOut]:
    consulta = select(Auditoria, Usuario.nombre).outerjoin(Usuario, Usuario.id == Auditoria.id_usuario)
    if resultado:
        consulta = consulta.where(Auditoria.resultado == resultado)
    filas = sesion.execute(consulta.order_by(Auditoria.fecha.desc(), Auditoria.id.desc()).limit(limite))
    return [
        AuditoriaOut(fecha=a.fecha, usuario=nombre, accion=a.accion, recurso=a.recurso, ip=a.ip, resultado=a.resultado)
        for a, nombre in filas
    ]
