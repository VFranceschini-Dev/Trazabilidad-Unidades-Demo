"""P12. Administración del sistema (Tabla 30 del TFG).

El administrador configura los parámetros, asigna roles, desbloquea cuentas, fuerza el
restablecimiento de una contraseña y supervisa los respaldos. No opera sobre las unidades.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from cliente_api import SesionVencida, detalle_error, get, post, put  # noqa: E402
from componentes.ui import (  # noqa: E402
    FAVICON_RUTA,
    P12,
    ROLES,
    inyectar_estilos,
    menu_lateral,
    mostrar_fecha,
    regla,
    rol_actual,
    tabla,
    titulo_seccion,
)

st.set_page_config(page_title="Administración — DemoTrak", layout="wide", page_icon=FAVICON_RUTA)
inyectar_estilos()

if not st.session_state.get("token"):
    st.switch_page("paginas/p1_inicio_sesion.py")

CIRCUITOS = {"COMERCIAL": "comercial", "POSVENTA": "posventa"}


def resultado(estado: int, cuerpo: Any, exito: str) -> None:
    if estado == 200:
        st.toast(exito)
        st.rerun()
    st.error(detalle_error(cuerpo))


def consultar(ruta: str, params: dict[str, Any] | None = None) -> Any:
    """Los datos de la API, o None si respondió con error (ya mostrado en pantalla)."""
    estado, cuerpo = get(ruta, params)
    if estado != 200:
        st.error(detalle_error(cuerpo))
        return None
    return cuerpo


def pestana_usuarios() -> None:
    usuarios = consultar("/admin/usuarios")
    if usuarios is None:
        return
    with st.container(border=True):
        titulo_seccion("Usuarios sincronizados desde el DMS")
        tabla(
            ["Nombre", "Correo", "Rol", "Sucursal", "Estado"],
            [
                [
                    u["nombre"],
                    u["correo"],
                    ROLES.get(u["rol"], u["rol"]) + (" (fijado)" if u["rol_fijado"] else ""),
                    u.get("id_sucursal") or "—",
                    "Baja" if not u["activo"] else f"Bloqueada hasta {mostrar_fecha(u['bloqueado_hasta'])}" if u["bloqueado_hasta"] else "Activa",
                ]
                for u in usuarios
            ],
        )

    por_id = {u["id"]: u for u in usuarios}
    propio = st.session_state.get("usuario", {}).get("id")
    with st.container(border=True):
        titulo_seccion("Acciones sobre una cuenta")
        elegido = st.selectbox(
            "Usuario", list(por_id), format_func=lambda i: f"{por_id[i]['nombre']} · {por_id[i]['correo']}", key="p12_usuario"
        )
        u = por_id[elegido]
        col_rol, col_cuenta = st.columns(2, gap="medium")

        with col_rol:
            roles = list(ROLES)
            nuevo = st.selectbox(
                "Rol", roles, index=roles.index(u["rol"]) if u["rol"] in roles else 0,
                format_func=lambda r: ROLES[r], key=f"p12_rol_{elegido}", disabled=elegido == propio,
            )
            if st.button("Asignar rol", type="primary", disabled=elegido == propio or nuevo == u["rol"], use_container_width=True):
                resultado(*put(f"/admin/usuarios/{elegido}/rol", {"rol": nuevo}), "Rol asignado.")
            st.caption(
                "Su propio rol lo cambia otro administrador."
                if elegido == propio
                else "El rol queda fijado: la sincronización con el DMS ya no lo cambia. Se cierran las sesiones abiertas."
            )

        with col_cuenta:
            if st.button("Desbloquear cuenta", disabled=not u["bloqueado_hasta"], use_container_width=True):
                resultado(*post(f"/admin/usuarios/{elegido}/desbloquear"), "Cuenta desbloqueada.")
            confirmar = st.checkbox(
                "Confirmo que la cuenta puede estar comprometida", key=f"p12_confirmar_{elegido}", disabled=not u["activo"]
            )
            if st.button("Forzar restablecimiento", disabled=not (confirmar and u["activo"]), use_container_width=True):
                estado, cuerpo = post(f"/admin/usuarios/{elegido}/forzar-restablecimiento")
                if estado == 200 and not cuerpo["correo_enviado"]:
                    st.warning("La contraseña quedó anulada, pero no se pudo enviar el correo. Repita la acción cuando el correo funcione.")
                else:
                    resultado(estado, cuerpo, "Contraseña anulada: la persona recibió un enlace para elegir otra.")
            st.caption("Anula la contraseña, cierra todas las sesiones y envía un enlace de 30 minutos al correo.")


def pestana_parametros() -> None:
    parametros = consultar("/admin/parametros")
    if parametros is None:
        return
    with st.container(border=True):
        titulo_seccion("Parámetros del sistema")
        st.caption("Los cambios rigen para lo que se registre desde ahora: no se recalculan fechas ya guardadas.")
        for p in parametros:
            rotulo = p["nombre"] + (f" · circuito {CIRCUITOS.get(p['circuito'], p['circuito'])}" if p["circuito"] else "")
            col_valor, col_boton = st.columns([3, 1], vertical_alignment="bottom")
            valor = col_valor.number_input(
                rotulo, min_value=p["minimo"], max_value=p["maximo"], value=int(p["valor"]), step=1, key=f"p12_param_{p['id']}"
            )
            if col_boton.button("Guardar", key=f"p12_guardar_{p['id']}", disabled=valor == int(p["valor"]), use_container_width=True):
                resultado(*put(f"/admin/parametros/{p['id']}", {"valor": int(valor)}), "Parámetro actualizado.")


def pestana_respaldos() -> None:
    datos = consultar("/admin/respaldos")
    if datos is None:
        return
    with st.container(border=True):
        titulo_seccion("Copia diaria (23:30)")
        ultimo = datos.get("ultimo")
        if ultimo is None:
            regla("Todavía no hay copias: el contenedor de respaldo hace la primera al arrancar.", "aviso")
        elif ultimo.get("resultado") == "EXITO":
            regla(
                f"Última copia correcta: {mostrar_fecha(ultimo['fecha'])} · {ultimo['archivo']} · "
                f"{ultimo['tamano_kb']} KB · {ultimo['pdf_nuevos']} PDF nuevos",
            )
        else:
            regla(f"La última copia falló ({mostrar_fecha(ultimo.get('fecha'))}): {ultimo.get('detalle', 'sin detalle')}", "error")
        if datos["copias"]:
            tabla(
                ["Archivo", "Fecha", "Tamaño"],
                [[c["archivo"], mostrar_fecha(c["fecha"]), f"{c['tamano_kb']} KB"] for c in datos["copias"]],
            )
        st.caption(
            "Se conservan siete copias diarias y el resultado de cada una llega por correo al área de Sistemas. "
            "La copia semanal de la máquina virtual y la copia en otra sede son del entorno real."
        )


def pestana_auditoria() -> None:
    solo_fallidos = st.toggle("Solo operaciones fallidas", key="p12_fallidos")
    filas = consultar("/admin/auditoria", {"limite": 50, **({"resultado": "FRACASO"} if solo_fallidos else {})})
    if filas is None:
        return
    with st.container(border=True):
        titulo_seccion("Últimos 50 registros de auditoría")
        tabla(
            ["Fecha", "Usuario", "Acción", "Recurso", "IP", "Resultado"],
            [
                [mostrar_fecha(f["fecha"]), f.get("usuario") or "—", f["accion"], f["recurso"], f.get("ip") or "—", f["resultado"]]
                for f in filas
            ],
        )


try:
    menu_lateral(P12)
    st.markdown('<div class="titulo-pagina">Administración del sistema</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitulo">Parámetros, cuentas, respaldos y auditoría · Sistemas</div>', unsafe_allow_html=True)
    if rol_actual() != "ADMIN":
        st.error("Solo el Administrador del sistema entra a esta pantalla.")
        st.stop()

    usuarios, parametros, respaldos, registro = st.tabs(["Usuarios", "Parámetros", "Respaldos", "Auditoría"])
    with usuarios:
        pestana_usuarios()
    with parametros:
        pestana_parametros()
    with respaldos:
        pestana_respaldos()
    with registro:
        pestana_auditoria()
except SesionVencida:
    st.switch_page("paginas/p1_inicio_sesion.py")
