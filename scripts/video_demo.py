"""Graba el recorrido de la demo en video (3 a 5 minutos) con Playwright. Corre en el servicio `video`.

Sigue el recorrido de docs/guia_evaluacion.md: cada escena muestra un cartel con la pantalla y lo que se ve, para
narrarlo encima. A diferencia de capturas.py, opera de verdad (test drive, imputacion de un acta, prestamo con
danos): conviene correrlo sobre una demo recien creada o con una copia de la base.

Deja en /srv/video el recorrido en .webm y escenas.json con cada escena. El reloj del video de Playwright se atrasa
respecto del real, asi que cada escena pinta una marca de 6 px en la esquina superior izquierda con un gris propio
(10 + 18 x numero de escena): el segundo exacto de cada escena se lee despues en el video.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

WEB = os.environ.get("WEB_URL", "http://web:8501")
SALIDA = Path(os.environ.get("VIDEO_DIR", "/srv/video"))
ESPERA = 60_000
TAMANO = {"width": 1280, "height": 720}
AUTORA = os.environ.get("VIDEO_AUTORA", "")
CARTELES = os.environ.get("VIDEO_CARTELES", "1") != "0"  # con 0, la imagen queda limpia para el relato
USUARIOS = {
    "admin": ("admin@demo.local", "DEMO_CLAVE_ADMIN", "DemoAdmin2026!"),
    "mkt": ("mkt@demo.local", "DEMO_CLAVE_MARKETING", "DemoMkt2026!"),
    "asesor": ("asesor@demo.local", "DEMO_CLAVE_ASESOR", "DemoAsesor2026!"),
    "posventa": ("posventa@demo.local", "DEMO_CLAVE_POSVENTA", "DemoPosventa2026!"),
    "administracion": ("administracion.usuario@demo.local", "DEMO_CLAVE_ADMINISTRACION", "DemoAdministracion2026!"),
    "gerencia": ("gerencia@demo.local", "DEMO_CLAVE_GERENCIA", "DemoGerencia2026!"),
}

# Cartel inferior, portada y un puntero visible (el video sin ventana no dibuja el mouse)
SUPERPOSICION = """
(() => {
  const css = `
    #v-cartel { position: fixed; left: 50%; bottom: 18px; transform: translateX(-50%); z-index: 2147483646;
      max-width: 1000px; width: max-content; background: rgba(11,42,91,.94); color: #fff; border-radius: 14px;
      padding: 12px 20px 13px; font: 500 19px/1.35 "Segoe UI", "Inter", "DejaVu Sans", sans-serif;
      box-shadow: 0 10px 30px rgba(0,0,0,.28); pointer-events: none; transition: opacity .35s; }
    #v-cartel b { display: block; font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: #9CC2FF;
      margin-bottom: 3px; }
    #v-portada { position: fixed; inset: 0; z-index: 2147483647; display: flex; flex-direction: column;
      justify-content: center; padding: 0 110px; color: #fff; pointer-events: none;
      background: radial-gradient(circle at 80% 20%, #1D5FE0 0, #0B2A5B 55%, #071B3B 100%);
      font-family: "Segoe UI", "Inter", "DejaVu Sans", sans-serif; transition: opacity .5s; }
    #v-portada .e { color: #9CC2FF; font-weight: 700; letter-spacing: .12em; font-size: 15px; text-transform: uppercase; }
    #v-portada h1 { color: #fff !important; font-size: 52px; line-height: 1.1; margin: 14px 0 18px; font-weight: 800; letter-spacing: -.02em; }
    #v-portada p { font-size: 22px; margin: 4px 0; color: #DCE8FF; }
    #v-portada ul { font-size: 21px; color: #DCE8FF; margin: 18px 0 0; padding-left: 26px; line-height: 1.6; }
    #v-marca { position: fixed; left: 0; top: 0; width: 6px; height: 6px; z-index: 2147483647; pointer-events: none; }
    #v-puntero { position: fixed; z-index: 2147483645; width: 22px; height: 22px; margin: -11px 0 0 -11px;
      border-radius: 50%; background: rgba(29,95,224,.35); border: 2px solid rgba(29,95,224,.9);
      pointer-events: none; transition: left .25s ease, top .25s ease, transform .15s; left: -40px; top: -40px; }
    #v-puntero.clic { transform: scale(1.7); background: rgba(29,95,224,.55); }`;
  const crear = (id) => {
    let el = document.getElementById(id);
    if (!el) {
      if (!document.getElementById('v-estilo')) {
        const s = document.createElement('style'); s.id = 'v-estilo'; s.textContent = css; document.head.appendChild(s);
      }
      el = document.createElement('div'); el.id = id; document.body.appendChild(el);
    }
    return el;
  };
  window.__cartel = (etiqueta, texto) => {
    const el = crear('v-cartel');
    if (!texto) { el.style.opacity = 0; return; }
    el.innerHTML = (etiqueta ? `<b>${etiqueta}</b>` : '') + texto; el.style.opacity = 1;
  };
  window.__marca = (n) => { const g = Math.min(10 + 18 * n, 250); crear('v-marca').style.background = `rgb(${g},${g},${g})`; };
  window.__portada = (html) => {
    const el = crear('v-portada');
    if (!html) { el.style.opacity = 0; return; }
    el.innerHTML = html; el.style.opacity = 1;
  };
  addEventListener('mousemove', (e) => {
    const p = crear('v-puntero'); p.style.left = e.clientX + 'px'; p.style.top = e.clientY + 'px';
  }, true);
  addEventListener('mousedown', () => crear('v-puntero').classList.add('clic'), true);
  addEventListener('mouseup', () => setTimeout(() => crear('v-puntero').classList.remove('clic'), 150), true);
})();
"""


class Recorrido:
    def __init__(self, pagina: Page, inicio: float) -> None:
        self.p = pagina
        self.inicio = inicio
        self.escenas: list[dict[str, object]] = []

    # --- utilidades -------------------------------------------------------------------------------------------
    def pausa(self, segundos: float) -> None:
        self.p.wait_for_timeout(int(segundos * 1000))

    def listo(self) -> None:
        self.p.wait_for_timeout(700)
        self.p.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden", timeout=ESPERA)
        self.p.wait_for_timeout(600)

    def marcar(self, etiqueta: str, texto: str = "") -> None:
        segundo = round(time.monotonic() - self.inicio, 1)
        numero = len(self.escenas) + 1
        self.escenas.append({"marca": numero, "segundo_reloj": segundo, "pantalla": etiqueta, "cartel": texto})
        self.p.evaluate("(n) => window.__marca(n)", numero)
        print(f"== {segundo:6.1f}s  {etiqueta}")

    def escena(self, etiqueta: str, texto: str) -> None:
        self.marcar(etiqueta, re.sub("<[^>]+>", "", texto))
        if CARTELES:
            self.p.evaluate("([e, t]) => window.__cartel(e, t)", [etiqueta, texto])

    def cartel(self, etiqueta: str, texto: str) -> None:
        """Cambia el texto dentro de la misma escena."""
        if CARTELES:
            self.p.evaluate("([e, t]) => window.__cartel(e, t)", [etiqueta, texto])

    def portada(self, html: str | None) -> None:
        self.p.evaluate("(h) => window.__portada(h)", html)

    def clic(self, localizador) -> None:  # type: ignore[no-untyped-def]
        localizador.scroll_into_view_if_needed(timeout=ESPERA)
        caja = localizador.bounding_box()
        if caja:
            self.p.mouse.move(caja["x"] + caja["width"] / 2, caja["y"] + caja["height"] / 2, steps=12)
            self.pausa(0.35)
        localizador.click(timeout=ESPERA)
        self.listo()

    def escribir(self, rotulo: str, texto: str, retardo: int = 55) -> None:
        campo = self.p.get_by_label(rotulo, exact=False).first
        self.clic(campo)
        campo.press_sequentially(texto, delay=retardo)
        campo.press("Tab")
        self.listo()

    def elegir(self, rotulo: str, opcion: str | re.Pattern[str]) -> None:
        self.clic(self.p.get_by_label(rotulo, exact=False).first)
        self.pausa(0.6)
        self.p.get_by_role("option", name=opcion).first.click()
        self.listo()

    def boton(self, nombre: str | re.Pattern[str]) -> None:
        self.clic(self.p.get_by_role("button", name=nombre).first)

    def menu(self, opcion: str, texto: str | re.Pattern[str]) -> None:
        # El nombre puede terminar en la burbuja con la cantidad de alertas
        barra = self.p.locator('[data-testid="stSidebar"]')
        self.clic(barra.get_by_role("button", name=re.compile(rf"^{opcion}( \d+)?$")))
        self.p.get_by_text(texto, exact=False).first.wait_for(timeout=ESPERA)
        self.listo()

    def bajar(self, pasos: int = 4, cuanto: int = 160, pausa: float = 0.45) -> None:
        self.p.mouse.move(800, 380, steps=6)
        for _ in range(pasos):
            self.p.mouse.wheel(0, cuanto)
            self.pausa(pausa)

    def subir(self) -> None:
        self.p.mouse.move(800, 380, steps=4)
        self.p.mouse.wheel(0, -5000)
        self.pausa(0.6)

    def ingresar(self, usuario: str) -> None:
        correo, variable, clave = USUARIOS[usuario]
        self.p.get_by_label("Correo corporativo").first.wait_for(timeout=ESPERA)
        self.escribir("Correo corporativo", correo, 18)
        campo = self.p.get_by_label("Contraseña")
        campo.fill(os.environ.get(variable) or clave)
        self.pausa(0.4)
        campo.press("Enter")
        self.p.get_by_role("button", name="Cerrar sesión").wait_for(timeout=ESPERA)
        self.listo()

    def salir(self) -> None:
        self.subir()
        # Si la pagina todavia esta cargando, Streamlit puede descartar el clic: se reintenta
        for intento in range(3):
            self.clic(self.p.get_by_role("button", name="Cerrar sesión"))
            try:
                self.p.get_by_label("Correo corporativo").first.wait_for(timeout=20_000)
                break
            except Exception:
                if intento == 2:
                    raise
        self.listo()

    # --- escenas ----------------------------------------------------------------------------------------------
    def apertura(self) -> None:
        self.p.goto(WEB, timeout=ESPERA)
        self.p.get_by_label("Correo corporativo").first.wait_for(timeout=ESPERA)
        self.listo()
        autora = f"<p>{AUTORA}</p>" if AUTORA else ""
        self.portada(
            '<div class="e">Trabajo Final de Graduación · Licenciatura en Informática</div>'
            "<h1>DemoTrak<br>Trazabilidad de unidades demo</h1>"
            "<p>Prototipo funcional: asignación, uso comercial, préstamos, multas con GPS, alertas y pase a venta</p>"
            + autora
        )
        self.marcar("Portada")
        self.pausa(7)
        self.portada(None)
        self.pausa(0.6)

    def tablero(self) -> None:
        self.escena("P1 · Inicio de sesión", "Cada perfil ingresa con su correo corporativo. Empezamos con Gerencia.")
        self.ingresar("gerencia")
        self.escena(
            "P2 · Tablero del parque demo",
            "Estado de toda la flota: unidades por estado, multas pendientes, responsables y alertas abiertas.",
        )
        self.pausa(4.5)
        self.elegir("Circuito", "Comercial")
        self.pausa(1.5)
        self.cartel("P2 · Tablero del parque demo", "Los filtros por sucursal y circuito actualizan indicadores y tabla.")
        self.bajar(4)
        self.pausa(2)
        self.elegir("Abrir ficha de", re.compile("AE005FG"))
        self.boton("Abrir ficha")
        self.p.get_by_text("Historial", exact=False).first.wait_for(timeout=ESPERA)
        self.listo()
        self.escena(
            "P3 · Ficha e historial",
            "La ficha reúne datos, responsable actual y última posición GPS informada por Traccar.",
        )
        self.pausa(3)
        self.bajar(5, 170)
        self.cartel(
            "P3 · Ficha e historial",
            "El historial registra cada evento con fecha, usuario y origen. No se puede modificar ni borrar.",
        )
        self.pausa(4)
        self.salir()

    def test_drive(self) -> None:
        self.escena("P7 · Registro de uso comercial", "El asesor registra la salida de un test drive desde el celular.")
        self.ingresar("asesor")
        if self.p.get_by_label("Unidad", exact=True).count():
            self.elegir("Unidad", re.compile("AC003DE"))
        self.pausa(1)
        self.escribir("Cliente prospecto", "Lucía Benítez")
        self.escribir("Teléfono del prospecto", "3704 555-123")
        self.pausa(0.8)
        self.boton("Confirmar salida")
        self.cartel("P7 · Registro de uso comercial", "AC003DE pasa a EN USO, a cargo del asesor.")
        self.pausa(2.5)
        self.clic(self.p.get_by_role("tab", name="Regreso"))
        campo = self.p.get_by_label("Kilometraje de regreso")
        self.clic(campo)
        campo.fill(str(int(campo.input_value()) + 18))
        campo.press("Tab")
        self.listo()
        self.cartel("P7 · Registro de uso comercial", "Al regreso informa el kilometraje: la unidad vuelve a ASIGNADA.")
        self.boton("Confirmar regreso")
        self.pausa(2.5)
        self.salir()

    def multa(self) -> None:
        self.escena(
            "P6 · Validación de actas",
            "Las multas llegan por correo y se leen con OCR. Administración las valida junto al PDF original.",
        )
        self.ingresar("administracion")
        self.menu("Infracciones", "Abrir acta")
        self.elegir("Abrir acta", re.compile("2026-200025"))
        self.pausa(3)
        self.cartel("P6 · Validación de actas", "Cada dato leído muestra su confianza; debajo del 80 % se resalta para revisar.")
        self.bajar(3, 150)
        self.pausa(2.5)
        self.boton("Confirmar datos")
        self.p.get_by_text("Responsable sugerido").first.wait_for(timeout=ESPERA)
        self.listo()
        self.p.get_by_text("Responsable sugerido").first.scroll_into_view_if_needed()
        self.cartel(
            "P6 · Validación de actas",
            "Sugiere al responsable según quién tenía la unidad y lo contrasta con la posición GPS: Formosa, coincide.",
        )
        self.pausa(5)
        self.boton("Confirmar e imputar")
        self.cartel("P6 · Validación de actas", "La infracción queda imputada y se agrega al historial de la unidad.")
        self.pausa(3)
        self.salir()

    def prestamo(self) -> None:
        self.escena(
            "P5 · Préstamo por garantía",
            "Posventa reemplaza su planilla: entrega una unidad al cliente con su orden de reparación.",
        )
        self.ingresar("posventa")
        self.menu("Préstamos Posventa", "Préstamo por garantía")
        self.escribir("Orden de reparación", "OR-48213")
        self.escribir("Cliente (DNI / CUIT)", "30111222")
        self.escribir("Nombre del cliente", "Carlos Gómez")
        self.elegir("Unidad demo disponible", re.compile("AN014OP"))
        for item in ("Service al día", "Documentación y seguro", "Sin daños visibles", "Accesorios completos"):
            self.clic(self.p.get_by_text(item, exact=False).first)
        self.cartel("P5 · Préstamo por garantía", "El control previo es obligatorio antes de entregar la unidad.")
        self.pausa(1.5)
        self.boton("Confirmar entrega")
        self.pausa(2)
        self.subir()
        self.clic(self.p.get_by_role("tab", name="Devolución"))
        self.cartel("P5 · Préstamo por garantía", "En la devolución se registran kilometraje, combustible y daños.")
        self.clic(self.p.get_by_text("La unidad vuelve con daños").first)
        self.escribir("Estado de la unidad al devolverla", "Rayón en paragolpes trasero")
        self.boton("Confirmar devolución")
        self.pausa(2)
        self.menu("Alertas", "Alertas de gestión")
        self.escena(
            "P9 · Alertas de gestión",
            "La devolución con daños generó una alerta. Cada área cierra las suyas indicando la acción realizada.",
        )
        self.pausa(3)
        self.bajar(3, 150)
        self.pausa(3)
        self.salir()

    def marketing(self) -> None:
        self.escena("P4 · Asignación de unidad", "Marketing asigna unidades a sucursales y asesores.")
        self.ingresar("mkt")
        self.menu("Asignación", "Asignación")
        self.pausa(2)
        self.cartel(
            "P4 · Asignación de unidad",
            "Las reglas se controlan antes de confirmar: si no se cumplen, se explica el motivo y no se puede asignar.",
        )
        self.bajar(3, 150)
        self.pausa(3)
        self.menu("Pase a venta y baja", "Controles previos")
        self.elegir("Unidad", re.compile("AG007HI"))
        self.escena(
            "P10 · Pase a venta y baja",
            "AG007HI no puede pasar a venta: tiene un acta pendiente. El historial se conserva después de la baja.",
        )
        self.pausa(5)
        self.salir()

    def administracion(self) -> None:
        self.escena("P12 · Administración del sistema", "El administrador gestiona roles, cuentas y parámetros.")
        self.ingresar("admin")
        self.menu("Administración", "Administración del sistema")
        self.pausa(2.5)
        for pestana, texto in (
            ("Respaldos", "Copia diaria de la base y de los PDF, con su resultado."),
            ("Auditoría", "Cada ingreso y operación queda auditado con usuario, fecha y dirección IP."),
        ):
            self.clic(self.p.get_by_role("tab", name=pestana))
            self.cartel("P12 · Administración del sistema", texto)
            self.pausa(3)

    def cierre(self) -> None:
        self.p.evaluate("() => window.__cartel('', '')")
        self.portada(
            '<div class="e">DemoTrak · prototipo</div>'
            "<h1>Gracias</h1>"
            "<ul><li>Corre en Docker: API FastAPI, PostgreSQL, Streamlit, n8n y Traccar</li>"
            "<li>304 pruebas automatizadas</li>"
            "<li>Código fuente, guía de prueba e instructivo en el enlace del TFG</li></ul>"
        )
        self.marcar("Cierre")
        self.pausa(7)


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        navegador = p.chromium.launch(
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]
        )
        contexto = navegador.new_context(
            viewport=TAMANO, locale="es-AR", record_video_dir=str(SALIDA), record_video_size=TAMANO
        )
        contexto.add_init_script(SUPERPOSICION)
        pagina = contexto.new_page()
        recorrido = Recorrido(pagina, time.monotonic())
        try:
            recorrido.apertura()
            recorrido.tablero()
            recorrido.test_drive()
            recorrido.multa()
            recorrido.prestamo()
            recorrido.marketing()
            recorrido.administracion()
            recorrido.cierre()
        except Exception:
            pagina.screenshot(path=SALIDA / "error.png")
            raise
        finally:
            (SALIDA / "escenas.json").write_text(json.dumps(recorrido.escenas, ensure_ascii=False, indent=2), "utf-8")
            video = pagina.video
            contexto.close()
            if video:
                destino = SALIDA / "recorrido.webm"
                destino.unlink(missing_ok=True)
                Path(video.path()).rename(destino)
                print(f"== {destino}")
        navegador.close()


if __name__ == "__main__":
    main()
