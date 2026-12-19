"""
TACHÓN - Tu información, realmente protegida
Aplicación local para redacción real de datos personales en PDF

Integrante 1: Interfaz, integración, README, entrega final y pitch
"""

import hashlib
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable

import pymupdf
import streamlit as st

from src.contracts import Detection, VerificationResult
from src.report_generator import (
    TYPE_COLORS,
    apply_selection,
    count_matches,
    default_selection,
    generate_report,
    group_by_type,
    inspect_pdf,
    render_preview,
)
from src.redactor import redact_pdf
from src.text_extractor import extract_text, locate_value

# Configuración de la página
st.set_page_config(
    page_title="TACHÓN - Tu información, realmente protegida",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS personalizado
st.markdown("""
<style>
    .local-badge {
        background-color: #1a472a;
        color: #4ade80;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        font-weight: bold;
        display: inline-block;
        margin: 1rem 0;
    }
    .stFileUploader {
        border: 2px dashed #4ade80;
        border-radius: 1rem;
        padding: 2rem;
    }
</style>
""", unsafe_allow_html=True)


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_DEMO_SCOPE = (
    "MODO DEMOSTRACIÓN: verificador de demostración, no es el verificador real. "
    "Se comprobó el texto extraíble y los metadatos del resultado. "
    "NO se comprobaron imágenes, adjuntos ni PDFs escaneados."
)
_ALLOWED_PRODUCERS = {"", "TACHÓN"}


# STUB DEMO: eliminar cuando exista src/pii_detector.py
def _demo_detect_pii(pdf_bytes: bytes) -> list[Detection]:
    """Detector de demostración: solo correos con una regex simple."""
    detections: list[Detection] = []
    for page_info in extract_text(pdf_bytes):
        page = int(page_info["page"])
        values = list(dict.fromkeys(_EMAIL_RE.findall(page_info["text"])))
        n = 0
        for value in values:
            for bbox in locate_value(pdf_bytes, page, value):
                detections.append({
                    "id": f"p{page}-EMAIL-{n}",
                    "type": "EMAIL",
                    "value": value,
                    "page": page,
                    "bbox": [float(c) for c in bbox],
                    "confidence": "alta",
                    "rule": "regex_email",
                    "selected": False,
                })
                n += 1
    return detections


def _normalize_ws(text: str) -> str:
    """Colapsa espacios en blanco para comparar texto."""
    return " ".join(text.split())


def _value_in_output(page_texts: dict[int, str], det: Detection) -> bool:
    """Indica si el valor de la detección sigue en el texto de su página."""
    return _normalize_ws(det["value"]) in page_texts.get(det["page"], "")


def _demo_metadata_fields(output: bytes) -> list[str]:
    """Lista los campos de metadatos con valores no permitidos."""
    doc = pymupdf.open("pdf", output)
    try:
        meta = doc.metadata or {}
    finally:
        doc.close()
    fields = [
        key for key in ("title", "author", "subject", "keywords")
        if (meta.get(key) or "").strip()
    ]
    fields += [
        key for key in ("creator", "producer")
        if (meta.get(key) or "").strip() not in _ALLOWED_PRODUCERS
    ]
    return fields


# STUB DEMO: eliminar cuando exista src/verifier.py
def _demo_verify_redaction(
    original: bytes, output: bytes, detections: list[Detection]
) -> VerificationResult:
    """Verificador de demostración: texto extraíble y metadatos del resultado."""
    try:
        pages = extract_text(output)
    except ValueError:
        pages = []  # sin texto extraíble: se trata como texto vacío
    page_texts = {int(p["page"]): _normalize_ws(p["text"]) for p in pages}

    checked = [
        {
            "id": d["id"],
            "type": d["type"],
            "found_in_output": _value_in_output(page_texts, d),
        }
        for d in detections if d["selected"]
    ]
    unselected = [d for d in detections if not d["selected"]]
    control = {
        "unselected_total": len(unselected),
        "unselected_still_present": sum(
            1 for d in unselected if _value_in_output(page_texts, d)
        ),
    }
    fields = _demo_metadata_fields(output)
    return {
        "checked": checked,
        "control": control,
        "metadata": {"clean": not fields, "fields_with_values": fields},
        "passed": not any(c["found_in_output"] for c in checked),
        "scope": _DEMO_SCOPE,
    }


def load_detector() -> tuple[Callable[[bytes], list[Detection]], bool]:
    """Devuelve (detector, demo). demo=True si falta src.pii_detector."""
    try:
        from src.pii_detector import detect_pii
    except ImportError:
        return _demo_detect_pii, True
    return detect_pii, False


def load_verifier() -> tuple[Callable[..., VerificationResult], bool]:
    """Devuelve (verificador, demo). demo=True si falta src.verifier."""
    try:
        from src.verifier import verify_redaction
    except ImportError:
        return _demo_verify_redaction, True
    return verify_redaction, False


def render_demo_banner(detector_demo: bool, verifier_demo: bool) -> None:
    """Muestra el banner de modo demostración indicando qué módulo falta."""
    missing = []
    if detector_demo:
        missing.append("pii_detector")
    if verifier_demo:
        missing.append("verifier")
    if not missing:
        return
    st.warning(
        f"MODO DEMOSTRACIÓN: falta `{'` y `'.join(missing)}`; "
        "los resultados no son los del detector ni del verificador reales"
    )


def render_header(detector_demo: bool = False, verifier_demo: bool = False) -> None:
    """Cabecera con el indicador de procesamiento local (siempre visible)."""
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("🛡️ TACHÓN")
        st.subheader("Tu información, realmente protegida")
    with col2:
        st.markdown('<div class="local-badge">📍 Procesamiento local</div>', unsafe_allow_html=True)

    render_demo_banner(detector_demo, verifier_demo)

    st.markdown("---")
    st.info("🔒 **Tus archivos no salen de este computador** — Procesamiento local")


def render_footer() -> None:
    """Pie de página con el indicador de procesamiento local (siempre visible)."""
    st.markdown("---")
    st.caption(
        "TACHÓN · Kirothon Univalle 2026 · Procesamiento local · "
        "Tus archivos no salen de este computador"
    )


_STATE_KEYS = (
    "pdf_bytes", "file_name", "file_hash", "info",
    "detections", "output_bytes", "copy_test", "report", "selected_detections", "result_signature",
)


def reset_state(pdf_bytes: bytes, file_name: str, file_hash: str) -> None:
    """Reinicia el estado de sesión para un archivo nuevo (incluye `chk-*`)."""
    for key in [k for k in st.session_state if str(k).startswith(("chk-", "preview-"))]:
        del st.session_state[key]
    for key in _STATE_KEYS:
        st.session_state[key] = None
    st.session_state["pdf_bytes"] = pdf_bytes
    st.session_state["file_name"] = file_name
    st.session_state["file_hash"] = file_hash


def handle_upload() -> bool:
    """Carga el PDF, reinicia el estado si cambió y devuelve True si hay archivo."""
    uploaded = st.file_uploader("Arrastra aquí tu PDF", type=["pdf"])
    if uploaded is None:
        return False
    pdf_bytes = uploaded.getvalue()
    file_hash = hashlib.sha256(pdf_bytes).hexdigest()
    if file_hash != st.session_state.get("file_hash"):
        reset_state(pdf_bytes, uploaded.name, file_hash)
    return True


_GENERIC_ERROR = "Ocurrió un error inesperado. Intenta de nuevo con otro PDF."


def show_error(exc: Exception) -> None:
    """Muestra un error seguro: el mensaje de un ValueError o un texto genérico.

    Los ValueError de los módulos van en español y sin contenido del documento.
    Para cualquier otra excepción no se muestra str(exc), nombre ni traza.
    """
    if isinstance(exc, ValueError):
        st.error(str(exc))
    else:
        st.error(_GENERIC_ERROR)


def run_guarded(func: Callable[..., Any], *args: Any) -> tuple[bool, Any]:
    """Ejecuta func(*args). Devuelve (True, resultado) o (False, None) tras show_error."""
    try:
        return True, func(*args)
    except Exception as exc:  # noqa: BLE001 - se traduce con show_error
        show_error(exc)
        return False, None


def render_file_info() -> bool:
    """Muestra nombre, páginas y texto extraíble. Devuelve True si hay texto."""
    if st.session_state.get("info") is None:
        ok, info = run_guarded(inspect_pdf, st.session_state["pdf_bytes"])
        if not ok:
            return False
        st.session_state["info"] = info

    info = st.session_state["info"]
    st.write(f"**Archivo:** {st.session_state['file_name']}")
    st.write(f"**Páginas:** {info['pages']}")
    st.write(f"**Texto extraíble:** {'sí' if info['has_text'] else 'no'}")
    if not info["has_text"]:
        st.warning(
            "Este PDF no tiene texto extraíble. Los PDFs escaneados quedan "
            "fuera del alcance de TACHÓN, por eso no se ejecutó la detección."
        )
        return False
    return True


def run_detection() -> None:
    """Ejecuta el detector una sola vez por archivo y muestra solo conteos."""
    if st.session_state.get("detections") is not None:
        return
    detector, _ = load_detector()
    ok, detections = run_guarded(detector, st.session_state["pdf_bytes"])
    if not ok:
        return
    st.session_state["detections"] = detections
    counts = Counter(d["type"] for d in st.session_state["detections"])
    st.caption(f"Detectados {sum(counts.values())} datos: {dict(counts)}")


def _set_all_checkboxes(detections: list[Detection], value: bool) -> None:
    """Callback: escribe todas las claves `chk-<id>` con el mismo valor."""
    for det in detections:
        st.session_state[f"chk-{det['id']}"] = value


def render_detections() -> None:
    """Lista de revisión: una casilla por detección, agrupadas por tipo.

    Muestra el valor en texto plano porque es la lista que ve la Persona.
    """
    detections: list[Detection] | None = st.session_state.get("detections")
    if detections is None:
        return
    if not detections:
        st.info(
            "No se encontraron datos personales de los tipos que TACHÓN "
            "detecta en este PDF. No hay nada que seleccionar."
        )
        return

    # Preselección solo si la clave no existe (no pisa la elección de la Persona).
    preselected = default_selection(detections)
    for det in detections:
        st.session_state.setdefault(f"chk-{det['id']}", det["id"] in preselected)

    col_all, col_none, _ = st.columns([1, 1, 4])
    col_all.button(
        "Seleccionar todo", key="btn-select-all",
        on_click=_set_all_checkboxes, args=(detections, True),
    )
    col_none.button(
        "Ninguno", key="btn-select-none",
        on_click=_set_all_checkboxes, args=(detections, False),
    )

    for det_type, group in group_by_type(detections).items():
        st.markdown(f"**{det_type}** ({len(group)})")
        for det in group:
            st.checkbox(
                f"{det['value']} · página {det['page'] + 1} · "
                f"confianza {det['confidence']}",
                key=f"chk-{det['id']}",
            )

    selected = sum(1 for d in detections if st.session_state[f"chk-{d['id']}"])
    st.caption(f"{selected} de {len(detections)} seleccionadas")


def _color_hex(rgb: tuple[float, float, float]) -> str:
    """Convierte un color RGB (0..1) de TYPE_COLORS a '#rrggbb'."""
    r, g, b = (round(c * 255) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def _legend_html(types: list[str]) -> str:
    """HTML de la leyenda: un cuadro de color por cada tipo presente."""
    parts = []
    for det_type in types:
        color = _color_hex(TYPE_COLORS.get(det_type, (0.5, 0.5, 0.5)))
        parts.append(
            f'<span style="display:inline-block;width:0.9em;height:0.9em;'
            f'background:{color};border-radius:2px;margin-right:0.3em;'
            f'vertical-align:middle"></span>{det_type}&nbsp;&nbsp;&nbsp;'
        )
    return "".join(parts)


def render_preview_panel() -> None:
    """Vista previa de una página con cajas de color sobre todas las detecciones."""
    detections: list[Detection] | None = st.session_state.get("detections")
    info = st.session_state.get("info")
    if not detections or info is None:
        return

    pages = int(info["pages"])
    page_number = int(st.number_input(
        "Página", min_value=1, max_value=pages, value=1, step=1,
        key="preview-page",
    ))
    page = page_number - 1  # interno en base 0

    types = list(dict.fromkeys(d["type"] for d in detections))
    st.markdown(_legend_html(types), unsafe_allow_html=True)
    st.caption("Se marcan todas las detecciones de la página, estén o no seleccionadas.")

    ok, png = run_guarded(
        render_preview, st.session_state["pdf_bytes"], page, detections
    )
    if ok:
        st.image(png, caption=f"Página {page_number} de {pages}")


def selected_ids() -> set[str]:
    """Ids de las detecciones marcadas en las casillas `chk-*`."""
    detections: list[Detection] = st.session_state.get("detections") or []
    return {
        d["id"] for d in detections
        if st.session_state.get(f"chk-{d['id']}", False)
    }


def safe_stem(file_name: str | None) -> str:
    """Nombre base seguro para el archivo de salida; 'documento' si no sirve."""
    stem = Path(str(file_name or "").replace("\\", "/")).stem
    stem = "".join(c for c in stem if c.isprintable() and c not in '<>:"|?*/\\')
    stem = stem.strip().strip(".")
    return stem or "documento"


def _count_in_output(output: bytes, detections: list[Detection]) -> int:
    """Coincidencias seleccionadas en el texto extraíble del resultado.

    Un resultado sin texto extraíble (ValueError) cuenta 0.
    """
    try:
        pages = extract_text(output)
    except ValueError:
        return 0
    return count_matches(pages, detections)


def _count_before(original: bytes, detections: list[Detection]) -> int:
    """Coincidencias seleccionadas en el texto extraíble del original."""
    return count_matches(extract_text(original), detections)


def count_before_after(detections: list[Detection], output: bytes) -> bool:
    """Calcula el conteo antes/después y lo guarda en `copy_test`.

    Devuelve False si falló el análisis del original (ya se mostró el error).
    """
    ok, before = run_guarded(
        _count_before, st.session_state["pdf_bytes"], detections
    )
    if not ok:
        return False
    ok, after = run_guarded(_count_in_output, output, detections)
    if not ok:
        return False
    st.session_state["copy_test"] = {
        "before": int(before),
        "after": int(after),
        "selected_total": sum(1 for d in detections if d["selected"]),
    }
    return True


def verify_and_report(detections: list[Detection], output: bytes) -> None:
    """Verifica el resultado y guarda solo el informe enmascarado en `report`.

    El VerificationResult no se guarda. Si algo falla no queda informe previo.
    """
    st.session_state["report"] = None
    verifier, _ = load_verifier()
    ok, result = run_guarded(
        verifier, st.session_state["pdf_bytes"], output, detections
    )
    if not ok:
        return
    ok, report = run_guarded(generate_report, detections, result)
    if not ok:
        return
    st.session_state["report"] = report


def run_redaction() -> None:
    """Redacta el PDF original con la selección actual y guarda el resultado."""
    original: bytes = st.session_state["pdf_bytes"]
    detections: list[Detection] = st.session_state.get("detections") or []
    ids = selected_ids()
    selected = apply_selection(detections, ids)
    # Cualquier resultado previo queda descartado antes de intentar de nuevo.
    for key in ("output_bytes", "copy_test", "report", "result_signature"):
        st.session_state[key] = None
    ok, output = run_guarded(redact_pdf, original, selected)
    if not ok:
        return
    if not count_before_after(selected, output):
        return
    st.session_state["selected_detections"] = selected
    st.session_state["output_bytes"] = output
    st.session_state["result_signature"] = frozenset(ids)
    verify_and_report(selected, output)


def result_is_current() -> bool:
    """True si el resultado guardado corresponde a la selección actual."""
    signature = st.session_state.get("result_signature")
    return signature is not None and signature == frozenset(selected_ids())


def render_copy_test() -> None:
    """Panel «Prueba de copiado»: coincidencias antes y después de redactar."""
    data = st.session_state.get("copy_test")
    if data is None:
        return
    st.subheader("Prueba de copiado")
    col_before, col_after, col_total = st.columns(3)
    col_before.metric("Antes", data["before"])
    col_after.metric("Después", data["after"])
    col_total.metric("Seleccionados", data["selected_total"])
    if data["after"] == 0:
        st.success(
            "No se encontraron las coincidencias seleccionadas en el texto "
            "extraíble del resultado"
        )
    else:
        st.warning(
            f"{data['after']} coincidencia(s) seleccionada(s) seguían en el "
            "texto extraíble del resultado. Revisa el informe y no compartas "
            "este archivo sin comprobarlo."
        )
    st.caption(
        "Esta prueba solo cubre el texto extraíble. No revisa imágenes, "
        "adjuntos ni PDFs escaneados."
    )


def render_report() -> None:
    """Panel «Informe de verificación». Solo muestra valores enmascarados."""
    report = st.session_state.get("report")
    if report is None:
        return
    st.subheader("Informe de verificación")
    if report["summary"]["passed"]:
        st.success(report["verdict"])
    else:
        st.warning(report["verdict"])

    summary = report["summary"]
    col_sel, col_del, col_pres = st.columns(3)
    col_sel.metric("Seleccionados", summary["selected_total"])
    col_del.metric("Eliminados", summary["eliminated"])
    col_pres.metric("Aún presentes", summary["still_present"])

    if report["items"]:
        st.table([
            {
                "ID": item["id"],
                "Tipo": item["type"],
                "Página": "—" if item["page"] is None else item["page"] + 1,
                "Valor (enmascarado)": item["masked"],
                "Estado": "Eliminado" if item["eliminated"] else "Aún presente",
            }
            for item in report["items"]
        ])

    control = report["control"]
    st.markdown(
        f"**Control:** {control['unselected_total']} no seleccionadas, "
        f"{control['unselected_still_present']} aún presentes en el texto "
        "extraíble del resultado."
    )

    metadata = report["metadata"]
    fields = metadata["fields_with_values"]
    st.markdown(
        f"**Metadatos limpios:** {'sí' if metadata['clean'] else 'no'}"
        + (f" · campos con valor: {', '.join(fields)}" if fields else "")
    )

    st.markdown(f"**Alcance:** {report['scope']}")
    st.markdown("**Limitaciones:**")
    st.markdown("\n".join(f"- {text}" for text in report["limitations"]))


def render_redact_section() -> None:
    """Botón «Redactar» y descarga del PDF redactado."""
    st.header("3. Redactar")
    detections: list[Detection] | None = st.session_state.get("detections")
    has_selection = bool(detections) and bool(selected_ids())
    if not has_selection:
        st.info("Elige al menos un dato para poder redactar.")
    if st.button("Redactar", key="btn-redact", disabled=not has_selection):
        run_redaction()
    output = st.session_state.get("output_bytes")
    if output is not None and not result_is_current():
        st.info("La selección cambió: vuelve a pulsar Redactar")
    elif output is not None:
        st.download_button(
            "Descargar PDF redactado",
            data=output,
            file_name=f"{safe_stem(st.session_state.get('file_name'))}_redactado.pdf",
            mime="application/pdf",
            key="btn-download",
        )


def main() -> None:
    """Punto de entrada principal de la aplicación (se completa en tareas siguientes)."""
    _, detector_demo = load_detector()
    _, verifier_demo = load_verifier()

    render_header(detector_demo, verifier_demo)
    # Red de seguridad: ninguna excepción llega a la UI como traza.
    # Las tareas de redacción y verificación deben usar run_guarded/show_error.
    try:
        if handle_upload() and render_file_info():
            run_detection()
            st.header("2. Revisar datos detectados")
            render_detections()
            st.header("Vista previa")
            render_preview_panel()
            render_redact_section()
            if st.session_state.get("copy_test") and result_is_current():
                render_copy_test()
            if st.session_state.get("report") and result_is_current():
                render_report()
    except Exception as exc:  # noqa: BLE001 - se traduce con show_error
        show_error(exc)
    render_footer()


if __name__ == "__main__":
    main()
