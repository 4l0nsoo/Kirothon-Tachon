"""Generador de informe y utilidades de interfaz de TACHÓN.

Funciones puras y pequeñas, sin dependencia de Streamlit. Todo el
procesamiento es local y en bytes en memoria. Los valores detectados solo
salen de este módulo enmascarados (ver `mask_value`); nunca se registran
en logs, consola ni mensajes de excepción.
"""

import pymupdf
import copy
import re

from src.contracts import Detection, VerificationResult

_MASK = "*"

_UNKNOWN_MASK = "***"

_LIMITATIONS: list[str] = [
    "No se comprobaron imágenes, adjuntos ni PDFs escaneados.",
    "La comprobación se limita al texto extraíble y a los metadatos del PDF resultante.",
]


def _mask_all(value: str) -> str:
    """Enmascara todos los caracteres; el resultado nunca es vacío."""
    return _MASK * len(value) if value else _MASK * 3


def _keep_last_alnum(value: str, keep: int) -> str:
    """Enmascara letras y dígitos salvo los últimos `keep`; conserva separadores."""
    remaining = keep
    out: list[str] = []
    for ch in reversed(value):
        if not ch.isalnum():
            out.append(ch)
        elif remaining > 0:
            out.append(ch)
            remaining -= 1
        else:
            out.append(_MASK)
    return "".join(reversed(out))


def _keep_last_chars(value: str, keep: int) -> str:
    """Enmascara letras y dígitos salvo los últimos `keep` caracteres."""
    head, tail = value[:-keep], value[-keep:]
    return re.sub(r"[^\W_]", _MASK, head) + tail


def _mask_email(value: str) -> str:
    local, sep, domain = value.partition("@")
    if not sep or not local or not domain:
        return _keep_last_chars(value, 2)
    return f"{local[0]}***@{domain}"


def mask_value(det_type: str, value: str) -> str:
    """Enmascara un valor según su tipo y deja visible solo un sufijo corto.

    Reglas: EMAIL conserva la primera letra y el dominio; PHONE_CO y CARD
    dejan los últimos 4 dígitos; ID_CO los últimos 3; NIT y tipos
    desconocidos los últimos 2 caracteres. Los separadores se conservan en
    los tipos numéricos. Valores de 4 caracteres o menos se enmascaran por
    completo. La salida nunca es igual a la entrada.
    """
    if len(value) <= 4:
        return _mask_all(value)

    if det_type == "EMAIL":
        masked = _mask_email(value)
    elif det_type in ("PHONE_CO", "CARD"):
        masked = _keep_last_alnum(value, 4)
    elif det_type == "ID_CO":
        masked = _keep_last_alnum(value, 3)
    elif det_type == "NIT":
        masked = _keep_last_chars(value, 2)
    else:
        masked = _MASK * (len(value) - 2) + value[-2:]

    # Respaldo: si por separadores o formato no cambió nada, se enmascara todo.
    return _mask_all(value) if masked == value else masked


def generate_report(detections: list[Detection], result: VerificationResult) -> dict:
    """Arma el informe de verificación con valores siempre enmascarados.

    Cruza `result["checked"]` con `detections` por `id`. El `value` de cada
    Detection solo se pasa a `mask_value`; nunca se incluye en claro.
    """
    by_id: dict[str, Detection] = {d["id"]: d for d in detections}

    items: list[dict] = []
    for entry in result["checked"]:
        det = by_id.get(entry["id"])
        if det is None:
            masked, page = _UNKNOWN_MASK, None
        else:
            masked, page = mask_value(det["type"], det["value"]), det["page"]
        items.append(
            {
                "id": entry["id"],
                "type": entry["type"],
                "page": page,
                "masked": masked,
                "eliminated": not entry["found_in_output"],
            }
        )

    total = len(items)
    still_present = sum(1 for it in items if not it["eliminated"])
    passed = bool(result["passed"])

    if passed:
        verdict = (
            "No se encontraron las coincidencias seleccionadas "
            "en el texto extraíble del resultado"
        )
    else:
        verdict = (
            f"Se encontraron {still_present} de {total} coincidencias "
            "seleccionadas en el texto extraíble del resultado"
        )

    return {
        "verdict": verdict,
        "summary": {
            "selected_total": total,
            "eliminated": total - still_present,
            "still_present": still_present,
            "passed": passed,
        },
        "items": items,
        "control": copy.deepcopy(result["control"]),
        "metadata": copy.deepcopy(result["metadata"]),
        "scope": result["scope"],
        "limitations": list(_LIMITATIONS),
    }


def _normalize_ws(text: str) -> str:
    """Colapsa cualquier secuencia de espacios en blanco a un espacio y recorta."""
    return " ".join(text.split())


def count_matches(page_texts: list[dict], detections: list[Detection]) -> int:
    """Cuenta las Detecciones seleccionadas cuyo valor aparece en el texto de su página.

    Normaliza espacios en ambos lados antes de comparar. Una página ausente
    de `page_texts` no produce coincidencia. Solo devuelve un conteo.
    """
    texts: dict[int, str] = {
        p["page"]: _normalize_ws(p["text"]) for p in page_texts
    }
    total = 0
    for det in detections:
        if not det["selected"]:
            continue
        page_text = texts.get(det["page"])
        if page_text is None:
            continue
        needle = _normalize_ws(det["value"])
        if needle and needle in page_text:
            total += 1
    return total


def inspect_pdf(pdf_bytes: bytes) -> dict:
    """Devuelve `{"pages": int, "has_text": bool}` de un PDF en memoria.

    Lanza `ValueError` en español, sin contenido del documento, si el PDF
    es inválido o está cifrado. Cualquier otro fallo se informa con un
    mensaje genérico. El documento siempre se cierra.
    """
    doc = None
    try:
        try:
            doc = pymupdf.open("pdf", pdf_bytes)
        except Exception:
            raise ValueError("El archivo no es un PDF válido") from None
        if doc.needs_pass or doc.is_encrypted:
            raise ValueError("El PDF está cifrado y no se puede procesar")
        has_text = any(page.get_text().strip() for page in doc)
        return {"pages": doc.page_count, "has_text": has_text}
    except ValueError:
        raise
    except Exception:
        raise ValueError("Error al procesar el PDF") from None
    finally:
        if doc is not None:
            doc.close()


def default_selection(detections: list[Detection]) -> set[str]:
    """Devuelve los `id` de las Detecciones con confianza «alta»."""
    return {d["id"] for d in detections if d["confidence"] == "alta"}


def group_by_type(detections: list[Detection]) -> dict[str, list[Detection]]:
    """Agrupa las Detecciones por `type` conservando el orden de aparición."""
    groups: dict[str, list[Detection]] = {}
    for det in detections:
        groups.setdefault(det["type"], []).append(det)
    return groups


def apply_selection(
    detections: list[Detection], selected_ids: set[str]
) -> list[Detection]:
    """Devuelve copias con `selected` ajustado; no modifica la entrada."""
    result: list[Detection] = []
    for det in detections:
        new_det = copy.deepcopy(det)
        new_det["selected"] = det["id"] in selected_ids
        result.append(new_det)
    return result


TYPE_COLORS: dict[str, tuple[float, float, float]] = {
    "EMAIL": (0.12, 0.47, 0.71),     # azul
    "PHONE_CO": (0.17, 0.63, 0.17),  # verde
    "NIT": (1.00, 0.50, 0.05),       # naranja
    "CARD": (0.84, 0.15, 0.16),      # rojo
    "ID_CO": (0.58, 0.40, 0.74),     # morado
}
_DEFAULT_COLOR: tuple[float, float, float] = (0.5, 0.5, 0.5)


def render_preview(
    pdf_bytes: bytes,
    page: int,
    detections: list[Detection],
    zoom: float = 1.5,
) -> bytes:
    """Renderiza una página a PNG con cajas de color sobre las Detecciones.

    Trabaja solo en memoria: el documento no se guarda y siempre se cierra.
    Lanza `ValueError` en español, sin contenido del documento.
    """
    doc = None
    try:
        try:
            doc = pymupdf.open("pdf", pdf_bytes)
        except Exception:
            raise ValueError("El archivo no es un PDF válido") from None
        if page < 0 or page >= doc.page_count:
            raise ValueError("La página solicitada no existe en el documento")
        pdf_page = doc[page]
        for det in detections:
            if det["page"] != page:
                continue
            color = TYPE_COLORS.get(det["type"], _DEFAULT_COLOR)
            pdf_page.draw_rect(
                pymupdf.Rect(det["bbox"]),
                color=color,
                fill=color,
                width=1.0,
                fill_opacity=0.3,
                stroke_opacity=1.0,
            )
        pix = pdf_page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        return pix.tobytes("png")
    except ValueError:
        raise
    except Exception:
        raise ValueError("Error al generar la vista previa") from None
    finally:
        if doc is not None:
            doc.close()
