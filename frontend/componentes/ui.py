"""Componentes visuales compartidos: estilos, menú lateral, chips, reglas y tablas."""

from __future__ import annotations

from datetime import date, datetime
from html import escape
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import streamlit as st

from cliente_api import get, post, put

# Celestes y azules vivos. Los textos sobre cada fondo mantienen contraste legible.
TEMAS = {
    "claro": {
        "fondo": "#FFFFFF", "superficie": "#FFFFFF", "barra": "#EDF6FF", "borde": "#D3E4F7", "sombra": "rgba(10,76,180,.08)",
        "texto": "#0B1F3A", "suave": "#4F6585", "titulo": "#0A4FCC",
        "primario": "#0A6CFF", "primario-hover": "#0857D1", "sobre-primario": "#FFFFFF", "acento": "#0A9BE0", "foco": "rgba(24,182,246,.3)",
        "activo-fondo": "#D6ECFF", "activo-texto": "#0A4FCC", "tabla-cabecera": "#EAF4FF",
        "campo": "#FFFFFF", "campo-borde": "#B7CEEA", "campo-off": "#EFF5FC",
        "verde": "#0E7C47", "verde-fondo": "#E1F7EC", "ambar": "#8F6400", "ambar-fondo": "#FFF4D6",
        "azul": "#0A4FCC", "azul-fondo": "#E0F0FF", "violeta": "#5A32C8", "violeta-fondo": "#EEE9FF",
        "gris": "#4F6585", "gris-fondo": "#E9EEF5", "rojo": "#C4261D", "rojo-fondo": "#FDE7E5",
    },
    "oscuro": {
        "fondo": "#1F2228", "superficie": "#2A2E36", "barra": "#25282F", "borde": "#3F4550", "sombra": "rgba(0,0,0,.25)",
        "texto": "#F0F3F8", "suave": "#B4BBC8", "titulo": "#6CC4FF",
        "primario": "#1A73F0", "primario-hover": "#3A8BFF", "sobre-primario": "#FFFFFF", "acento": "#38C6FF", "foco": "rgba(56,198,255,.3)",
        "activo-fondo": "#1D4374", "activo-texto": "#A8DCFF", "tabla-cabecera": "#343943",
        "campo": "#23262D", "campo-borde": "#535A67", "campo-off": "#333742",
        "verde": "#4ADE9B", "verde-fondo": "#1E3B2D", "ambar": "#FFCE5C", "ambar-fondo": "#42361A",
        "azul": "#7CC8FF", "azul-fondo": "#1F3B57", "violeta": "#B9A5FF", "violeta-fondo": "#352F57",
        "gris": "#B4BBC8", "gris-fondo": "#3A3F4A", "rojo": "#FF8A80", "rojo-fondo": "#4A2527",
    },
}

ESTILOS_RUTA = Path(__file__).resolve().parent.parent / "estilos.css"
RECURSOS = Path(__file__).resolve().parent.parent / "recursos"
FAVICON_RUTA = str(RECURSOS / "favicon.png")

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")

P2 = "paginas/p2_tablero.py"
P3 = "paginas/p3_ficha_historial.py"
P4 = "paginas/p4_asignacion.py"
P5 = "paginas/p5_prestamo_garantia.py"
P6 = "paginas/p6_infracciones.py"
P7 = "paginas/p7_registro_uso.py"
P8 = "paginas/p8_alta_unidad.py"
P9 = "paginas/p9_alertas.py"
P10 = "paginas/p10_pase_venta.py"

# Opciones construidas y las entradas de /yo (menu_permitido) que las habilitan.
# Las demás entradas de ese menú pertenecen a etapas siguientes y todavía no se muestran.
MENU = (
    ("Tablero", P2, {"Tablero", "Inicio"}),
    ("Unidades demo", P3, {"Unidades", "Mis unidades", "Service"}),
    ("Uso comercial", P7, {"Test drive"}),
    ("Préstamos Posventa", P5, {"Préstamos"}),
    ("Infracciones", P6, {"Infracciones"}),
    ("Asignación", P4, {"Asignaciones"}),
    ("Alta de unidad", P8, {"Altas"}),
    ("Pase a venta y baja", P10, {"Asignaciones"}),
    ("Alertas", P9, {"Alertas"}),
)

ROLES = {
    "ADMIN": "Administrador del sistema",
    "RESP_MKT_VENTAS": "Resp. Marketing y Ventas",
    "ASESOR": "Asesor comercial",
    "RESP_POSVENTA": "Resp. Posventa",
    "ADMINISTRACION": "Administración",
    "GERENCIA": "Gerencia",
}

NOMBRE_ALERTA = {
    "ROTACION_VENCIDA": "Rotación vencida",
    "PRESTAMO_DEMORADO": "Préstamo demorado",
    "SERVICE_PROXIMO": "Service próximo",
    "MULTA_POR_VENCER": "Multa por vencer",
    "ACTA_A_VALIDAR": "Acta a validar",
    "DEVOLUCION_CON_DANOS": "Devolución con daños",
    "SIN_RESPONSABLE": "Sin responsable",
}
COLOR_ALERTA = {
    "ROTACION_VENCIDA": "error",
    "PRESTAMO_DEMORADO": "error",
    "DEVOLUCION_CON_DANOS": "error",
    "SIN_RESPONSABLE": "error",
    "SERVICE_PROXIMO": "aviso",
    "MULTA_POR_VENCER": "aviso",
    "ACTA_A_VALIDAR": "info",
}

CHIPS = {
    "DISPONIBLE": ("DISPONIBLE", "verde"),
    "ASIGNADA": ("ASIGNADA", "azul"),
    "EN_USO": ("EN USO", "ámbar"),
    "EN_PRESTAMO": ("EN PRÉSTAMO", "violeta"),
    "EN_SERVICE": ("EN SERVICE", "gris"),
    "EN_VENTA": ("EN VENTA", "rojo"),
    "BAJA": ("BAJA", "oscuro"),
}


def tema_actual() -> str:
    return "oscuro" if st.session_state.get("tema") == "oscuro" else "claro"


def inyectar_estilos() -> None:
    if ESTILOS_RUTA.exists():
        variables = ";".join(f"--{nombre}:{valor}" for nombre, valor in TEMAS[tema_actual()].items())
        st.markdown(
            f"<style>:root{{{variables}}}{ESTILOS_RUTA.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True
        )


def _al_cambiar_tema() -> None:
    """Corre antes de redibujar: la pagina ya sale con el tema nuevo. Sin sesion, se guarda al ingresar."""
    tema = "oscuro" if st.session_state["interruptor_tema"] else "claro"
    st.session_state["tema"] = tema
    if st.session_state.get("token"):
        put("/yo/tema", {"tema": tema})
    else:
        st.session_state["tema_elegido"] = True


def selector_tema() -> None:
    st.toggle("Modo oscuro", value=tema_actual() == "oscuro", key="interruptor_tema", on_change=_al_cambiar_tema)


def rol_actual() -> str:
    return str(st.session_state.get("usuario", {}).get("rol", ""))


def menu_lateral(pagina_actual: str) -> None:
    """Menú común de las pantallas internas, según el rol que informa la API en /yo."""
    if "yo" not in st.session_state:
        estado, cuerpo = get("/yo")
        st.session_state["yo"] = cuerpo if estado == 200 else {}
    yo = st.session_state["yo"]
    permitido = set(yo.get("menu_permitido", []))
    usuario = st.session_state.get("usuario", {})

    with st.sidebar:
        st.markdown('<div class="sb-marca">Parque Demo</div>', unsafe_allow_html=True)
        st.markdown('<div class="sb-sub">Trazabilidad de unidades demo</div>', unsafe_allow_html=True)
        for etiqueta, pagina, entradas in MENU:
            if not permitido & entradas:
                continue
            actual = pagina == pagina_actual
            if st.button(etiqueta, use_container_width=True, type="primary" if actual else "secondary") and not actual:
                st.switch_page(pagina)
        st.divider()
        st.markdown(
            f'<div class="sb-usuario">Usuario: {escape(str(usuario.get("nombre", "")))}<br>'
            f'{escape(ROLES.get(rol_actual(), rol_actual()))}<br>'
            f'Sucursal: {escape(str(yo.get("sucursal_nombre") or "—"))}</div>',
            unsafe_allow_html=True,
        )
        selector_tema()
        if st.button("Cerrar sesión", use_container_width=True):
            post("/auth/salir")
            tema = tema_actual()
            st.session_state.clear()
            st.session_state["tema"] = tema
            st.switch_page("paginas/p1_inicio_sesion.py")


def descripcion_unidad(u: dict[str, Any]) -> str:
    km = f"{u['km_actual']:,}".replace(",", ".")
    return f"{u['patente']} · {u['modelo']} · {u.get('sucursal_nombre') or u['id_sucursal']} · {km} km"


def selector_unidad(unidades: list[dict[str, Any]], etiqueta: str, clave: str) -> dict[str, Any]:
    """Selector por patente y modelo; la unidad elegida se conserva entre pantallas."""
    por_id = {u["id"]: u for u in unidades}
    ids = list(por_id)
    guardada = st.session_state.get("unidad_id")
    indice = ids.index(guardada) if guardada in por_id else 0
    elegida = st.selectbox(etiqueta, ids, index=indice, key=clave, format_func=lambda i: descripcion_unidad(por_id[i]))
    st.session_state["unidad_id"] = elegida
    return por_id[elegida]


def titulo_seccion(texto: str) -> None:
    st.markdown(f'<div class="titulo-seccion">{escape(texto)}</div>', unsafe_allow_html=True)


def regla(texto: str, tipo: str = "ok") -> None:
    """Regla verificada con barra lateral: ok (verde), aviso (ámbar), info (azul) o error (rojo)."""
    st.markdown(f'<div class="regla regla-{tipo}">{escape(texto)}</div>', unsafe_allow_html=True)


def tabla(columnas: list[str], filas: list[list[str]]) -> None:
    encabezado = "".join(f"<th>{escape(c)}</th>" for c in columnas)
    cuerpo = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in fila) + "</tr>" for fila in filas)
    st.markdown(
        f'<table class="tabla-simple"><thead><tr>{encabezado}</tr></thead><tbody>{cuerpo}</tbody></table>',
        unsafe_allow_html=True,
    )


def chip_estado(estado: str) -> str:
    etiqueta, _color = CHIPS.get(estado, (estado, ""))
    return f'<span class="chip chip-{estado}">{etiqueta}</span>'


def _a_local(valor: str) -> datetime:
    dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    return dt.astimezone(ZONA)


def mostrar_fecha(valor: str | None) -> str:
    """Convierte un ISO UTC a America/Argentina/Buenos_Aires para mostrar."""
    if not valor:
        return "—"
    try:
        return _a_local(valor).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return valor


def mostrar_dia(valor: str | None) -> str:
    """Igual que mostrar_fecha, sin la hora."""
    if not valor:
        return "—"
    try:
        return _a_local(valor).strftime("%d/%m/%Y")
    except ValueError:
        return valor


def fecha_hora_diferida(clave: str) -> str | None:
    """Carga diferida: None registra el momento actual; si no, el instante elegido en ISO 8601."""
    if not st.checkbox("Registrar con otra fecha y hora", key=clave):
        return None
    ahora = datetime.now(ZONA)
    col_dia, col_hora = st.columns(2)
    dia: date = col_dia.date_input("Fecha", value=ahora.date(), max_value=ahora.date(), format="DD/MM/YYYY", key=f"{clave}_dia")
    hora = col_hora.time_input("Hora", value=ahora.time().replace(second=0, microsecond=0), key=f"{clave}_hora")
    return datetime.combine(dia, hora, ZONA).isoformat()


def hoy() -> str:
    return datetime.now(ZONA).strftime("%d/%m/%Y")
