"""TACHÓN - Verificador de redacción (Integrante 3).

Independencia: este módulo abre el PDF resultante con código propio y no
importa nada de `redactor.py` (ni de `text_extractor.py`). Así la verificación
no se califica a sí misma.

Privacidad: no imprime ni registra valores; los errores no incluyen contenido.
"""

from __future__ import annotations

import re

import pymupdf

from src.contracts import Detection, VerificationResult

SCOPE = (
    "Se comprobó el texto extraíble de todas las páginas del PDF resultante y sus "
    "metadatos (campos del documento y XMP). No se comprobaron imágenes, adjuntos, "
    "anotaciones, capas ni PDFs escaneados (no hay OCR). Un resultado sin coincidencias "
    "solo indica que no se encontraron las coincidencias seleccionadas en el texto "
    "extraíble del resultado; no descarta otros datos personales no detectados."
)

_NUMERIC_TYPES = frozenset({"PHONE_CO", "CARD", "ID_CO", "NIT"})
_METADATA_FIELDS = ("title", "author", "subject", "keywords", "creator", "producer", "creationDate", "modDate")
_GENERIC_VALUES = {"creator": {"", "TACHÓN"}, "producer": {"", "TACHÓN"}}
_CLIP_MARGIN = 1.0


def _open(data: bytes, label: str) -> pymupdf.Document:
    try:
        doc = pymupdf.open("pdf", data)
    except Exception:
        raise ValueError(f"El {label} no es un PDF válido") from None
    if doc.is_encrypted:
        doc.close()
        raise ValueError(f"El {label} está cifrado y no se puede verificar")
    return doc


_SEPARATORS = re.compile(r"[\s\-\u00ad\u2010-\u2015]+")


def _norm(text: str) -> str:
    """Minúsculas y sin espacios, saltos de línea ni guiones (incluido el de corte)."""
    return _SEPARATORS.sub("", text).lower()


def _digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def _key(detection: Detection) -> str:
    """Forma comparable del valor: solo dígitos para tipos numéricos."""
    value = detection["value"]
    return _digits(value) if detection["type"] in _NUMERIC_TYPES else _norm(value)


def _contains(text: str, detection: Detection) -> bool:
    key = _key(detection)
    if not key:
        return False
    haystack = _digits(text) if detection["type"] in _NUMERIC_TYPES else _norm(text)
    return key in haystack


def _page_texts(doc: pymupdf.Document) -> list[str]:
    return [page.get_text("text") for page in doc]


def _present_anywhere(texts: list[str], detection: Detection) -> bool:
    return any(_contains(t, detection) for t in texts)


def _present_in_bbox(doc: pymupdf.Document, detection: Detection) -> bool:
    page_no = detection["page"]
    if page_no < 0 or page_no >= len(doc):
        return False
    x0, y0, x1, y1 = detection["bbox"]
    rect = pymupdf.Rect(x0, y0, x1, y1) + (-_CLIP_MARGIN, -_CLIP_MARGIN, _CLIP_MARGIN, _CLIP_MARGIN)
    return _contains(doc[page_no].get_text("text", clip=rect), detection)


def _metadata_report(doc: pymupdf.Document) -> dict:
    meta = doc.metadata or {}
    fields = [
        name
        for name in _METADATA_FIELDS
        if (meta.get(name) or "").strip() and meta.get(name) not in _GENERIC_VALUES.get(name, set())
    ]
    try:
        if (doc.get_xml_metadata() or "").strip():
            fields.append("xmp")
    except Exception:
        fields.append("xmp")
    return {"clean": not fields, "fields_with_values": fields}


def verify_redaction(original: bytes, output: bytes, detections: list[Detection]) -> VerificationResult:
    """Comprueba que lo seleccionado ya no está en el texto extraíble del resultado.

    - `checked`: por cada detección seleccionada, si su valor sigue en el texto
      extraíble del resultado. Si el mismo valor pertenece también a una
      detección no seleccionada, solo se mira la zona de la detección.
    - `control`: cuántas detecciones no seleccionadas siguen presentes. Demuestra
      que el verificador sí lee texto y que la redacción no borró de más.
    - `metadata`: campos con valores en los metadatos del resultado.
    - `passed`: nada seleccionado queda, el control está completo y los
      metadatos están limpios. Su alcance está en `scope`.

    Raises:
        ValueError: PDF inválido o cifrado, o resultado idéntico al original
            cuando hay detecciones seleccionadas (mensajes sin contenido).
    """
    original_doc = _open(original, "PDF original")
    original_doc.close()
    selected = [d for d in detections if d.get("selected", False)]
    unselected = [d for d in detections if not d.get("selected", False)]
    if selected and original == output:
        raise ValueError("El PDF resultante es idéntico al original: la redacción no se aplicó")

    doc = _open(output, "PDF resultante")
    try:
        texts = _page_texts(doc)
        selected_keys = {_key(d) for d in selected}
        unselected_keys = {_key(d) for d in unselected}

        checked: list[dict] = []
        for d in selected:
            if _key(d) in unselected_keys:
                found = _present_in_bbox(doc, d)
            else:
                found = _present_anywhere(texts, d)
            checked.append({"id": d["id"], "type": d["type"], "found_in_output": found})

        # Control: se excluyen no seleccionados cuyo valor se confunde con uno
        # seleccionado (uno contenido en el otro, pero no iguales).
        control_items = [
            d
            for d in unselected
            if _key(d) in selected_keys
            or not any(k and _key(d) and (k in _key(d) or _key(d) in k) for k in selected_keys)
        ]
        still_present = sum(1 for d in control_items if _present_anywhere(texts, d))
        control = {"unselected_total": len(control_items), "unselected_still_present": still_present}
        metadata = _metadata_report(doc)
    finally:
        doc.close()

    passed = (
        not any(c["found_in_output"] for c in checked)
        and control["unselected_still_present"] == control["unselected_total"]
        and metadata["clean"]
    )
    return {"checked": checked, "control": control, "metadata": metadata, "passed": passed, "scope": SCOPE}
