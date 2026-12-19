# Design Document

## Overview

La interfaz de TACHÓN es una sola página Streamlit (`app.py`) que orquesta los módulos existentes. Toda la lógica que no depende de Streamlit vive en `src/report_generator.py` como funciones puras y pequeñas, para poder probarlas sin interfaz.

Solo se crean o editan dos archivos: `app.py` y `src/report_generator.py`. No se tocan `contracts.py`, `text_extractor.py`, `redactor.py`, `pii_detector.py`, `verifier.py` ni `tests/`. No se agregan dependencias: solo biblioteca estándar, `streamlit` y `pymupdf`.

### Decisiones clave

| Decisión | Motivo |
|----------|--------|
| Funciones puras en `report_generator.py`, solo cableado en `app.py` | Se pueden probar sin Streamlit y el archivo de interfaz queda corto. |
| `generate_report` solo recibe valores a través de `mask_value` | Garantiza que el dato en texto plano nunca llega al informe ni a la pantalla. |
| La Vista previa dibuja las cajas sobre un documento abierto desde bytes y no lo guarda | El original no cambia y no se escribe ningún archivo. |
| «Coincidencia» = una Detección seleccionada cuyo valor aparece en el texto de su página | Da el formato «7 de 7 → 0» de la demo y es fácil de verificar. |
| Detector y verificador se importan con `try/except ImportError` y, si faltan, se usan stubs en `app.py` | El flujo completo funciona hoy y cambia solo cuando Integrante 3 entrega sus módulos. |
| Sin pruebas basadas en propiedades | `hypothesis` sería una dependencia nueva y el stack está congelado. Se usan pruebas con ejemplos (ver Testing Strategy). |

## Architecture

```mermaid
flowchart TD
    U[Persona] --> APP[app.py - Streamlit]
    APP --> INS[inspect_pdf]
    APP --> DET{pii_detector existe?}
    DET -->|sí| REAL1[detect_pii real]
    DET -->|no| STUB1[detect_pii demo]
    APP --> PRE[render_preview]
    APP --> RED[redactor.redact_pdf]
    APP --> CNT[count_matches antes y después]
    APP --> VER{verifier existe?}
    VER -->|sí| REAL2[verify_redaction real]
    VER -->|no| STUB2[verify_redaction demo]
    APP --> REP[generate_report]
    INS --> TX[text_extractor.extract_text]
    CNT --> TX
    REP --> MASK[mask_value]
```

Flujo de datos, todo en bytes en memoria:

1. La Persona carga el PDF. `app.py` lee los bytes y llama a `inspect_pdf`.
2. `detect_pii` devuelve las Detecciones. `app.py` calcula la selección inicial con `default_selection`.
3. La Persona ajusta casillas o usa «seleccionar todo» y «ninguno». `render_preview` redibuja la página.
4. Al pulsar «Redactar», `app.py` marca `selected`, llama a `redact_pdf`, cuenta coincidencias antes y después, llama a `verify_redaction` y construye el informe con `generate_report`.
5. `app.py` muestra el botón de descarga, la Prueba de copiado y el Informe de verificación.

## Components and Interfaces

### `src/report_generator.py` (funciones puras)

```python
def mask_value(det_type: str, value: str) -> str
```
Enmascara un valor según su tipo y deja visible solo un sufijo corto.

| Tipo | Regla | Ejemplo con dato sintético |
|------|-------|----------------------------|
| `EMAIL` | primera letra del usuario + `***@` + dominio | `u***@example.test` |
| `PHONE_CO` | `*` salvo los últimos 4 dígitos, conserva separadores | `*** *** 0001` |
| `CARD` | `*` salvo los últimos 4 dígitos | `**** **** **** 1111` |
| `ID_CO` | `*` salvo los últimos 3 dígitos | `*.***.001` |
| `NIT` | `*` salvo los últimos 2 caracteres | `*********-1` |
| otro o vacío | todo `*` salvo los últimos 2 caracteres | `****ab` |

Si el valor tiene 4 caracteres o menos, se enmascara por completo. La salida nunca es igual al valor de entrada.

```python
def generate_report(detections: list[Detection], result: VerificationResult) -> dict
```
Firma exigida por el contrato. Cruza `result["checked"]` con `detections` por `id`. No lee `Detection["value"]` salvo para pasarlo a `mask_value`. Estructura de salida en *Data Models*.

```python
def count_matches(page_texts: list[dict], detections: list[Detection]) -> int
```
Cuenta las Detecciones con `selected=True` cuyo `value` aparece en el texto de su página. Normaliza espacios en ambos lados antes de comparar. `page_texts` tiene la forma que devuelve `extract_text`. No registra ni devuelve valores.

```python
def inspect_pdf(pdf_bytes: bytes) -> dict
```
Devuelve `{"pages": int, "has_text": bool}`. Abre el PDF con `pymupdf.open("pdf", pdf_bytes)`. Lanza `ValueError` en español si el PDF es inválido o está cifrado.

```python
def default_selection(detections: list[Detection]) -> set[str]
def group_by_type(detections: list[Detection]) -> dict[str, list[Detection]]
def apply_selection(detections: list[Detection], selected_ids: set[str]) -> list[Detection]
```
`default_selection` devuelve los `id` de Confianza alta. `group_by_type` agrupa conservando el orden. `apply_selection` devuelve copias con `selected` ajustado y no modifica la lista de entrada.

```python
TYPE_COLORS: dict[str, tuple[float, float, float]]   # RGB 0-1 por tipo

def render_preview(pdf_bytes: bytes, page: int, detections: list[Detection],
                   zoom: float = 1.5) -> bytes
```
Abre el PDF desde bytes, dibuja con `page.draw_rect` un borde y un relleno translúcido del color del tipo sobre cada Detección de esa página, y devuelve `page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).tobytes("png")`. El documento no se guarda. Lanza `ValueError` si la página no existe.

### `app.py` (interfaz)

Funciones de apoyo, todas sin guardar archivos:

| Función | Responsabilidad |
|---------|-----------------|
| `load_detector()` y `load_verifier()` | Intentan `from src.pii_detector import detect_pii` y `from src.verifier import verify_redaction`. Si falla con `ImportError`, devuelven el stub y `demo=True`. |
| `_demo_detect_pii(pdf_bytes)` | Stub: busca correos con una regex simple en `extract_text`, ubica la caja con `locate_value` y devuelve `Detection` con `confidence="alta"` y `selected=False`. |
| `_demo_verify_redaction(original, output, detections)` | Stub: extrae el texto del resultado y arma un `VerificationResult` válido. Su `scope` empieza con «MODO DEMOSTRACIÓN». |
| `render_header()` y `render_footer()` | Muestran el Indicador de procesamiento local en cabecera y pie. |
| `render_file_info()` | Muestra nombre, páginas y texto extraíble. |
| `render_detections()` | Lista por tipo con casillas y botones «Seleccionar todo» y «Ninguno». |
| `render_preview_panel()` | Selector de página, leyenda de colores e imagen de la Vista previa. |
| `run_redaction()` | Ejecuta redacción, conteo, verificación e informe y guarda el resultado en `st.session_state`. |
| `render_copy_test()` y `render_report()` | Muestran la Prueba de copiado y el Informe de verificación. |
| `show_error(exc)` | Traduce una excepción a un mensaje seguro (ver *Error Handling*). |

Estado en `st.session_state`: `pdf_bytes`, `file_name`, `file_hash`, `info`, `detections`, `output_bytes`, `copy_test`, `report`. Las casillas usan la clave `chk-<id>`. Los botones «Seleccionar todo» y «Ninguno» usan `on_click` para escribir esas claves antes del siguiente renderizado. Al cambiar el hash del archivo (`hashlib.sha256`) se reinicia el estado.

### Modo demostración

Cuando falta un módulo del Integrante 3, `app.py` muestra un banner `st.warning` visible mientras dure el caso: «MODO DEMOSTRACIÓN: falta `pii_detector` y/o `verifier`; los resultados no son los del detector ni del verificador reales». Los stubs no se importan desde otros módulos, y cada uno lleva un comentario `# STUB DEMO: eliminar cuando exista src/...`.

## Data Models

Se usan `Detection` y `VerificationResult` de `src/contracts.py` sin cambios.

Salida de `generate_report` (todos los valores van enmascarados):

```python
{
  "verdict": str,            # frase permitida, según result["passed"]
  "summary": {
     "selected_total": int,  # len(result["checked"])
     "eliminated": int,      # elementos con found_in_output == False
     "still_present": int,   # elementos con found_in_output == True
     "passed": bool,
  },
  "items": [                 # una entrada por elemento de result["checked"]
     {"id": str, "type": str, "page": int | None,
      "masked": str, "eliminated": bool},
  ],
  "control": dict,           # copia de result["control"]
  "metadata": dict,          # {"clean": bool, "fields_with_values": list[str]}
  "scope": str,              # result["scope"]
  "limitations": list[str],  # texto fijo, ver abajo
}
```

`verdict` usa solo estas frases:
- Si `passed` es verdadero: «No se encontraron las coincidencias seleccionadas en el texto extraíble del resultado».
- Si no: «Se encontraron N de M coincidencias seleccionadas en el texto extraíble del resultado».

`limitations` es una lista fija que declara que no se comprobaron imágenes, adjuntos ni PDFs escaneados, y que la comprobación se limita al texto extraíble y a los metadatos. Si un `id` de `checked` no existe en `detections`, el elemento se informa con `masked = "***"` y `page = None`.

Resultado de la Prueba de copiado, guardado en `st.session_state["copy_test"]`:

```python
{"before": int, "after": int, "selected_total": int}
```

## Error Handling

| Situación | Origen | Comportamiento |
|-----------|--------|----------------|
| PDF inválido, cifrado o sin texto | `ValueError` de `inspect_pdf`, `extract_text` o `detect_pii` | `st.error` con el mensaje del `ValueError`. El contrato garantiza que está en español y sin contenido del documento. |
| El resultado ya no tiene texto extraíble | `extract_text` del PDF redactado lanza `ValueError` | `app.py` lo trata como cero coincidencias en «después». No es un error. |
| Excepción no controlada | cualquier `Exception` que no sea `ValueError` | `st.error("Ocurrió un error inesperado. Intenta de nuevo con otro PDF.")`. No se muestra `str(e)`, ni el nombre de la excepción, ni traceback. |
| Nada seleccionado al pulsar «Redactar» | interfaz | Botón deshabilitado y mensaje que pide elegir al menos un dato. |

Reglas de privacidad aplicadas:
- No hay `print` ni `logging` con valores. Si se registra algo, solo cantidad por tipo.
- Se reemplaza el `st.error(f"... {str(e)}")` actual de `app.py`.
- La interfaz solo muestra valores en texto plano en la lista de revisión que ve la Persona. El informe, la Prueba de copiado y los mensajes usan solo valores enmascarados y conteos.
- Se elimina «100%» del pie de página actual. Queda «Procesamiento local».

## Testing Strategy

No se usan pruebas basadas en propiedades: `hypothesis` sería una dependencia nueva, y la lógica es pequeña y bien cubierta con ejemplos. `tests/` pertenece al Integrante 3, por lo que esta spec no crea archivos allí. Los casos siguientes se entregan como lista al Integrante 3 y se ejecutan con `pytest -q`.

Pruebas con ejemplos sobre funciones puras (datos sintéticos de `privacy.md`):

| Función | Casos |
|---------|-------|
| `mask_value` | un caso por tipo; valor corto; tipo desconocido; la salida nunca contiene el valor completo |
| `generate_report` | todos eliminados; uno presente; `id` desconocido; el dict serializado con `json.dumps` no contiene ningún `value` original |
| `count_matches` | coincide con espacios distintos; ninguna seleccionada da 0; selección parcial |
| `default_selection`, `apply_selection`, `group_by_type` | solo alta preseleccionada; la lista original no cambia |
| `render_preview` | los primeros bytes son la firma PNG; página inexistente lanza `ValueError` |
| `inspect_pdf` | PDF válido; basura lanza `ValueError`; PDF cifrado lanza `ValueError` |

Verificación de la interfaz (manual con PDF sintético de `examples/`, o con `streamlit.testing.v1.AppTest` si ya está disponible en la versión instalada, sin agregar paquetes):

| Requisito | Comprobación |
|-----------|--------------|
| 1.1 | tras cargar el PDF aparecen nombre, páginas y texto extraíble |
| 2.1, 2.2, 2.3 | lista agrupada por tipo; alta marcada; «Seleccionar todo» y «Ninguno» cambian todas las casillas |
| 3.1 | la imagen de Vista previa se muestra con leyenda de colores |
| 4.1 | tras «Redactar» aparece la descarga con nombre `<nombre>_redactado.pdf` |
| 5.1 | el panel muestra «antes» mayor que 0 y «después» igual a 0 |
| 6.1 | el informe muestra alcance y limitaciones |
| 7.1 | subir un archivo no PDF y uno cifrado muestra mensaje sin traza |
| 8.1 | el indicador local se ve con y sin archivo cargado |

Pruebas de privacidad que aplican a esta spec: `test_no_se_registran_valores` (con `caplog` y `capsys`) y `test_original_intacto`, ya exigidas por `privacy.md`. Además se revisa con `Select-String` que `app.py` y `report_generator.py` no pasan `["value"]` a `print`, `logging` ni a mensajes de excepción.

## Requirements Coverage

| Requisito | Cubierto por |
|-----------|--------------|
| 1.1 | `inspect_pdf`, `render_file_info` |
| 2.1 | `group_by_type`, `render_detections` |
| 2.2 | `default_selection` |
| 2.3 | botones con `on_click` en `render_detections` |
| 3.1 | `render_preview`, `TYPE_COLORS`, `render_preview_panel` |
| 4.1 | `run_redaction`, `st.download_button` con `<nombre>_redactado.pdf` |
| 5.1 | `count_matches`, `render_copy_test` |
| 6.1 | `generate_report`, `render_report` |
| 7.1 | `show_error` |
| 8.1 | `render_header`, `render_footer` |
