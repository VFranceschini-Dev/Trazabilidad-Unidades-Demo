"""Restablecer la contraseña desde el enlace recibido por correo. Pantalla pública."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from cliente_api import detalle_error, post  # noqa: E402
from componentes.ui import FAVICON_RUTA, inyectar_estilos  # noqa: E402

st.set_page_config(page_title="Restablecer contraseña — DemoTrak", layout="centered", page_icon=FAVICON_RUTA)
inyectar_estilos()

token = st.session_state.get("token_restablecer")
if not token:
    st.switch_page("paginas/p1_inicio_sesion.py")

st.markdown('<div class="subtitulo"><strong>DemoTrak</strong></div>', unsafe_allow_html=True)
st.markdown('<div class="titulo-pagina">Restablecer contraseña</div>', unsafe_allow_html=True)
st.info(
    "Mínimo 10 caracteres, con mayúscula, minúscula y número. "
    "No puede contener su nombre ni su correo.",
    icon="ℹ️",
)

with st.form("restablecer_clave"):
    nueva = st.text_input("Nueva contraseña", type="password")
    confirmar = st.text_input("Repetir nueva contraseña", type="password")
    guardar = st.form_submit_button("Guardar contraseña", type="primary", use_container_width=True)

if guardar:
    if nueva != confirmar:
        st.error("Las contraseñas no coinciden.")
    else:
        estado, cuerpo = post("/auth/restablecer", {"token": token, "clave_nueva": nueva})
        if estado == 200:
            st.session_state.pop("token_restablecer", None)
            st.session_state.pop("token", None)
            st.session_state.pop("usuario", None)
            st.session_state["aviso_sesion"] = "Contraseña actualizada. Ingrese con la nueva contraseña."
            st.switch_page("paginas/p1_inicio_sesion.py")
        else:
            st.error(detalle_error(cuerpo))

if st.button("Volver al ingreso"):
    st.session_state.pop("token_restablecer", None)
    st.switch_page("paginas/p1_inicio_sesion.py")
