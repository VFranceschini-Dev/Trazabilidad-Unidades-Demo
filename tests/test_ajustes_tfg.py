"""Afirmaciones del TFG que la demo cumple desde la etapa 5: politica de claves (Seguridad, puntos 3,
5 y 7), funciones del Administrador del sistema (Tabla 30) y politica de respaldo."""

from __future__ import annotations

import importlib.util
import itertools
import json
import re
import subprocess
import tarfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.identidad.models import ClaveAnterior, Rol, Usuario
from app.sincronizacion.dms import EmpleadoDMS
from app.sincronizacion.service import ResultadoSync, _sincronizar_empleado
from app.tablas_generales.models import Auditoria, Parametro

CLAVE = "Demo-Pruebas-2026!"
_contador = itertools.count(1)


def _crear(sesion: Session, hash_pruebas: str, rol: Rol = Rol.ASESOR, **campos: Any) -> Usuario:
    n = next(_contador)
    usuario = Usuario(
        legajo=f"TFG{n:04d}", correo=f"tfg{n}@pruebas.local", nombre=f"Cuenta Ajuste {n}", rol=rol,
        id_sucursal="SC01", hash_clave=hash_pruebas, **campos,
    )
    sesion.add(usuario)
    sesion.commit()
    return usuario


def _ingresar(client: Any, correo: str, clave: str = CLAVE) -> Any:
    return client.post("/api/v1/auth/ingresar", json={"correo": correo, "clave": clave})


def _token(client: Any, correo: str, clave: str = CLAVE) -> dict[str, str]:
    r = _ingresar(client, correo, clave)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture()
def correos(monkeypatch) -> list[tuple[str, str, str]]:
    enviados: list[tuple[str, str, str]] = []
    monkeypatch.setattr("app.core.correo.enviar", lambda *m: enviados.append(m) or True)
    return enviados


@pytest.fixture()
def admin(client, sesion, hash_pruebas, base) -> tuple[dict[str, str], Usuario]:
    usuario = _crear(sesion, hash_pruebas, Rol.ADMIN)
    return _token(client, usuario.correo), usuario


# --- Seguridad, punto 3: renovacion cada 180 dias y sin repetir las tres anteriores ----------


def test_clave_vencida_a_los_180_dias_obliga_a_cambiarla(client, sesion, hash_pruebas, base) -> None:
    hace = datetime.now(timezone.utc) - timedelta(days=settings.renovacion_clave_dias + 1)
    vencida = _crear(sesion, hash_pruebas, clave_cambiada_en=hace)
    vigente = _crear(sesion, hash_pruebas, clave_cambiada_en=datetime.now(timezone.utc) - timedelta(days=10))
    demo = _crear(sesion, hash_pruebas, clave_cambiada_en=hace, es_demo=True)

    r = _ingresar(client, vencida.correo).json()
    assert (r["debe_cambiar_clave"], r["clave_vencida"]) == (True, True)
    assert _ingresar(client, vigente.correo).json()["clave_vencida"] is False
    # Las cuentas de demo conservan las claves del README, igual que en el primer ingreso
    assert _ingresar(client, demo.correo).json()["clave_vencida"] is False

    cab = _token(client, vencida.correo)
    assert client.post("/api/v1/auth/cambiar-clave", json={"clave_nueva": "Renovada-Clave-2026"}, headers=cab).status_code == 200
    r = _ingresar(client, vencida.correo, "Renovada-Clave-2026").json()
    assert (r["debe_cambiar_clave"], r["clave_vencida"]) == (False, False)


def test_con_cambio_de_clave_pendiente_la_api_solo_deja_cambiarla(client, sesion, hash_pruebas, base) -> None:
    usuario = _crear(sesion, hash_pruebas, Rol.RESP_MKT_VENTAS, debe_cambiar_clave=True)
    cab = _token(client, usuario.correo)
    for ruta in ("/api/v1/unidades", "/api/v1/alertas"):
        r = client.get(ruta, headers=cab)
        assert r.status_code == 403 and r.json()["codigo"] == "CAMBIO_CLAVE_OBLIGATORIO", ruta
    assert client.get("/api/v1/yo", headers=cab).status_code == 200
    assert client.post("/api/v1/auth/cambiar-clave", json={"clave_nueva": "Renovada-Clave-2026"}, headers=cab).status_code == 200
    assert client.get("/api/v1/unidades", headers=cab).status_code == 200


def test_no_se_repite_ninguna_de_las_tres_claves_anteriores(client, sesion, fabrica_sesion, hash_pruebas, base) -> None:
    usuario = _crear(sesion, hash_pruebas)
    cab = _token(client, usuario.correo)

    def cambiar(clave: str) -> Any:
        return client.post("/api/v1/auth/cambiar-clave", json={"clave_nueva": clave}, headers=cab)

    assert cambiar(CLAVE).status_code == 422  # la vigente
    assert cambiar("Segunda-Clave-2026").status_code == 200
    r = cambiar(CLAVE)
    assert r.status_code == 422 and r.json()["codigo"] == "CLAVE_REPETIDA"
    assert cambiar("Tercera-Clave-2026").status_code == 200
    assert cambiar(CLAVE).status_code == 422  # todavia es una de las tres anteriores
    assert cambiar("Cuarta-Clave-2026").status_code == 200
    assert cambiar(CLAVE).status_code == 200  # ya es la cuarta anterior
    with fabrica_sesion() as ses:
        guardadas = ses.scalars(select(ClaveAnterior).where(ClaveAnterior.id_usuario == usuario.id)).all()
    assert len(guardadas) == settings.claves_sin_repetir - 1


# --- Seguridad, punto 5: aviso a Sistemas al bloquearse una cuenta ----------------------------


def test_bloqueo_avisa_al_area_de_sistemas(client, sesion, hash_pruebas, base, correos) -> None:
    usuario = _crear(sesion, hash_pruebas)
    for _ in range(settings.intentos_maximos - 1):
        _ingresar(client, usuario.correo, "Otra-Clave-2026!")
    assert correos == []
    _ingresar(client, usuario.correo, "Otra-Clave-2026!")
    limite = time.monotonic() + 5
    while not correos and time.monotonic() < limite:
        time.sleep(0.05)
    destino, asunto, cuerpo = correos[0]
    assert destino == settings.correo_sistemas
    assert "bloqueada" in asunto.lower() and usuario.correo in cuerpo


# --- Tabla 30: el Administrador del sistema --------------------------------------------------


def test_solo_el_administrador_entra_a_las_rutas_de_administracion(client, sesion, hash_pruebas, base) -> None:
    for rol in (Rol.GERENCIA, Rol.RESP_MKT_VENTAS, Rol.ADMINISTRACION):
        cab = _token(client, _crear(sesion, hash_pruebas, rol).correo)
        for ruta in ("/api/v1/admin/usuarios", "/api/v1/admin/parametros", "/api/v1/admin/respaldos", "/api/v1/admin/auditoria"):
            assert client.get(ruta, headers=cab).status_code == 403, (rol, ruta)


def test_administrador_configura_parametros_con_rango_y_auditoria(client, fabrica_sesion, admin) -> None:
    cab, _ = admin
    parametros = client.get("/api/v1/admin/parametros", headers=cab).json()
    assert {p["clave"] for p in parametros} == {
        "plazo_rotacion_meses", "umbral_ocr", "aviso_service_km", "service_intervalo_km", "aviso_multa_dias",
    }
    multa = next(p for p in parametros if p["clave"] == "aviso_multa_dias")
    try:
        assert client.put(f"/api/v1/admin/parametros/{multa['id']}", json={"valor": 99}, headers=cab).status_code == 422
        r = client.put(f"/api/v1/admin/parametros/{multa['id']}", json={"valor": 7}, headers=cab)
        assert r.status_code == 200 and r.json()["valor"] == "7"
        with fabrica_sesion() as ses:
            assert ses.get(Parametro, multa["id"]).valor == "7"
            assert ses.scalar(
                select(Auditoria).where(Auditoria.accion == "CAMBIO_PARAMETRO", Auditoria.recurso.like("parametro:aviso_multa_dias%"))
            ) is not None
    finally:
        client.put(f"/api/v1/admin/parametros/{multa['id']}", json={"valor": int(multa["valor"])}, headers=cab)


def test_administrador_asigna_rol_y_el_dms_no_lo_pisa(client, sesion, fabrica_sesion, hash_pruebas, admin) -> None:
    cab, yo = admin
    usuario = _crear(sesion, hash_pruebas, Rol.ASESOR)
    token_viejo = _token(client, usuario.correo)

    r = client.put(f"/api/v1/admin/usuarios/{usuario.id}/rol", json={"rol": "GERENCIA"}, headers=cab)
    assert r.status_code == 200 and (r.json()["rol"], r.json()["rol_fijado"]) == ("GERENCIA", True)
    # Con el rol cambian los permisos: la sesion abierta con el anterior se cierra
    assert client.get("/api/v1/yo", headers=token_viejo).status_code == 401
    assert client.put(f"/api/v1/admin/usuarios/{yo.id}/rol", json={"rol": "ASESOR"}, headers=cab).status_code == 409
    assert client.put(f"/api/v1/admin/usuarios/{usuario.id}/rol", json={"rol": "TECNICO"}, headers=cab).status_code == 422

    with fabrica_sesion() as ses:
        empleado = EmpleadoDMS(
            legajo=usuario.legajo, nombre=usuario.nombre, correo=usuario.correo, id_sucursal="SC01", rol="ASESOR", activo=True
        )
        _sincronizar_empleado(ses, empleado, ResultadoSync(), [])
        ses.commit()
        assert ses.get(Usuario, usuario.id).rol is Rol.GERENCIA


def test_administrador_desbloquea_una_cuenta(client, sesion, hash_pruebas, admin) -> None:
    cab, _ = admin
    usuario = _crear(sesion, hash_pruebas, bloqueado_hasta=datetime.now(timezone.utc) + timedelta(minutes=10))
    assert _ingresar(client, usuario.correo).status_code == 423
    fila = next(u for u in client.get("/api/v1/admin/usuarios", headers=cab).json() if u["id"] == usuario.id)
    assert fila["bloqueado_hasta"] is not None
    assert client.post(f"/api/v1/admin/usuarios/{usuario.id}/desbloquear", headers=cab).status_code == 200
    assert _ingresar(client, usuario.correo).status_code == 200


def test_restablecimiento_forzado_anula_la_clave_y_cierra_sesiones(client, sesion, hash_pruebas, admin, correos) -> None:
    cab, _ = admin
    usuario = _crear(sesion, hash_pruebas)
    sesion_abierta = _token(client, usuario.correo)

    assert client.post(f"/api/v1/admin/usuarios/{usuario.id}/forzar-restablecimiento", headers=cab).status_code == 200
    assert client.get("/api/v1/yo", headers=sesion_abierta).status_code == 401
    assert _ingresar(client, usuario.correo).status_code == 401
    destino, _, cuerpo = correos[-1]
    assert destino == usuario.correo
    token = re.search(r"restablecer=(\S+)", cuerpo).group(1)
    # La clave comprometida no se puede volver a elegir
    r = client.post("/api/v1/auth/restablecer", json={"token": token, "clave_nueva": CLAVE})
    assert r.status_code == 422 and r.json()["codigo"] == "CLAVE_REPETIDA"
    assert client.post("/api/v1/auth/restablecer", json={"token": token, "clave_nueva": "Segura-Nueva-2026"}).status_code == 200
    assert _ingresar(client, usuario.correo, "Segura-Nueva-2026").status_code == 200


def test_restablecimiento_forzado_informa_si_el_correo_no_salio(client, sesion, hash_pruebas, admin, monkeypatch) -> None:
    cab, _ = admin
    usuario = _crear(sesion, hash_pruebas)
    monkeypatch.setattr("app.core.correo.enviar", lambda *m: False)
    r = client.post(f"/api/v1/admin/usuarios/{usuario.id}/forzar-restablecimiento", headers=cab)
    assert r.status_code == 200 and r.json()["correo_enviado"] is False


def test_auditoria_visible_para_el_administrador_con_ip(client, sesion, hash_pruebas, admin) -> None:
    cab, _ = admin
    usuario = _crear(sesion, hash_pruebas)
    _ingresar(client, usuario.correo, "Otra-Clave-2026!")
    filas = client.get("/api/v1/admin/auditoria", params={"resultado": "FRACASO", "limite": 20}, headers=cab).json()
    fila = next(f for f in filas if f["usuario"] == usuario.nombre)
    assert fila["accion"] == "LOGIN_FALLIDO" and fila["ip"]


# --- Politica de respaldo ---------------------------------------------------------------------


def _modulo_respaldo(monkeypatch, tmp_path: Path) -> Any:
    ruta = Path(__file__).resolve().parent.parent / "respaldo" / "respaldo.py"
    if not ruta.exists():
        ruta = Path("/srv/respaldo/respaldo.py")
    for variable, valor in (("RESPALDOS_DIR", tmp_path / "respaldos"), ("ACTAS_DIR", tmp_path / "actas"), ("SMTP_HOST", "127.0.0.1"), ("SMTP_PORT", "1")):
        monkeypatch.setenv(variable, str(valor))
    spec = importlib.util.spec_from_file_location("respaldo_prueba", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_respaldo_copia_base_y_pdf_nuevos_y_conserva_siete(monkeypatch, tmp_path) -> None:
    respaldo = _modulo_respaldo(monkeypatch, tmp_path)
    (tmp_path / "actas").mkdir()
    (tmp_path / "actas" / "acta1.pdf").write_bytes(b"%PDF-1")

    def pg_dump_falso(argumentos, **_):
        Path(argumentos[-1].split("=", 1)[1]).write_bytes(b"volcado")
        return subprocess.CompletedProcess(argumentos, 0)

    monkeypatch.setattr(respaldo.subprocess, "run", pg_dump_falso)
    destino = tmp_path / "respaldos"
    destino.mkdir()
    for dia in range(1, 9):
        (destino / f"diaria_202601{dia:02d}_2330.tar.gz").write_bytes(b"x")

    primero = respaldo.copiar()
    assert primero["resultado"] == "EXITO" and primero["pdf_nuevos"] == 1
    with tarfile.open(destino / primero["archivo"]) as tar:
        assert sorted(tar.getnames()) == ["actas/acta1.pdf", "base.dump"]
    assert len(list(destino.glob("diaria_*.tar.gz"))) == 7
    assert json.loads((destino / "ultimo.json").read_text(encoding="utf-8"))["resultado"] == "EXITO"

    # El PDF ya copiado no se vuelve a copiar
    monkeypatch.setattr(respaldo, "datetime", type("Reloj", (), {"now": staticmethod(lambda zona=None: datetime(2099, 1, 1, 23, 30, tzinfo=zona))}))
    assert respaldo.copiar()["pdf_nuevos"] == 0


def test_respaldo_fallido_queda_registrado(monkeypatch, tmp_path) -> None:
    respaldo = _modulo_respaldo(monkeypatch, tmp_path)
    (tmp_path / "actas").mkdir()

    def pg_dump_caido(argumentos, **_):
        raise subprocess.CalledProcessError(1, argumentos, stderr="could not connect to server")

    monkeypatch.setattr(respaldo.subprocess, "run", pg_dump_caido)
    resultado = respaldo.copiar()
    assert resultado["resultado"] == "FRACASO" and "could not connect" in resultado["detalle"]
    assert list((tmp_path / "respaldos").glob("diaria_*.tar.gz")) == []


def test_respaldo_sin_espacio_no_detiene_el_servicio(monkeypatch, tmp_path) -> None:
    respaldo = _modulo_respaldo(monkeypatch, tmp_path)
    (tmp_path / "actas").mkdir()
    avisos: list[dict] = []
    monkeypatch.setattr(respaldo, "avisar", avisos.append)

    def sin_espacio(argumentos, **_):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(respaldo.subprocess, "run", sin_espacio)
    monkeypatch.setattr(respaldo.Path, "write_text", lambda *a, **k: sin_espacio(None))
    assert respaldo.copiar()["resultado"] == "FRACASO"
    assert [a["resultado"] for a in avisos] == ["FRACASO"]


def test_proxima_copia_a_las_23_30() -> None:
    from zoneinfo import ZoneInfo

    ruta = Path(__file__).resolve().parent.parent / "respaldo" / "respaldo.py"
    if not ruta.exists():
        ruta = Path("/srv/respaldo/respaldo.py")
    spec = importlib.util.spec_from_file_location("respaldo_hora", ruta)
    respaldo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(respaldo)
    zona = ZoneInfo("America/Argentina/Buenos_Aires")
    assert respaldo.proxima_ejecucion(datetime(2026, 11, 5, 10, 0, tzinfo=zona)) == datetime(2026, 11, 5, 23, 30, tzinfo=zona)
    assert respaldo.proxima_ejecucion(datetime(2026, 11, 5, 23, 45, tzinfo=zona)) == datetime(2026, 11, 6, 23, 30, tzinfo=zona)


def test_respaldos_visibles_para_el_administrador(client, admin, monkeypatch, tmp_path) -> None:
    cab, _ = admin
    monkeypatch.setattr(settings, "respaldos_dir", str(tmp_path))
    assert client.get("/api/v1/admin/respaldos", headers=cab).json() == {"ultimo": None, "copias": []}
    (tmp_path / "diaria_20261105_2330.tar.gz").write_bytes(b"x" * 4096)
    (tmp_path / "ultimo.json").write_text(json.dumps({"resultado": "EXITO", "archivo": "diaria_20261105_2330.tar.gz"}))
    datos = client.get("/api/v1/admin/respaldos", headers=cab).json()
    assert datos["ultimo"]["resultado"] == "EXITO"
    assert [c["archivo"] for c in datos["copias"]] == ["diaria_20261105_2330.tar.gz"]


# --- Diccionario de datos (Tablas 23 y 25) ----------------------------------------------------


def test_diccionario_patente_de_9_y_motivo_en_la_asignacion(client, sesion, hash_pruebas, base) -> None:
    mkt = _token(client, _crear(sesion, hash_pruebas, Rol.RESP_MKT_VENTAS).correo)
    patente = f"TF{next(_contador):04d}D"
    alta = {
        "vin": "1FTFW1E80PFA99901", "patente": f"{patente}EF0", "modelo": "Ranger", "version": "XLS",
        "circuito": "COMERCIAL", "id_sucursal": "SC01", "km_inicial": 10,
    }
    assert client.post("/api/v1/unidades", json=alta, headers=mkt).status_code == 422
    r = client.post("/api/v1/unidades", json={**alta, "patente": patente}, headers=mkt)
    assert r.status_code == 201, r.text
    id_unidad = r.json()["unidad"]["id"]
    r = client.post(
        f"/api/v1/unidades/{id_unidad}/asignaciones",
        json={"id_responsable": base.asesor.id, "id_sucursal": "SC01", "motivo": "Evento o lanzamiento"},
        headers=mkt,
    )
    assert r.status_code == 200, r.text
    filas = client.get(f"/api/v1/unidades/{id_unidad}/asignaciones", headers=mkt).json()
    assert filas[0]["motivo"] == "Evento o lanzamiento"
