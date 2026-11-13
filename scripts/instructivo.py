"""Genera el PDF unico para leer sin herramientas de Markdown. Corre en el servicio `instructivo` (Playwright).

INSTRUCTIVO_DemoTrak.pdf: la guia para quienes evaluan el TFG y, como anexo, el guion y la navegacion.
"""

from __future__ import annotations

import html
import re
from datetime import date
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
DOCUMENTOS = [
    (
        "INSTRUCTIVO_DemoTrak.pdf",
        "Instructivo: puesta en marcha, prueba de cada pantalla, guion de recorrido y navegación",
        [
            ("Guía de evaluación y puesta en marcha", RAIZ / "docs" / "guia_evaluacion.md", RAIZ / "docs"),
            ("Anexo: guion de la demo", RAIZ / "docs" / "guion_demo.md", RAIZ / "docs"),
            ("Anexo: navegación por pantallas", RAIZ / "docs" / "navegacion.md", RAIZ / "docs"),
        ],
    ),
]

ESTILO = """
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=JetBrains+Mono:wght@400&display=swap");
@page { size: A4; margin: 22mm 18mm 20mm; }
* { box-sizing: border-box; }
body { font-family: "Inter", "DejaVu Sans", sans-serif; color: #0F1B2D; font-size: 10.5pt; line-height: 1.55; }
.portada { height: 245mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }
.portada .etiqueta { color: #1D5FE0; font-weight: 700; letter-spacing: .08em; font-size: 10pt; }
.portada h1 { font-size: 30pt; line-height: 1.15; margin: 10px 0 14px; letter-spacing: -0.02em; border: 0; }
.portada p { color: #5B6B82; font-size: 12pt; margin: 4px 0; }
.portada .caja { margin-top: 36px; padding: 18px 22px; border-radius: 12px; background: #EEF5FF; border-left: 5px solid #1D5FE0; color: #1B2F4E; }
.indice { page-break-after: always; }
.indice h2 { margin-top: 0; }
.indice ol { padding-left: 20px; font-size: 12pt; } .indice li { margin: 8px 0; }
.parte { page-break-before: always; }
.parte > .rotulo { color: #1D5FE0; font-weight: 700; letter-spacing: .08em; font-size: 9pt; text-transform: uppercase; }
h1 { font-size: 20pt; margin: 4px 0 14px; padding-bottom: 8px; border-bottom: 2px solid #DCE4EE; letter-spacing: -0.01em; }
h2 { font-size: 14pt; color: #0B2A5B; margin: 22px 0 8px; page-break-after: avoid; }
h3 { font-size: 12pt; margin: 16px 0 6px; page-break-after: avoid; }
p, li { text-align: left; }
a { color: #1D5FE0; text-decoration: none; }
code { font-family: "JetBrains Mono", "DejaVu Sans Mono", monospace; font-size: 9pt; background: #F1F4F8; padding: 1px 5px; border-radius: 4px; }
pre { background: #0B2A5B; color: #E8F0FF; padding: 12px 14px; border-radius: 10px; overflow-wrap: anywhere; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; color: inherit; padding: 0; font-size: 8.8pt; }
table { width: 100%; border-collapse: collapse; margin: 10px 0 14px; font-size: 9.3pt; page-break-inside: avoid; }
th { background: #0B2A5B; color: #fff; text-align: left; padding: 6px 8px; font-weight: 600; }
td { padding: 6px 8px; border-bottom: 1px solid #E6ECF3; vertical-align: top; }
tr:nth-child(even) td { background: #F8FAFD; }
img { display: block; max-width: 100%; max-height: 150mm; margin: 10px auto; border: 1px solid #DCE4EE; border-radius: 8px; }
blockquote { margin: 10px 0; padding: 8px 14px; border-left: 4px solid #7CC4FA; background: #EEF7FF; color: #1B2F4E; }
"""


def a_html(ruta: Path, base: Path) -> str:
    texto = ruta.read_text(encoding="utf-8")
    if ruta.name == "navegacion.md":  # las capturas ya estan en la guia de evaluacion
        texto = re.sub(r"^!\[.*?\]\(.*?\)\s*$", "", texto, flags=re.M)
    cuerpo = markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])
    # Las imagenes se resuelven desde la carpeta del documento
    return re.sub(r'<img alt="([^"]*)" src="([^"]+)"', lambda m: f'<img alt="{m.group(1)}" src="{(base / m.group(2)).as_uri()}"', cuerpo)


def generar(nombre_pdf: str, subtitulo: str, partes: list[tuple[str, Path, Path]]) -> None:
    salida = RAIZ / nombre_pdf
    varias = len(partes) > 1
    partes_html = "".join(
        f'<section class="parte">{f"<div class=rotulo>Parte {i}</div>" if varias else ""}{a_html(ruta, base)}</section>'
        for i, (_, ruta, base) in enumerate(partes, 1)
    )
    if varias:
        indice = "".join(f"<li>{html.escape(nombre)}</li>" for nombre, _, _ in partes)
    else:  # un solo documento: el indice son sus apartados
        indice = "".join(f"<li>{html.escape(re.sub(r'^[0-9]+[.] ', '', h))}</li>" for h in re.findall(r"^## (.+)$", partes[0][1].read_text(encoding="utf-8"), re.M))
    documento = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{ESTILO}</style></head><body>
<section class="portada">
  <div class="etiqueta">TRABAJO FINAL DE GRADO · PROTOTIPADO TECNOLÓGICO</div>
  <h1>Plataforma Web para la Gestión y Trazabilidad de Unidades Demo en Concesionarias</h1>
  <p>{html.escape(subtitulo)}</p>
  <p>Licenciatura en Informática · Universidad Siglo 21</p>
  <div class="caja">Todos los datos de la demo son ficticios. Documento generado a partir de
  {", ".join(ruta.relative_to(RAIZ).as_posix() for _, ruta, _ in partes)} del paquete, el {date.today():%d/%m/%Y}.</div>
</section>
<section class="indice"><h2>Contenido</h2><ol>{indice}</ol></section>
{partes_html}
</body></html>"""
    temporal = RAIZ / f".{salida.stem.lower()}.html"
    temporal.write_text(documento, encoding="utf-8")
    try:
        with sync_playwright() as p:
            navegador = p.chromium.launch()
            pagina = navegador.new_page()
            pagina.goto(temporal.as_uri(), wait_until="networkidle")
            pagina.evaluate("document.fonts.ready")
            pagina.pdf(
                path=str(salida), format="A4", print_background=True, prefer_css_page_size=True,
                display_header_footer=True, header_template="<span></span>",
                footer_template='<div style="width:100%;font-size:8pt;color:#8A98AC;text-align:right;padding-right:18mm">'
                '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
            )
            navegador.close()
    finally:
        temporal.unlink(missing_ok=True)
    print(f"== {salida.name} generado")


def main() -> None:
    for nombre_pdf, subtitulo, partes in DOCUMENTOS:
        generar(nombre_pdf, subtitulo, partes)


if __name__ == "__main__":
    main()
