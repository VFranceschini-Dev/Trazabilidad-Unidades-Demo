"""Capturas de P1 a P10 y P12 con Playwright sobre los datos de la demo. Corre en el servicio `capturas`.

Solo navega e inicia sesion: no confirma ninguna operacion. Cada pantalla se abre con un usuario
que puede usarla, como en docs/guion_demo.md.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

WEB = os.environ.get("WEB_URL", "http://web:8501")
API = os.environ.get("API_URL", "http://api:8000/api/v1")
SALIDA = Path(os.environ.get("CAPTURAS_DIR", "/srv/capturas"))
OSCURO = os.environ.get("CAPTURAS_TEMA") == "oscuro"  # guarda el tema de cada usuario y lo restaura al final
ESPERA = 60_000
ESCRITORIO = {"width": 1280, "height": 1500}
CELULAR = {"width": 390, "height": 1300}
USUARIOS = {
    "admin": ("admin@demo.local", "DEMO_CLAVE_ADMIN", "DemoAdmin2026!"),
    "mkt": ("mkt@demo.local", "DEMO_CLAVE_MARKETING", "DemoMkt2026!"),
    "asesor": ("asesor@demo.local", "DEMO_CLAVE_ASESOR", "DemoAsesor2026!"),
    "posventa": ("posventa@demo.local", "DEMO_CLAVE_POSVENTA", "DemoPosventa2026!"),
    "administracion": ("administracion.usuario@demo.local", "DEMO_CLAVE_ADMINISTRACION", "DemoAdministracion2026!"),
    "gerencia": ("gerencia@demo.local", "DEMO_CLAVE_GERENCIA", "DemoGerencia2026!"),
}


def listo(pagina: Page) -> None:
    """Espera a que Streamlit termine de dibujar: el indicador de ejecucion desaparece."""
    pagina.wait_for_timeout(1_000)
    pagina.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden", timeout=ESPERA)
    pagina.wait_for_timeout(1_500)


def ingresar(pagina: Page, usuario: str) -> None:
    correo, variable, clave = USUARIOS[usuario]
    pagina.goto(WEB, timeout=ESPERA)
    pagina.get_by_label("Correo corporativo").first.fill(correo)
    pagina.get_by_label("Contraseña").fill(os.environ.get(variable) or clave)
    pagina.get_by_label("Contraseña").press("Enter")
    pagina.get_by_role("button", name="Cerrar sesión").wait_for(timeout=ESPERA)
    listo(pagina)
    pagina.locator('[data-testid="stToast"]').first.wait_for(state="hidden", timeout=ESPERA)  # no tapan la pantalla
    if OSCURO:
        alternar_tema(pagina)


def alternar_tema(pagina: Page) -> None:
    control = pagina.locator('[data-testid="stSidebarCollapsedControl"] button')
    if control.is_visible():  # en el celular el menu arranca cerrado
        control.click()
        pagina.wait_for_timeout(1_000)
    pagina.locator('[data-testid="stSidebar"]').get_by_text("Modo oscuro").click()
    listo(pagina)


def abrir(pagina: Page, opcion: str, texto: str | re.Pattern[str]) -> None:
    # El nombre puede terminar en la burbuja con la cantidad de alertas
    pagina.locator('[data-testid="stSidebar"]').get_by_role("button", name=re.compile(rf"^{opcion}( \d+)?$")).click()
    pagina.get_by_text(texto, exact=False).first.wait_for(timeout=ESPERA)
    listo(pagina)


def elegir(pagina: Page, rotulo: str, opcion: str) -> None:
    pagina.get_by_label(rotulo, exact=False).first.click()
    pagina.get_by_role("option", name=opcion).first.click()
    listo(pagina)


def guardar(pagina: Page, nombre: str) -> None:
    pagina.screenshot(path=SALIDA / f"{nombre}.png")
    print(f"== {nombre}.png")


def capturar() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        # El mapa de P3 necesita WebGL, que en un navegador sin ventana hay que habilitar
        navegador = p.chromium.launch(
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]
        )

        def sesion(tamano: dict[str, int] = ESCRITORIO) -> Page:
            return navegador.new_context(viewport=tamano, locale="es-AR").new_page()

        pagina = sesion({"width": 1280, "height": 900})
        pagina.goto(WEB, timeout=ESPERA)
        pagina.get_by_label("Correo corporativo").first.wait_for(timeout=ESPERA)
        listo(pagina)
        if OSCURO:  # esta sesion del navegador no ingresa: no guarda nada
            pagina.get_by_text("Modo oscuro").click()
            listo(pagina)
        guardar(pagina, "P1_inicio_sesion")

        pagina = sesion()
        ingresar(pagina, "gerencia")
        guardar(pagina, "P2_tablero")

        pagina = sesion()
        ingresar(pagina, "admin")
        abrir(pagina, "Administración", "Administración del sistema")
        guardar(pagina, "P12_administracion")

        pagina = sesion()
        ingresar(pagina, "mkt")
        abrir(pagina, "Unidades demo", "Buscar por patente")
        elegir(pagina, "Unidad", "AE005FG")
        pagina.wait_for_timeout(5_000)  # el fondo del mapa se descarga aparte
        guardar(pagina, "P3_ficha_historial")
        abrir(pagina, "Asignación", "Asignación")
        guardar(pagina, "P4_asignacion")
        abrir(pagina, "Alta de unidad", "Alta")
        guardar(pagina, "P8_alta_unidad")
        abrir(pagina, "Pase a venta y baja", "Controles previos")
        elegir(pagina, "Unidad", "AG007HI")
        guardar(pagina, "P10_pase_venta_baja")

        pagina = sesion()
        ingresar(pagina, "posventa")
        abrir(pagina, "Préstamos Posventa", "Préstamo por garantía")
        guardar(pagina, "P5_prestamo_garantia")
        abrir(pagina, "Alertas", "Alertas de gestión")
        guardar(pagina, "P9_alertas")

        pagina = sesion()
        ingresar(pagina, "administracion")
        abrir(pagina, "Infracciones", re.compile("Datos extraídos|No hay actas"))
        guardar(pagina, "P6_validacion_acta")

        pagina = sesion(CELULAR)
        ingresar(pagina, "asesor")
        if OSCURO:
            pagina.locator('[data-testid="stSidebarCollapseButton"] button').click()
            listo(pagina)
        guardar(pagina, "P7_registro_uso_movil")

        navegador.close()


def _pedir(metodo: str, ruta: str, cuerpo: dict[str, str], token: str = "") -> dict[str, str]:
    cabeceras = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
    pedido = urllib.request.Request(f"{API}{ruta}", json.dumps(cuerpo).encode(), cabeceras, method=metodo)
    with urllib.request.urlopen(pedido, timeout=30) as respuesta:
        return json.load(respuesta)


def temas_guardados() -> list[tuple[str, str]]:
    """Token y tema de cada usuario antes de empezar."""
    previos = []
    for correo, variable, clave in USUARIOS.values():
        sesion = _pedir("POST", "/auth/ingresar", {"correo": correo, "clave": os.environ.get(variable) or clave})
        previos.append((sesion["token"], sesion["usuario"]["tema"]))
    return previos


def restaurar_temas(previos: list[tuple[str, str]]) -> None:
    """Por la API, no por la pantalla: tiene que correr aunque falle una captura."""
    for token, tema in previos:
        _pedir("PUT", "/yo/tema", {"tema": tema}, token)
    print("== temas restaurados")


def main() -> None:
    previos = temas_guardados()  # ingresar en claro tambien guarda el modo de cada usuario
    try:
        capturar()
    finally:
        restaurar_temas(previos)


if __name__ == "__main__":
    main()
