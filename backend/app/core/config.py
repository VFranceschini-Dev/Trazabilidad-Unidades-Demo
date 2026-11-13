"""Configuracion central leida desde variables de entorno (.env)."""

from __future__ import annotations

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # demo: habilita la semilla y las cuentas es_demo; produccion: ambas quedan bloqueadas.
    # Por defecto produccion, asi una instalacion sin .env nunca expone las cuentas de demo.
    entorno: Literal["demo", "produccion"] = "produccion"

    database_url: str ="postgresql+psycopg://demo_app:cambiar_app_api@localhost:5432/demo_unidades"
    database_url_migraciones: str = ""

    jwt_secret: str = "clave-demo-solo-desarrollo"
    jwt_algoritmo: str = "HS256"
    duracion_token_horas: int = 8
    sesion_inactiva_minutos: int = 30
    intentos_maximos: int = 5
    bloqueo_minutos: int = 15
    validez_clave_temporal_horas: int = 48
    # Seguridad, punto 3 del TFG: renovacion cada 180 dias y sin repetir las tres anteriores
    renovacion_clave_dias: int = 180
    claves_sin_repetir: int = 3
    validez_enlace_minutos: int = 30
    enlaces_por_hora: int = 3

    smtp_host: str = "mail"
    smtp_port: int = 3025
    correo_remitente: str = "sistemas@demo.local"
    # Seguridad, punto 5 del TFG: casilla del area de Sistemas que recibe los avisos de bloqueo
    correo_sistemas: str = "sistemas@demo.local"
    url_publica: str = "https://localhost"

    actas_dir: str = "/actas"
    # Copias de la base y de los PDF que deja el contenedor de respaldo (Politica de respaldo del TFG)
    respaldos_dir: str = "/respaldos"

    dms_api_url: str = "http://dms:8100"
    traccar_api_url: str = "http://traccar:8082"
    traccar_usuario: str = "admin@demo.local"
    traccar_clave: str = "demo-traccar"
    n8n_api_key: str = "cambiar_api_key_n8n"

    timezone_display: str = "America/Argentina/Buenos_Aires"
    sync_dms_cada_minutos: int = 1
    # Tareas programadas: sincronizacion con el DMS y control diario de alertas a esta hora local
    planificador_activo: bool = True
    hora_control_alertas: int = 7
    # Evento POSICION: se revisa cada tanto y se registra si la unidad se movio o paso el tiempo maximo
    posiciones_cada_minutos: int = 15
    posicion_metros_minimos: int = 500
    posicion_horas_maximas: int = 6

    cors_origenes: list[str] = ["https://localhost", "http://localhost:8501"]


# Valores de ejemplo que figuran en el codigo o en .env.example: nunca validos en produccion
_SECRETOS_DE_EJEMPLO = frozenset(
    {
        "clave-demo-solo-desarrollo",
        "cambiar_secreto_jwt_largo_y_aleatorio",
        "cambiar_api_key_n8n",
    }
)
JWT_SECRET_LONGITUD_MINIMA = 32


def validar_configuracion(cfg: Settings) -> None:
    """Con ENTORNO=produccion la API no arranca con secretos de ejemplo o un JWT_SECRET corto."""
    if cfg.entorno != "produccion":
        return
    problemas: list[str] = []
    if cfg.jwt_secret in _SECRETOS_DE_EJEMPLO or len(cfg.jwt_secret) < JWT_SECRET_LONGITUD_MINIMA:
        problemas.append(f"JWT_SECRET debe ser propio y tener al menos {JWT_SECRET_LONGITUD_MINIMA} caracteres")
    if cfg.n8n_api_key in _SECRETOS_DE_EJEMPLO or not cfg.n8n_api_key:
        problemas.append("N8N_API_KEY debe ser propia")
    if problemas:
        raise RuntimeError("Configuracion insegura para produccion: " + "; ".join(problemas))


settings = Settings()
