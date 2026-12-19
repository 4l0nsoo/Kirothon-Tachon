# Implementation Plan: interfaz-informe

## Overview

Se implementa primero `src/report_generator.py` (funciones puras) y después `app.py` (interfaz con fallbacks de demostración para `pii_detector` y `verifier`). La última tarea verifica el conjunto.

Reglas que aplican a todas las tareas:
- Solo se editan `src/report_generator.py` y `app.py`. No se modifican `src/contracts.py`, `src/text_extractor.py`, `src/redactor.py`, `src/pii_detector.py`, `src/verifier.py` ni `tests/`.
- Sin dependencias nuevas: solo biblioteca estándar, `streamlit` y `pymupdf`.
- Todas las firmas con type hints. Todo en bytes en memoria, sin archivos temporales con contenido del documento.
- Nunca registrar `Detection["value"]` en logs, consola ni excepciones. No usar `str(e)` en mensajes al usuario.
- Datos de prueba solo sintéticos (`usuario@example.test`, `300 000 0001`, `4111 1111 1111 1111`, `1.000.000.001`).
- Frases prohibidas: «100 % seguro», «elimina todo rastro», «cumple la Ley 1581».
- Las comprobaciones se hacen con comandos de una línea o scripts en memoria (`python -c`), sin crear archivos en `tests/`.

## Tasks

- [x] 1. Implementar `src/report_generator.py`
  - [x] 1.1 Crear el módulo con `mask_value`
    - Crear `src/report_generator.py` con docstring de módulo, imports (`pymupdf`, `re`, `Detection`, `VerificationResult` desde `src.contracts`) y `mask_value(det_type: str, value: str) -> str` con las reglas por tipo del diseño.
    - Valores de 4 caracteres o menos se enmascaran por completo. La salida nunca es igual a la entrada.
    - Verificar con `python -c` que los cinco tipos sintéticos dan `u***@example.test`, `*** *** 0001`, `**** **** **** 1111`, `*.***.001` y un NIT enmascarado, y que ninguno contiene el valor original.
    - _Requirements: 6.1_

  - [x] 1.2 Implementar `generate_report`
    - Firma exacta: `generate_report(detections: list[Detection], result: VerificationResult) -> dict`.
    - Cruzar `result["checked"]` con `detections` por `id`. Producir `verdict`, `summary`, `items`, `control`, `metadata`, `scope` y `limitations` según el diseño.
    - Usar solo las frases permitidas en `verdict`. `limitations` declara que no se comprobaron imágenes, adjuntos ni PDFs escaneados.
    - Un `id` desconocido produce `masked = "***"` y `page = None`.
    - Verificar con `python -c` que `json.dumps(report)` no contiene ningún `value` original, para el caso todo eliminado y para el caso con un dato aún presente.
    - _Requirements: 6.1_

  - [x] 1.3 Implementar `count_matches`
    - `count_matches(page_texts: list[dict], detections: list[Detection]) -> int`: contar Detecciones con `selected=True` cuyo `value` aparece, con espacios normalizados, en el texto de su página.
    - No devolver ni registrar valores.
    - Verificar con `python -c`: coincide con espacios distintos; sin selección da 0; selección parcial cuenta solo las seleccionadas.
    - _Requirements: 5.1_

  - [x] 1.4 Implementar `inspect_pdf`
    - `inspect_pdf(pdf_bytes: bytes) -> dict` devuelve `{"pages": int, "has_text": bool}` abriendo con `pymupdf.open("pdf", pdf_bytes)`.
    - Lanzar `ValueError` en español, sin contenido del documento, si el PDF es inválido o está cifrado.
    - Verificar con `python -c` usando un PDF sintético creado en memoria: PDF con texto, PDF sin texto y bytes basura.
    - _Requirements: 1.1, 7.1_

  - [x] 1.5 Implementar `default_selection`, `group_by_type` y `apply_selection`
    - `default_selection` devuelve los `id` con `confidence == "alta"`. `group_by_type` agrupa conservando el orden. `apply_selection` devuelve copias con `selected` ajustado sin modificar la lista de entrada.
    - Verificar con `python -c`: solo «alta» preseleccionada; «todo» y «ninguno» se obtienen pasando el conjunto completo o vacío a `apply_selection`; la lista original queda igual.
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 1.6 Implementar `TYPE_COLORS` y `render_preview`
    - `TYPE_COLORS` con un color RGB distinto por cada tipo de `DetType`.
    - `render_preview(pdf_bytes: bytes, page: int, detections: list[Detection], zoom: float = 1.5) -> bytes`: abrir desde bytes, dibujar con `page.draw_rect` borde y relleno translúcido por tipo sobre las Detecciones de esa página y devolver `get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).tobytes("png")`. No guardar el documento.
    - Lanzar `ValueError` en español si la página no existe.
    - Verificar con `python -c`: los primeros 8 bytes son la firma PNG; una página inexistente lanza `ValueError`; los bytes del PDF de entrada no cambian.
    - _Requirements: 3.1_

  - [x] 1.7 Checkpoint: revisar `src/report_generator.py`
    - Ejecutar `pytest -q` y confirmar que no se rompe nada existente.
    - Revisar con `Select-String` que `report_generator.py` no usa `print` ni `logging` con valores y que todas las funciones tienen type hints.
    - Confirmar que solo ese archivo cambió con `git status --short`.
    - _Requirements: 6.1, 5.1, 3.1_

- [ ] 2. Implementar `app.py`
  - [x] 2.1 Cargar módulos con fallback de demostración
    - Reescribir el esqueleto de `app.py` conservando `st.set_page_config` y el CSS existentes.
    - Implementar `load_detector()` y `load_verifier()` con `try/except ImportError` sobre `src.pii_detector` y `src.verifier`. Si faltan, devolver el stub y `demo=True`.
    - Implementar `_demo_detect_pii` (regex de correos sobre `extract_text` y `locate_value`, `confidence="alta"`, `selected=False`) y `_demo_verify_redaction` (extrae texto del resultado y devuelve un `VerificationResult` válido con `scope` que empieza por «MODO DEMOSTRACIÓN»). Cada stub lleva el comentario `# STUB DEMO: eliminar cuando exista src/...`.
    - Verificar con `python -c "import app"` o `streamlit run app.py` que arranca sin `src/pii_detector.py` ni `src/verifier.py`.
    - _Requirements: 2.1, 5.1, 6.1_

  - [x] 2.2 Indicador de procesamiento local y banner de demostración
    - `render_header()` y `render_footer()` muestran «Procesamiento local» y «Tus archivos no salen de este computador» siempre, con y sin archivo cargado. Quitar el «100%» del pie actual.
    - Mostrar `st.warning` de «MODO DEMOSTRACIÓN» cuando `demo=True` para el detector o el verificador.
    - Verificar visualmente con la app abierta sin archivo y con archivo.
    - _Requirements: 8.1_

  - [x] 2.3 Carga de PDF e información del archivo
    - Con `st.file_uploader`, leer los bytes y calcular `hashlib.sha256`. Si el hash cambia, reiniciar `st.session_state`.
    - `render_file_info()` muestra nombre, número de páginas y si tiene texto extraíble usando `inspect_pdf`.
    - Verificar cargando un PDF sintético con texto y otro sin texto.
    - _Requirements: 1.1_

  - [x] 2.4 Manejo de errores sin trazas
    - Implementar `show_error(exc: Exception) -> None`: para `ValueError` mostrar su mensaje con `st.error`; para cualquier otra excepción mostrar «Ocurrió un error inesperado. Intenta de nuevo con otro PDF.» sin `str(e)`, nombre de excepción ni traceback.
    - Envolver el flujo de carga, detección, redacción y verificación con este manejo y eliminar el `st.error(f"... {str(e)}")` actual.
    - Verificar subiendo bytes que no son PDF y un PDF cifrado sintético: se ve un mensaje claro y ninguna traza.
    - _Requirements: 7.1_

  - [x] 2.5 Lista de detecciones con casillas
    - `render_detections()` agrupa con `group_by_type` y muestra una casilla por Detección (clave `chk-<id>`), con la preselección de `default_selection` en la primera carga.
    - Botones «Seleccionar todo» y «Ninguno» con `on_click` que escriben las claves de las casillas.
    - Verificar con el detector de demostración: la alta aparece marcada y los dos botones cambian todas las casillas.
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 2.6 Vista previa con cajas de color
    - `render_preview_panel()` con selector de página, leyenda de colores por tipo y `st.image` con `render_preview`.
    - La vista se actualiza al cambiar casillas o página.
    - Verificar que se ven las cajas sobre el dato y que cambia al elegir otra página.
    - _Requirements: 3.1_

  - [x] 2.7 Botón «Redactar» y descarga
    - `run_redaction()`: aplicar `apply_selection`, llamar a `redact_pdf` y guardar `output_bytes` en `st.session_state`. El botón queda deshabilitado, con mensaje, si no hay nada seleccionado.
    - `st.download_button` con `file_name=f"{Path(nombre).stem}_redactado.pdf"` y `mime="application/pdf"`.
    - Verificar que el archivo descargado se llama `<nombre>_redactado.pdf` y que el original cargado no cambia.
    - _Requirements: 4.1_

  - [x] 2.8 Panel «Prueba de copiado»
    - Dentro de `run_redaction()`, calcular `count_matches` sobre `extract_text` del original («antes») y del resultado («después»). Si `extract_text` del resultado lanza `ValueError`, contar 0.
    - `render_copy_test()` muestra «antes» y «después» con el texto «No se encontraron las coincidencias seleccionadas en el texto extraíble del resultado» solo cuando «después» es 0.
    - Verificar con un PDF sintético: antes mayor que 0 y después 0.
    - _Requirements: 5.1_

  - [x] 2.9 Informe de verificación
    - En `run_redaction()`, llamar a `verify_redaction(original, output, detections)` y luego a `generate_report`. Guardar el informe en `st.session_state`.
    - `render_report()` muestra `verdict`, resumen, elementos con valor enmascarado, control, metadatos, `scope` y `limitations`.
    - Verificar que ningún dato personal en texto plano aparece en el informe.
    - _Requirements: 6.1_

  - [-] 2.10 Checkpoint: flujo de punta a punta en `app.py`
    - Ejecutar `streamlit run app.py` y recorrer carga, selección, vista previa, redacción, descarga, prueba de copiado e informe con un PDF sintético.
    - Confirmar que `app.py` no usa `print` ni `logging` con valores y que no escribe archivos.
    - _Requirements: 1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1_

- [ ] 3. Verificación final
  - [ ] 3.1 Ejecutar las pruebas existentes
    - Ejecutar `pytest -q` y confirmar que el resultado no empeora respecto a antes de esta spec.
    - _Requirements: 4.1, 5.1_

  - [ ] 3.2 Confirmar archivos modificados y dependencias
    - `git status --short` y `git diff --stat`: solo `app.py` y `src/report_generator.py` cambiados (más esta spec en `.kiro/specs/interfaz-informe/`). Ninguno de `src/contracts.py`, `src/text_extractor.py`, `src/redactor.py` ni `tests/`.
    - Confirmar que `requirements.txt` no cambió.
    - _Requirements: 1.1, 6.1_

  - [ ] 3.3 Revisión de privacidad y frases
    - `Select-String` en `app.py` y `src/report_generator.py`: sin `print(`, sin `logging` ni `logger` con `["value"]` o `.value`, sin `str(e)` hacia la interfaz.
    - `Select-String` de «100 %», «100%», «elimina todo rastro» y «Ley 1581» en `app.py` y `report_generator.py`: cero resultados.
    - Confirmar que `.streamlit/config.toml` mantiene `gatherUsageStats = false`.
    - _Requirements: 6.1, 7.1, 8.1_

  - [ ] 3.4 Recorrido de la demo con PDF sintético
    - Generar en memoria un PDF sintético con datos ficticios, sin guardarlo en `examples/` ni en `tests/`, y recorrer la demo de 10 segundos en la interfaz con y sin los módulos de Integrante 3.
    - Registrar en el chat del equipo qué comportamiento es de demostración y qué cambia cuando existan `pii_detector.py` y `verifier.py`.
    - _Requirements: 1.1, 2.1, 2.2, 2.3, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1_

## Task Dependency Graph

```json
{
"waves": [
  { "id": 0, "tasks": ["1.1"] },
  { "id": 1, "tasks": ["1.2", "1.3", "1.4"] },
  { "id": 2, "tasks": ["1.5", "1.6"] },
  { "id": 3, "tasks": ["1.7"] },
  { "id": 4, "tasks": ["2.1"] },
  { "id": 5, "tasks": ["2.2", "2.3", "2.4"] },
  { "id": 6, "tasks": ["2.5", "2.6"] },
  { "id": 7, "tasks": ["2.7"] },
  { "id": 8, "tasks": ["2.8", "2.9"] },
  { "id": 9, "tasks": ["2.10"] },
  { "id": 10, "tasks": ["3.1", "3.2", "3.3"] },
  { "id": 11, "tasks": ["3.4"] }
]
}
```
