# Verificación contra el TFG

Cada criterio de aceptación de las Tablas 7 a 21 con la evidencia que lo comprueba. Las pruebas están en `tests/`. **Vista**
indica que el criterio es de pantalla y se comprueba en el recorrido de `guion_demo.md`, sin prueba automática.

| Criterio | Evidencia |
| --- | --- |
| HU-01.1 | `test_ingreso_correcto_devuelve_token_y_usuario`, `test_menu_permitido_segun_rol` |
| HU-01.2 | `test_ingreso_fallido_mensaje_generico` |
| HU-01.3 | `test_bloqueo_tras_intentos_maximos` |
| HU-01.4 | `test_hu01_4_usuario_dado_de_baja_no_puede_ingresar` |
| HU-02.1 | `test_alta_de_unidad_segun_rol_y_circuito` |
| HU-02.2 | `test_alta_con_vin_o_patente_duplicados` |
| HU-02.3 | `test_hu02_3_alta_informa_los_campos_faltantes` |
| HU-02.4 | `test_fecha_limite_rotacion_segun_circuito` |
| HU-03.1 | `test_asignar_guarda_motivo_y_aparece_en_asignaciones` |
| HU-03.2 | `test_asignar_unidad_en_service_rechazado` y las transiciones inválidas de `test_estados.py` |
| HU-03.3 | `test_asignar_con_precondiciones_rechazadas` |
| HU-03.4 | `test_reasignar_cierra_la_anterior_y_persiste` |
| HU-03.5 | `test_liberar_vuelve_a_disponible_y_persiste` |
| HU-04.1 a 4 | `test_hu04_1` a `test_hu04_4` |
| HU-05.1, 2 y 4 | `test_hu05_1`, `test_hu05_2`, `test_hu05_4` |
| HU-05.3 | Comprobado dentro de `test_hu05_1` |
| HU-06.1 a 3 | `test_hu06_1` a `test_hu06_3` |
| HU-07.1 y 2 | `test_hu07_1_y_2_ficha_e_historial_completos` |
| HU-07.3 | `test_capa1_trigger_inmutable_con_rol_dueno`, `test_capa2_demo_app_permiso_denegado_al_modificar_historial` |
| HU-07.4 | `test_historial.py` |
| HU-07.5 | `test_ingreso_y_fin_de_service_persisten` |
| HU-08.1, 3 y 4 | `test_hu08_1`, `test_hu08_3`, `test_hu08_4` |
| HU-08.2 | Estado y confianza comprobados en `test_infracciones.py` |
| HU-09.1 | `test_hu09_1` para los datos y el PDF; lado a lado: **vista** (P6) |
| HU-09.2 | Umbral del 80 % en `test_infracciones.py`; resaltado: **vista** (P6) |
| HU-09.3 y 4 | `test_hu09_3`, `test_hu09_4` |
| HU-10.1 y 4 | `test_hu10_1`, `test_hu10_4` |
| HU-10.2 | `test_describir_compara_la_localidad`, `test_cercana_incluye_el_borde_de_15_minutos_y_no_mas` |
| HU-10.3 | Comprobado en las pruebas `test_hu10_1` |
| HU-11.1 a 3 | `test_hu11_1` a `test_hu11_3`; mapa y aviso: **vista** (P3) |
| HU-12.1 y 2 | `test_hu12_indicadores_filtros_y_responsable` |
| HU-12.3 | **Vista** (P2, "Abrir ficha") |
| HU-13.1 a 5 | `test_hu13_1` a `test_hu13_5` |
| HU-14.1 y 3 | `test_hu14_1_y_3_pase_y_baja_conservan_historial` |
| HU-14.2 | `test_hu14_2` |
| HU-15.1 | `test_crea_empleado_con_clave_temporal_por_correo`, `test_actualiza_datos_del_empleado` |
| HU-15.2 | `test_baja_deja_inactivo_y_conserva_historial` |
| HU-15.3 | `test_error_de_comunicacion_se_registra_y_reintenta` |

## Perfiles (Tabla 30), probados por API

| Perfil | Evidencia |
| --- | --- |
| Administrador del sistema | `test_tabla30_administrador_y_gerencia_no_operan_unidades`, `test_asesor_sin_alertas_y_control_solo_admin`, `test_solo_el_administrador_entra_a_las_rutas_de_administracion`, `test_administrador_configura_parametros_con_rango_y_auditoria`, `test_administrador_asigna_rol_y_el_dms_no_lo_pisa`, `test_administrador_desbloquea_una_cuenta` |
| Marketing y Ventas | `test_alta_de_unidad_segun_rol_y_circuito`, `test_asignar_guarda_motivo_y_aparece_en_asignaciones`, `test_hu14_1_y_3_pase_y_baja_conservan_historial` |
| Asesor comercial | `test_asesor_solo_ve_sus_unidades`, `test_solo_el_asesor_registra_usos`, `test_asesor_no_puede_asignar_ni_liberar` |
| Posventa | `test_posventa_solo_ve_su_circuito`, `test_solo_posventa_presta`, `test_solo_circuito_posventa`, `test_ingreso_y_fin_de_service_persisten` (solo Posventa registra el service) |
| Administración | `test_solo_administracion_gestiona_actas`, `test_gerencia_y_administracion_consultan_todo_sin_operar` |
| Gerencia | `test_gerencia_y_administracion_consultan_todo_sin_operar`, `test_tabla30_administrador_y_gerencia_no_operan_unidades` |

## Otros controles

- **Modo producción:** `test_semilla_se_niega_a_correr_en_produccion`, `test_cuenta_demo_no_ingresa_en_produccion`.
- **Seguridad del TFG:** inactividad de 30 minutos y token vencido en `test_identidad.py`; IP de auditoría en
  `test_control_y_cierre_de_alerta_quedan_auditados_con_la_ip` y `test_auditoria_visible_para_el_administrador_con_ip`.
  Punto 3: `test_clave_vencida_a_los_180_dias_obliga_a_cambiarla`, `test_no_se_repite_ninguna_de_las_tres_claves_anteriores`.
  Punto 5: `test_bloqueo_avisa_al_area_de_sistemas`. Punto 7: `test_restablecimiento_forzado_anula_la_clave_y_cierra_sesiones`.
- **Política de respaldo:** `test_respaldo_copia_base_y_pdf_nuevos_y_conserva_siete`, `test_respaldo_fallido_queda_registrado`,
  `test_proxima_copia_a_las_23_30`, `test_respaldos_visibles_para_el_administrador`.
- **Diccionario de datos (Tablas 23 y 25):** `test_diccionario_patente_de_9_y_motivo_en_la_asignacion`.
- **Alertas en el tablero y reglas de P4 a la derecha:** **vista** (P2 y P4).
- **Ajustes y lo que no se cambió:** ver "Ajustes al TFG final" en `decisiones.md`.
