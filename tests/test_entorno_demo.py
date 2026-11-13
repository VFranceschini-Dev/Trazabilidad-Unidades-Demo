"""Entorno de demostracion (ENTORNO, cuentas es_demo), lista de claves comunes y auditoria
de operaciones de unidades con IP."""

from __future__ import annotations

import itertools
import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import BACKEND_DIR, DUENO, DUENO_CLAVE, HOST, URL_MANTENIMIENTO
from sqlalchemy import create_engine, select, text

from app.core import seguridad
from app.core.config import settings
from app.identidad.models import Rol, Usuario
from app.tablas_generales.models import Auditoria
from app.unidades.models import UnidadDemo

CLAVE = "Demo-Pruebas-2026!"
_contador = itertools.count(1)


def _usuario_demo(sesion, hash_pruebas, *, es_demo: bool, rol: Rol = Rol.ASESOR) -> Usuario:
    n = next(_contador)
    usuario = Usuario(
        legajo=f"8{n:04d}",
        correo=f"entorno{n}@pruebas.local",
        nombre=f"Entorno Prueba {n}",
        rol=rol,
        id_sucursal="SC01",
        hash_clave=hash_pruebas,
        es_demo=es_demo,
    )
    sesion.add(usuario)
    sesion.commit()
    return usuario


def _ingresar(client, correo: str):
    return client.post("/api/v1/auth/ingresar", json={"correo": correo, "clave": CLAVE})


# --- ENTORNO: la semilla solo corre en demo ----------------------------------------


def test_semilla_se_niega_a_correr_en_produccion(monkeypatch, fabrica_sesion, base) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import seed

    monkeypatch.setattr(settings, "entorno", "produccion")
    with fabrica_sesion() as ses:
        antes = len(ses.scalars(select(Usuario)).all())
    with pytest.raises(SystemExit, match="ENTORNO=demo"):
        seed.sembrar()
    with fabrica_sesion() as ses:
        assert len(ses.scalars(select(Usuario)).all()) == antes


def test_semilla_deja_las_alertas_de_gestion_abiertas(tmp_path) -> None:
    """En una base propia: sus legajos chocarian con los usuarios de las demas pruebas."""
    nombre = "demo_unidades_semilla"
    mantenimiento = create_engine(URL_MANTENIMIENTO, isolation_level="AUTOCOMMIT")
    with mantenimiento.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {nombre} WITH (FORCE)"))
        conn.execute(text(f"CREATE DATABASE {nombre}"))
    url = f"postgresql+psycopg://{DUENO}:{DUENO_CLAVE}@{HOST}:5432/{nombre}"
    entorno = dict(os.environ, DATABASE_URL=url, DATABASE_URL_MIGRACIONES=url, ENTORNO="demo", ACTAS_DIR=str(tmp_path))
    semilla = Path(__file__).resolve().parents[1] / "scripts" / "seed.py"
    try:
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND_DIR, env=entorno, check=True)
        subprocess.run([sys.executable, str(semilla)], env=entorno, check=True)
        motor = create_engine(url)
        with motor.connect() as conn:
            control = conn.scalar(text("SELECT valor FROM parametro WHERE clave = 'ultimo_control_alertas'"))
            abiertas = set(conn.scalars(text("SELECT tipo_alerta FROM alerta WHERE estado = 'ABIERTA'")))
        motor.dispose()
    finally:
        with mantenimiento.connect() as conn:
            conn.execute(text(f"DROP DATABASE IF EXISTS {nombre} WITH (FORCE)"))
        mantenimiento.dispose()
    assert control is not None
    assert {"ROTACION_VENCIDA", "SERVICE_PROXIMO", "PRESTAMO_DEMORADO", "MULTA_POR_VENCER"} <= abiertas


def test_entorno_por_defecto_es_produccion() -> None:
    """Sin .env la instalacion nunca habilita la semilla ni las cuentas de demo."""
    from app.core.config import Settings

    assert Settings.model_fields["entorno"].default == "produccion"


_SECRETO_PROPIO = "x" * 40


def _cfg(**valores):
    from app.core.config import Settings

    base = {"entorno": "produccion", "jwt_secret": _SECRETO_PROPIO, "n8n_api_key": "clave-n8n-propia"}
    return Settings.model_construct(**{**base, **valores})


def test_produccion_con_secretos_propios_arranca() -> None:
    from app.core.config import validar_configuracion

    validar_configuracion(_cfg())


@pytest.mark.parametrize(
    "valores",
    [
        {"jwt_secret": "clave-demo-solo-desarrollo"},
        {"jwt_secret": "cambiar_secreto_jwt_largo_y_aleatorio"},
        {"jwt_secret": "corto"},
        {"n8n_api_key": "cambiar_api_key_n8n"},
        {"n8n_api_key": ""},
    ],
)
def test_produccion_rechaza_secretos_de_ejemplo(valores) -> None:
    from app.core.config import validar_configuracion

    with pytest.raises(RuntimeError, match="produccion"):
        validar_configuracion(_cfg(**valores))


def test_demo_admite_secretos_de_ejemplo() -> None:
    from app.core.config import validar_configuracion

    validar_configuracion(_cfg(entorno="demo", jwt_secret="clave-demo-solo-desarrollo", n8n_api_key="cambiar_api_key_n8n"))


# --- Cuentas es_demo ---------------------------------------------------------------


def test_cuenta_demo_ingresa_en_entorno_demo(monkeypatch, client, sesion, hash_pruebas) -> None:
    monkeypatch.setattr(settings, "entorno", "demo")
    usuario = _usuario_demo(sesion, hash_pruebas, es_demo=True)
    assert _ingresar(client, usuario.correo).status_code == 200


def test_cuenta_demo_no_ingresa_en_produccion(monkeypatch, client, sesion, hash_pruebas) -> None:
    monkeypatch.setattr(settings, "entorno", "produccion")
    usuario = _usuario_demo(sesion, hash_pruebas, es_demo=True)
    r = _ingresar(client, usuario.correo)
    assert r.status_code == 401
    assert r.json()["codigo"] == "CREDENCIALES_INVALIDAS"


def test_cuenta_normal_ingresa_en_produccion(monkeypatch, client, sesion, hash_pruebas) -> None:
    monkeypatch.setattr(settings, "entorno", "produccion")
    usuario = _usuario_demo(sesion, hash_pruebas, es_demo=False)
    assert _ingresar(client, usuario.correo).status_code == 200


# --- Lista de claves comunes -------------------------------------------------------


def test_lista_de_claves_comunes_cargada() -> None:
    comunes = seguridad._comunes()
    assert len(comunes) == 1000
    assert {"password", "123456", "qwerty"} <= comunes


def test_politica_rechaza_clave_comun(monkeypatch) -> None:
    """Las 1.000 de la lista tienen menos de 10 caracteres; se prueba la regla con una
    lista ampliada para que solo falle por ser comun."""
    monkeypatch.setattr(seguridad, "_cache_comunes", frozenset({"contrasena2026segura"}))
    with pytest.raises(Exception) as exc:
        seguridad.validar_politica_clave("Contrasena2026Segura")
    assert "es una de las contraseñas mas comunes" in exc.value.detalle


# --- Operaciones de unidades: persistencia y auditoria con IP ----------------------


def test_alta_por_api_persiste_y_audita_ip(client, sesion, fabrica_sesion, hash_pruebas) -> None:
    usuario = _usuario_demo(sesion, hash_pruebas, es_demo=False, rol=Rol.RESP_MKT_VENTAS)
    token = _ingresar(client, usuario.correo).json()["token"]
    n = next(_contador)
    r = client.post(
        "/api/v1/unidades",
        json={
            "vin": f"1FTFW1E80PFE{n:05d}",
            "patente": f"EN{n:04d}Z",
            "modelo": "Ranger",
            "version": "XLS 4x4",
            "circuito": "COMERCIAL",
            "id_sucursal": "SC01",
            "km_inicial": 100,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text
    id_unidad = r.json()["unidad"]["id"]
    # Sesion nueva: la operacion tiene que haber quedado confirmada en la base.
    with fabrica_sesion() as ses:
        assert ses.get(UnidadDemo, id_unidad) is not None
        auditoria = ses.scalars(
            select(Auditoria).where(Auditoria.accion == "ALTA_UNIDAD", Auditoria.recurso == f"unidad:{id_unidad}")
        ).one()
        assert auditoria.ip == "testclient"
