"""Esquemas Pydantic v2 de entrada y salida del núcleo de trazabilidad."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.estados import EstadoUnidad, TipoEvento
from app.unidades.models import Circuito


class AltaUnidadIn(BaseModel):
    vin: str = Field(min_length=17, max_length=17, description="17 caracteres")
    patente: str = Field(min_length=5, max_length=9)
    modelo: str = Field(max_length=60)
    version: str = Field(max_length=60)
    circuito: Circuito
    id_sucursal: str
    km_inicial: int = Field(ge=0)
    km_proximo_service: Optional[int] = Field(default=None, ge=0)
    fecha_hora: Optional[datetime] = None  # carga diferida

    @field_validator("vin")
    @classmethod
    def _vin_mayusculas(cls, v: str) -> str:
        return v.upper()


class UnidadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vin: str
    patente: str
    modelo: str
    version: str
    circuito: Circuito
    estado_actual: EstadoUnidad
    id_sucursal: str
    sucursal_nombre: Optional[str] = None
    km_actual: int
    km_proximo_service: Optional[int] = None
    fecha_alta: datetime
    fecha_limite_rotacion: Optional[datetime] = None
    id_dispositivo_traccar: Optional[int] = None


class ResponsableOut(BaseModel):
    tipo: str
    identificador: int
    nombre: str
    evento_id: int
    desde: datetime
    hasta: Optional[datetime] = None


class FichaUnidadOut(BaseModel):
    unidad: UnidadOut
    responsable_actual: Optional[ResponsableOut] = None
    acciones_permitidas: list[str] = []


class EventoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_evento: int
    tipo_evento: TipoEvento
    estado_anterior: Optional[str] = None
    estado_nuevo: str
    fecha_hora: datetime
    id_usuario: Optional[int] = None
    usuario_nombre: Optional[str] = None
    origen: str
    carga_diferida: bool
    datos: dict[str, Any] = {}


class HistorialOut(BaseModel):
    id_unidad: int
    eventos: list[EventoOut]


class AsignacionIn(BaseModel):
    id_responsable: int
    id_sucursal: str
    motivo: Optional[str] = Field(default=None, max_length=200)
    fecha_hora: Optional[datetime] = None


class LiberacionIn(BaseModel):
    fecha_hora: Optional[datetime] = None
    motivo: Optional[str] = None


class ServiceIngresoIn(BaseModel):
    fecha_hora: Optional[datetime] = None
    observaciones: Optional[str] = None


class ServiceFinIn(BaseModel):
    km: int = Field(ge=0)
    proximo_service_km: Optional[int] = Field(default=None, ge=0)
    fecha_hora: Optional[datetime] = None


class SucursalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    nombre: str


class ResponsableOpcionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    id_sucursal: Optional[str] = None
    activo: bool


class AsignacionHistorialOut(BaseModel):
    id_sucursal: str
    sucursal_nombre: Optional[str] = None
    responsable_nombre: Optional[str] = None
    fecha_desde: datetime
    fecha_hasta: Optional[datetime] = None
    motivo: Optional[str] = None


class AltaRecienteOut(BaseModel):
    id: int
    patente: str
    fecha_hora: datetime
    origen: str


class LimiteRotacionOut(BaseModel):
    circuito: Circuito
    meses: int
    fecha_limite: datetime


class MovimientoOut(BaseModel):
    unidad: UnidadOut
    evento: EventoOut
