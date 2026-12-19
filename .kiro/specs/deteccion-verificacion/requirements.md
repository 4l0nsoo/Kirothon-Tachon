# Requisitos: detección y verificación (Integrante 3)

## Introducción

Esta spec cubre la detección de datos personales en PDF con texto seleccionable y la verificación del PDF redactado. Todo se procesa localmente, con bytes en memoria y sin registrar valores detectados.

Los requisitos R1 a R8 son los oficiales del Plan Único de Acción (sección 9, spec `deteccion-verificacion`), con su texto original. Las reglas acordadas por el equipo, que los concretan, están en la sección «Reglas acordadas» y se usan como criterios de aceptación.

## Requisitos oficiales

### R1. Detección con confianza alta

CUANDO el texto contenga un correo válido, un móvil colombiano, un NIT con DV correcto o una tarjeta que supere Luhn, EL SISTEMA DEBE detectarlo con confianza alta y su ubicación.

### R2. Número de identificación con contexto

CUANDO haya un número de 6–10 dígitos con palabra de contexto, EL SISTEMA DEBE detectarlo como ID_CO con confianza media; sin contexto, NO DEBE detectarlo.

### R3. Documento sin datos

CUANDO el documento no contenga datos personales, EL SISTEMA DEBE devolver una lista vacía.

### R4. Sin valores en la salida

EL SISTEMA NO DEBE registrar los valores detectados en logs, consola ni mensajes de error.

### R5. Verificación independiente y normalizada

CUANDO se verifique un PDF resultante, EL SISTEMA DEBE reabrirlo con código independiente y buscar cada valor seleccionado en su texto extraíble, también en forma normalizada (sin espacios, guiones ni saltos de línea).

### R6. Control y metadatos

CUANDO se verifique, EL SISTEMA DEBE comprobar que los valores **no** seleccionados siguen presentes (control contra documentos vaciados) y reportar el estado de los metadatos.

### R7. Fallo de la verificación

SI algún valor seleccionado sigue apareciendo, EL SISTEMA DEBE marcar la verificación como fallida.

### R8. Alcance

EL SISTEMA DEBE incluir siempre el alcance: se comprobó el texto extraíble y los metadatos; no se comprobaron imágenes, adjuntos ni PDFs escaneados.

## Reglas acordadas (concretan R1, R2 y la integración)

- **A1. EMAIL:** `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}`, confianza alta.
- **A2. PHONE_CO:** `(?<!\d)(?:\+?57[\s.-]?)?3\d{2}[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)`, confianza alta.
- **A3. NIT:** `\d{1,3}(?:\.\d{3}){2}-\d` o `\d{8,10}-\d`. DV válido: alta. DV inválido con etiqueta «NIT» cerca: media. DV inválido sin etiqueta: no se detecta.
- **A4. CARD:** 13 a 19 dígitos con espacios o guiones y Luhn válido. 15 o 16 dígitos: alta. Otros tamaños: media.
- **A5. ID_CO:** palabra de contexto (CC, C.C., cédula, documento, identificación) seguida de 6 a 10 dígitos, con puntos opcionales. Confianza media.
- **A6. Solapamientos:** gana la mayor prioridad: CARD, NIT, EMAIL, PHONE_CO, ID_CO. Una cédula con contexto que empieza por 3 no se detecta como PHONE_CO.
- **A7. Integración:** `detect_pii(pdf_bytes)` usa `extract_text` y `locate_value`. Crea un `Detection` por bbox, con id `p{page}-{type}-{n}` y `selected=False`, ordenado por página y posición.
- **A8. Errores:** PDF inválido, cifrado o sin texto producen `ValueError` en español sin contenido del documento.
- **A9. Original intacto:** ninguna función modifica los bytes de entrada ni escribe archivos temporales con contenido.
- **A10. Redacción comprobada:** el texto seleccionado ya no se extrae del PDF resultante y el no seleccionado se conserva.

## Limitación conocida (declarada, no resuelta)

`locate_value` busca texto exacto. Un **correo o una tarjeta partidos entre dos líneas del PDF no se detectan**, y por eso no se pueden seleccionar ni redactar. Un móvil partido entre líneas sí se detecta, pero genera una detección por cada fragmento y su valor incluye un salto de línea. La verificación de un valor seleccionado sí contempla el texto partido (R5). No se amplían las reglas de detección por ahora.

## Cobertura: criterio → pruebas

| Criterio | Pruebas |
|---|---|
| R1 | `test_detecta_email_movil_nit_tarjeta_id`, `test_email_alta`, `test_phone_variantes`, `test_nit_dv_valido_alta`, `test_card_16_alta`, `test_card_15_alta`, `test_detect_pii_contrato`, `test_luhn_y_nit_validos_e_invalidos` |
| R2 | `test_id_co_con_contexto`, `test_id_sin_contexto_no_se_detecta`, `test_id_co_digitos_fuera_de_rango` |
| R3 | `test_documento_sin_datos_devuelve_vacio` |
| R4 | `test_no_se_registran_valores`, `test_detect_pii_no_registra_valores`, `test_verificador_no_registra_valores`, `test_errores_controlados` |
| R5 | `test_verificador_es_independiente_del_redactor`, `test_verificador_pasa_tras_redaccion_real`, `test_verificador_detecta_valor_con_otro_formato_de_espacios`, `test_verificador_detecta_correo_dividido_por_espacios_guiones_o_saltos` |
| R6 | `test_verificador_control_con_no_seleccionados`, `test_verificador_detecta_documento_vaciado`, `test_metadatos_limpios`, `test_verificador_detecta_metadatos_con_valores` |
| R7 | `test_verificador_falla_con_mal_tachado`, `test_verificador_detecta_correo_dividido_por_espacios_guiones_o_saltos` |
| R8 | `test_verificador_alcance_declarado` |
| A1–A5 | `test_email_alta`, `test_phone_variantes`, `test_nit_dv_invalido_con_etiqueta_media`, `test_nit_dv_invalido_sin_etiqueta_no_se_detecta`, `test_card_13_y_19_media`, `test_card_luhn_invalido_no_se_detecta`, `test_id_co_con_contexto` |
| A6 | `test_cedula_que_empieza_por_3_no_es_telefono`, `test_solape_telefono_dentro_de_tarjeta`, `test_solape_telefono_dentro_de_email`, `test_solape_nit_prevalece_sobre_id`, `test_mismo_numero_en_dos_contextos_conserva_tipo_por_aparicion` |
| A7 | `test_detect_pii_contrato`, `test_detect_pii_un_detection_por_bbox`, `test_detect_pii_orden_y_ids_por_pagina`, `test_detect_pii_ordena_por_posicion_no_por_tipo`, `test_telefono_con_prefijo_no_genera_detection_anidada`, `test_locate_value_devuelve_todas_las_apariciones` |
| A8 | `test_errores_controlados`, `test_verificador_pdf_invalido`, `test_verificador_pdf_cifrado`, `test_verificador_resultado_identico_con_seleccion_es_error` |
| A9 | `test_original_intacto`, `test_detect_pii_no_modifica_entrada`, `test_verificador_no_modifica_entradas`, `test_no_se_escriben_archivos_temporales` |
| A10 | `test_redaccion_elimina_el_texto`, `test_redaccion_conserva_el_resto`, `test_pdf_mal_tachado_se_arregla_con_redaccion_real` |
| Limitación | `test_limitacion_valores_partidos_entre_lineas_no_se_detectan_todos` |
