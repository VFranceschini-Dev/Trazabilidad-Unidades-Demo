"""API de consulta para las pantallas: listados, catalogos, altas recientes y motivo."""

from __future__ import annotations

import itertools
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.identidad.models import Rol, Usuario

CLAVE = "Demo-Pruebas-2026!"
_contador = itertools.count(1)


def _cabeceras(client: Any, sesion: Session, hash_pruebas: str, rol: Rol, sucursal: str = "SC01") -> dict[str, str]:
    n = next(_contador)
    usuario = Usuario(
        legajo=f"6{n:04d}",
        correo=f"consulta{n}@pruebas.local",
        nombre=f"Consulta {n}",
        rol=rol,
        id_sucursal=sucursal,
        hash_clave=hash_pruebas,
    )
    sesion.add(usuario)
    sesion.commit()
    r = client.post("/api/v1/auth/ingresar", json={"correo": usuario.correo, "clave": CLAVE})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _alta(client: Any, cabeceras: dict[str, str], **extra: Any) -> dict[str, Any]:
    n = next(_contador)
    cuerpo = {
        "vin": f"1FTFW1E80PFC{n:05d}",
        "patente": f"CS{n:04d}Q",
        "modelo": "Ranger",
        "version": "XLS",
        "circuito": "COMERCIAL",
        "id_sucursal": "SC01",
        "km_inicial": 50,
        **extra,
    }
    r = client.post("/api/v1/unidades", json=cuerpo, headers=cabeceras)
    assert r.status_code == 201, r.text
    return r.json()["unidad"]


def test_listado_exige_token(client) -> None:
    assert client.get("/api/v1/unidades").status_code == 401


def test_listado_busca_por_patente_y_vin_sin_distinguir_mayusculas(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _alta(client, cab)
    for texto in (unidad["patente"].lower(), unidad["vin"][-8:].lower()):
        filas = client.get("/api/v1/unidades", params={"q": texto}, headers=cab).json()
        assert [f["id"] for f in filas] == [unidad["id"]]
        assert filas[0]["sucursal_nombre"] == "Casa Central"


def test_listado_filtra_por_estados_y_circuito(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _alta(client, cab)
    params = {"estado": ["DISPONIBLE", "ASIGNADA"], "circuito": "COMERCIAL"}
    assert unidad["id"] in [f["id"] for f in client.get("/api/v1/unidades", params=params, headers=cab).json()]
    for otro in ({"estado": "BAJA"}, {"circuito": "POSVENTA"}):
        assert unidad["id"] not in [f["id"] for f in client.get("/api/v1/unidades", params=otro, headers=cab).json()]


def test_altas_recientes_primero_la_ultima(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    primera, segunda = _alta(client, cab), _alta(client, cab)
    filas = client.get("/api/v1/unidades/recientes", params={"limite": 2}, headers=cab).json()
    assert [f["id"] for f in filas] == [segunda["id"], primera["id"]]
    assert filas[0]["origen"] == "WEB"


def test_alta_guarda_proximo_service(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    assert _alta(client, cab, km_proximo_service=10000)["km_proximo_service"] == 10000


def test_limite_rotacion_segun_circuito(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    for circuito, meses in (("COMERCIAL", 6), ("POSVENTA", 12)):
        r = client.get("/api/v1/unidades/limite-rotacion", params={"circuito": circuito}, headers=cab)
        assert r.json()["meses"] == meses


def test_catalogos(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    assert {"codigo": "SC02", "nombre": "Formosa"} in client.get("/api/v1/sucursales", headers=cab).json()
    responsables = client.get("/api/v1/responsables", headers=cab).json()
    assert base.asesor.id in [r["id"] for r in responsables]
    # HU-03.3: el inactivo aparece para poder advertir la inconsistencia
    assert base.inactivo.id in [r["id"] for r in responsables if not r["activo"]]
    assert base.mkt.id not in [r["id"] for r in responsables]


def test_asignar_guarda_motivo_y_aparece_en_asignaciones(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _alta(client, cab)
    r = client.post(
        f"/api/v1/unidades/{unidad['id']}/asignaciones",
        json={"id_responsable": base.asesor.id, "id_sucursal": "SC01", "motivo": "Demanda de la zona"},
        headers=cab,
    )
    assert r.status_code == 200, r.text
    assert r.json()["evento"]["datos"]["motivo"] == "Demanda de la zona"
    filas = client.get(f"/api/v1/unidades/{unidad['id']}/asignaciones", headers=cab).json()
    assert len(filas) == 1
    assert filas[0]["responsable_nombre"] == base.asesor.nombre
    assert filas[0]["motivo"] == "Demanda de la zona"  # Tabla 25: motivo en la asignacion
    assert filas[0]["fecha_hasta"] is None
    # La asignacion quedo grabada: la ficha la ve en una consulta posterior
    ficha = client.get(f"/api/v1/unidades/{unidad['id']}", headers=cab).json()
    assert ficha["unidad"]["estado_actual"] == "ASIGNADA"
    assert ficha["responsable_actual"]["identificador"] == base.asesor.id


def _unidad_asignada(client: Any, cab: dict[str, str], base: Any) -> dict[str, Any]:
    unidad = _alta(client, cab)
    r = client.post(
        f"/api/v1/unidades/{unidad['id']}/asignaciones",
        json={"id_responsable": base.asesor.id, "id_sucursal": "SC01"},
        headers=cab,
    )
    assert r.status_code == 200, r.text
    return unidad


def test_reasignar_cierra_la_anterior_y_persiste(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _unidad_asignada(client, cab, base)
    r = client.post(
        f"/api/v1/unidades/{unidad['id']}/reasignar",
        json={"id_responsable": base.asesor2.id, "id_sucursal": "SC02"},
        headers=cab,
    )
    assert r.status_code == 200, r.text
    filas = client.get(f"/api/v1/unidades/{unidad['id']}/asignaciones", headers=cab).json()
    assert [f["responsable_nombre"] for f in filas] == [base.asesor2.nombre, base.asesor.nombre]
    assert filas[0]["fecha_hasta"] is None
    assert filas[1]["fecha_hasta"] is not None
    ficha = client.get(f"/api/v1/unidades/{unidad['id']}", headers=cab).json()
    assert ficha["unidad"]["id_sucursal"] == "SC02"


def test_liberar_vuelve_a_disponible_y_persiste(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _unidad_asignada(client, cab, base)
    assert client.post(f"/api/v1/unidades/{unidad['id']}/liberar", json={}, headers=cab).status_code == 200
    ficha = client.get(f"/api/v1/unidades/{unidad['id']}", headers=cab).json()
    assert ficha["unidad"]["estado_actual"] == "DISPONIBLE"
    assert ficha["responsable_actual"] is None
    filas = client.get(f"/api/v1/unidades/{unidad['id']}/asignaciones", headers=cab).json()
    assert filas[0]["fecha_hasta"] is not None


def test_ingreso_y_fin_de_service_persisten(client, sesion, hash_pruebas, base) -> None:
    """Tabla 30: solo Posventa registra el service, tambien el de una unidad comercial."""
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    pos = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_POSVENTA)
    unidad = _alta(client, cab)
    ruta = f"/api/v1/unidades/{unidad['id']}"
    assert client.post(f"{ruta}/service/ingreso", json={}, headers=cab).status_code == 403
    para_service = [u["id"] for u in client.get("/api/v1/unidades/para-service", headers=pos).json()]
    assert unidad["id"] in para_service
    assert client.post(f"{ruta}/service/ingreso", json={}, headers=pos).status_code == 200
    assert client.get(ruta, headers=cab).json()["unidad"]["estado_actual"] == "EN_SERVICE"
    r = client.post(f"{ruta}/service/fin", json={"km": 900, "proximo_service_km": 10900}, headers=pos)
    assert r.status_code == 200, r.text
    datos = client.get(ruta, headers=cab).json()["unidad"]
    assert (datos["estado_actual"], datos["km_actual"], datos["km_proximo_service"]) == ("DISPONIBLE", 900, 10900)


def test_operacion_rechazada_no_deja_rastros(client, sesion, hash_pruebas, base) -> None:
    """Responsable de otra sucursal (HU-03.3): 409 y la unidad sigue DISPONIBLE, sin evento."""
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _alta(client, cab)
    r = client.post(
        f"/api/v1/unidades/{unidad['id']}/asignaciones",
        json={"id_responsable": base.asesor2.id, "id_sucursal": "SC01"},
        headers=cab,
    )
    assert r.status_code == 409
    assert r.json()["detalle"]["estado_actual"] == "DISPONIBLE"
    eventos = client.get(f"/api/v1/unidades/{unidad['id']}/historial", headers=cab).json()["eventos"]
    assert [e["tipo_evento"] for e in eventos] == ["ALTA"]


def test_asesor_no_puede_asignar_ni_liberar(client, sesion, hash_pruebas, base) -> None:
    cab_mkt = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _alta(client, cab_mkt)
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.ASESOR)
    for ruta, cuerpo in (
        ("asignaciones", {"id_responsable": base.asesor.id, "id_sucursal": "SC01"}),
        ("liberar", {}),
    ):
        assert client.post(f"/api/v1/unidades/{unidad['id']}/{ruta}", json=cuerpo, headers=cab).status_code == 403


def test_hu02_3_alta_informa_los_campos_faltantes(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    n = next(_contador)
    cuerpo = {"vin": f"1FTFW1E80PFC{n:05d}", "patente": f"CS{n:04d}Q", "modelo": "Ranger", "version": "XLS"}
    r = client.post("/api/v1/unidades", json=cuerpo, headers=cab)
    assert r.status_code == 422
    assert r.json()["mensaje"] == "Faltan campos obligatorios."
    assert set(r.json()["detalle"]["campos"]) == {"circuito", "id_sucursal", "km_inicial"}


def test_hu07_1_y_2_ficha_e_historial_completos(client, sesion, hash_pruebas, base) -> None:
    cab = _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS)
    unidad = _alta(client, cab, km_proximo_service=10000)
    ruta = f"/api/v1/unidades/{unidad['id']}"
    r = client.post(f"{ruta}/asignaciones", json={"id_responsable": base.asesor.id, "id_sucursal": "SC01"}, headers=cab)
    assert r.status_code == 200, r.text
    ficha = client.get(ruta, headers=cab).json()
    assert ficha["responsable_actual"]["identificador"] == base.asesor.id
    datos = ficha["unidad"]
    assert (datos["estado_actual"], datos["km_actual"], datos["km_proximo_service"]) == ("ASIGNADA", 50, 10000)
    assert datos["fecha_limite_rotacion"] is not None
    eventos = client.get(f"{ruta}/historial", headers=cab).json()["eventos"]
    assert [e["tipo_evento"] for e in eventos] == ["ASIGNACION", "ALTA"]  # el mas reciente primero
    assert all(e["fecha_hora"] and e["usuario_nombre"] and e["origen"] == "WEB" for e in eventos)


@pytest.mark.parametrize("rol", [Rol.ADMIN, Rol.GERENCIA])
def test_tabla30_administrador_y_gerencia_no_operan_unidades(client, sesion, hash_pruebas, base, rol) -> None:
    unidad = _alta(client, _cabeceras(client, sesion, hash_pruebas, Rol.RESP_MKT_VENTAS))
    cab = _cabeceras(client, sesion, hash_pruebas, rol)
    ruta = f"/api/v1/unidades/{unidad['id']}"
    n = next(_contador)
    alta = {
        "vin": f"1FTFW1E80PFC{n:05d}", "patente": f"CS{n:04d}Q", "modelo": "Ranger", "version": "XLS",
        "circuito": "COMERCIAL", "id_sucursal": "SC01", "km_inicial": 50,
    }
    assert client.post("/api/v1/unidades", json=alta, headers=cab).status_code == 403  # valida los datos antes que el rol
    for destino in (
        f"{ruta}/asignaciones", f"{ruta}/liberar", f"{ruta}/service/ingreso", f"{ruta}/pase-venta",
        f"{ruta}/baja", "/api/v1/usos/salida", "/api/v1/prestamos",
    ):
        assert client.post(destino, json={}, headers=cab).status_code == 403, destino
    assert client.get(ruta, headers=cab).status_code == 200  # consultar, si puede
