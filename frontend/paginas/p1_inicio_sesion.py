"""P1. Inicio de sesión (HU-01). Réplica de referencia_pantallas/P1_inicio_sesion.png."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from cliente_api import detalle_error, post, put  # noqa: E402
from componentes.ui import FAVICON_RUTA, inyectar_estilos, selector_tema, tema_actual  # noqa: E402

st.set_page_config(page_title="Ingreso — DemoTrak", layout="centered", page_icon=FAVICON_RUTA)
inyectar_estilos()

# El enlace del correo entra por la raiz; el codigo sale de la barra de direcciones enseguida
if "restablecer" in st.query_params:
    st.session_state["token_restablecer"] = st.query_params["restablecer"]
    st.query_params.clear()
    st.switch_page("paginas/p11_restablecer_clave.py")

if st.session_state.get("token"):
    st.switch_page("paginas/p2_tablero.py")

st.markdown('<div class="titulo-pagina">DemoTrak</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitulo">Plataforma de gestión y trazabilidad de unidades demo</div>', unsafe_allow_html=True)
selector_tema()

aviso = st.session_state.pop("aviso_sesion", None)
if aviso:
    st.warning(aviso)

with st.form("formulario_ingreso"):
    correo = st.text_input("Correo corporativo", placeholder="asesor@demo.local")
    clave = st.text_input("Contraseña", type="password", placeholder="••••••••••")
    enviado = st.form_submit_button("Ingresar", use_container_width=True, type="primary")
    st.caption(
        "El menú y las acciones disponibles dependen del rol asignado al usuario "
        "(Ventas y Marketing, Posventa, Administración, Gerencia o Sistemas)."
    )

if enviado:
    if not correo or not clave:
        st.error("Complete correo y contraseña.")
    else:
        estado, cuerpo = post("/auth/ingresar", {"correo": correo, "clave": clave})
        if estado == 200 and isinstance(cuerpo, dict) and "token" in cuerpo:
            st.session_state["token"] = cuerpo["token"]
            st.session_state["usuario"] = cuerpo["usuario"]
            # Lo de una sesion anterior en esta pestaña (menu del rol, alertas ya avisadas) no vale para la nueva
            for clave_vieja in ("yo", "alertas_vistas", "clave_vencida"):
                st.session_state.pop(clave_vieja, None)
            # El modo que se ve al ingresar es el que queda
            if tema_actual() != cuerpo["usuario"]["tema"]:
                put("/yo/tema", {"tema": tema_actual()})
            if cuerpo.get("debe_cambiar_clave"):
                st.session_state["clave_vencida"] = cuerpo.get("clave_vencida", False)
                st.switch_page("paginas/p2_cambio_clave.py")
            elif cuerpo["usuario"]["rol"] == "ASESOR":
                st.switch_page("paginas/p7_registro_uso.py")
            else:
                st.switch_page("paginas/p2_tablero.py")
        elif estado == 423:
            st.error(detalle_error(cuerpo))
        elif estado == 401:
            st.error(detalle_error(cuerpo))
        else:
            st.error(detalle_error(cuerpo))

st.markdown("---")
st.caption("Recuperar contraseña · Datos ficticios de demostración (Ley 25.326)")
with st.expander("¿Olvidó su contraseña?"):
    with st.form("recuperar"):
        correo_rec = st.text_input("Correo corporativo", key="correo_recuperar")
        if st.form_submit_button("Enviar solicitud"):
            estado, cuerpo = post("/auth/recuperar", {"correo": correo_rec})
            if estado == 200:
                st.info("Si el correo existe, le enviamos un enlace válido por 30 minutos.")
            else:
                st.error(detalle_error(cuerpo))
