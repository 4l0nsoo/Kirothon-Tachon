"""TACHÓN - Detección de datos personales (Integrante 3).

`find_candidates` trabaja sobre texto plano. `detect_pii` lo integra con
`extract_text` y `locate_value` para producir un `Detection` por cada bbox.

Privacidad: este módulo no imprime ni registra valores detectados, y los
errores no incluyen contenido del documento.

Limitaciones conocidas:
- `locate_value` busca el texto exacto. Un valor partido entre dos líneas del
  PDF no se localiza y, por tanto, no se reporta.
- `search_for` no distingue mayúsculas y localiza todas las apariciones del
  mismo valor en la página. Cada aparición toma el tipo de su propio
  candidato; las que no tienen candidato propio heredan el de mayor rango,
  de modo que el valor se reporta (y puede redactarse) en todas partes.
  Si el número de apariciones en el texto no coincide con el de bboxes, todos
  los bboxes usan el tipo de mayor rango.
- No hay OCR: los PDFs escaneados no se analizan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.contracts import Detection, DetType
from src.text_extractor import extract_text, locate_value
from src.validators import luhn_ok, nit_dv_ok

# Prioridad de solapamiento (mayor primero): CARD, NIT, EMAIL, PHONE_CO, ID_CO.
_PRIORITY: tuple[DetType, ...] = ("CARD", "NIT", "EMAIL", "PHONE_CO", "ID_CO")

# Orden para descartar bboxes contenidos en otro bbox. ID_CO con contexto
# explícito prevalece sobre PHONE_CO (una cédula que empieza por 3 no es teléfono).
_BBOX_RANK: tuple[DetType, ...] = ("CARD", "NIT", "EMAIL", "ID_CO", "PHONE_CO")

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?57[\s.-]?)?3\d{2}[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")
_NIT_RE = re.compile(r"(?<![\d.])(?:\d{1,3}(?:\.\d{3}){2}|\d{8,10})-\d(?!\d)")
_NIT_LABEL_RE = re.compile(r"\bNIT\b\W{0,10}$", re.IGNORECASE)
_CARD_SCAN_RE = re.compile(r"(?<!\d)(?<!\d-)(?=(?P<card>\d(?:[ -]?\d){12,18})(?!\d|[.,]\d))")
_ID_RE = re.compile(
    r"(?<![A-Za-zÁ-ú])"
    r"(?:C\.?\s?C\.?|c[eé]dula|documento|identificaci[oó]n)"
    r"(?![A-Za-zÁ-ú])"
    r"(?:\s+(?:de\s+ciudadan[ií]a|n[uú]mero|no\.?|n[º°o]\.?|#))?"
    r"[\s:.#-]*"
    r"(?P<num>\d{1,3}(?:\.\d{3}){1,3}|\d{6,10})(?!\d)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Candidate:
    """Coincidencia sobre texto plano. `value` nunca debe registrarse."""

    type: DetType
    value: str
    start: int
    end: int
    confidence: str
    rule: str


def _digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def _overlaps(start: int, end: int, taken: list[tuple[int, int]]) -> bool:
    return any(start < t_end and t_start < end for t_start, t_end in taken)


def _card_candidates(text: str) -> list[Candidate]:
    found: list[Candidate] = []
    # Se prueba cada posición de inicio: un número vecino que no pasa Luhn
    # no debe ocultar una tarjeta válida contigua.
    for m in _CARD_SCAN_RE.finditer(text):
        value = m.group("card")
        n = len(_digits(value))
        if not 13 <= n <= 19 or not luhn_ok(value):
            continue
        confidence = "alta" if n in (15, 16) else "media"
        found.append(Candidate("CARD", value, m.start("card"), m.end("card"), confidence, "luhn_ok"))
    return found


def _nit_candidates(text: str) -> list[Candidate]:
    found: list[Candidate] = []
    for m in _NIT_RE.finditer(text):
        body, dv = m.group().rsplit("-", 1)
        if nit_dv_ok(_digits(body), dv):
            found.append(Candidate("NIT", m.group(), m.start(), m.end(), "alta", "nit_dv_ok"))
        elif _NIT_LABEL_RE.search(text[max(0, m.start() - 15) : m.start()]):
            found.append(Candidate("NIT", m.group(), m.start(), m.end(), "media", "ctx:nit"))
    return found


def _email_candidates(text: str) -> list[Candidate]:
    return [Candidate("EMAIL", m.group(), m.start(), m.end(), "alta", "regex_email") for m in _EMAIL_RE.finditer(text)]


def _phone_candidates(text: str) -> list[Candidate]:
    return [
        Candidate("PHONE_CO", m.group(), m.start(), m.end(), "alta", "regex_phone_co")
        for m in _PHONE_RE.finditer(text)
    ]


def _id_candidates(text: str) -> list[Candidate]:
    found: list[Candidate] = []
    for m in _ID_RE.finditer(text):
        if 6 <= len(_digits(m.group("num"))) <= 10:
            found.append(Candidate("ID_CO", m.group("num"), m.start("num"), m.end("num"), "media", "ctx:cedula"))
    return found


def find_candidates(text: str) -> list[Candidate]:
    """Busca datos personales en texto plano y resuelve solapamientos.

    Prioridad: CARD, NIT, EMAIL, PHONE_CO, ID_CO. Excepción: un ID_CO con
    contexto explícito reserva su número frente a PHONE_CO, de modo que una
    cédula que empieza por 3 no se reporta como teléfono. Devuelve los
    candidatos ordenados por posición.
    """
    finders = {
        "CARD": _card_candidates,
        "NIT": _nit_candidates,
        "EMAIL": _email_candidates,
        "PHONE_CO": _phone_candidates,
        "ID_CO": _id_candidates,
    }
    raw = {t: finders[t](text) for t in _PRIORITY}
    taken: list[tuple[int, int]] = []
    accepted: list[Candidate] = []

    def accept(cands: list[Candidate]) -> list[Candidate]:
        kept: list[Candidate] = []
        for c in sorted(cands, key=lambda c: (-(c.end - c.start), c.start)):
            if not _overlaps(c.start, c.end, taken):
                taken.append((c.start, c.end))
                kept.append(c)
        return kept

    for t in ("CARD", "NIT", "EMAIL"):
        accepted.extend(accept(raw[t]))
    ids = [c for c in raw["ID_CO"] if not _overlaps(c.start, c.end, taken)]
    id_spans = [(c.start, c.end) for c in ids]
    phones = [c for c in raw["PHONE_CO"] if not _overlaps(c.start, c.end, id_spans)]
    accepted.extend(accept(phones))
    accepted.extend(accept(ids))
    return sorted(accepted, key=lambda c: (c.start, c.end))


def _contains(outer: list[float], inner: list[float], tol: float = 0.5) -> bool:
    return (
        outer[0] - tol <= inner[0]
        and outer[1] - tol <= inner[1]
        and outer[2] + tol >= inner[2]
        and outer[3] + tol >= inner[3]
    )


def _area(bbox: list[float]) -> float:
    return max(0.0, bbox[2] - bbox[0]) * max(0.0, bbox[3] - bbox[1])


def _occurrence_starts(text: str, value: str) -> list[int]:
    """Posiciones (sin solapar, sin distinguir mayúsculas) donde aparece `value`."""
    haystack, needle = text.lower(), value.lower()
    starts: list[int] = []
    pos = haystack.find(needle)
    while pos != -1:
        starts.append(pos)
        pos = haystack.find(needle, pos + len(needle))
    return starts


_Item = tuple[int, DetType, str, list[float], str, str]  # página, tipo, valor, bbox, confianza, regla


def _items_for_value(pdf_bytes: bytes, page: int, text: str, cands: list[Candidate]) -> list[_Item]:
    """Localiza un valor y asigna a cada bbox el tipo de su propia aparición.

    `cands` son los candidatos de la página con el mismo valor. Cada aparición
    en el texto toma el tipo del candidato que empieza en ella. Una aparición
    sin candidato propio (otra línea sin contexto, o dentro de otro dato)
    hereda el candidato de mayor rango, para redactar el valor en todas partes.
    Si el número de apariciones no coincide con el de bboxes, todos los bboxes
    usan ese candidato de mayor rango.
    """
    value = cands[0].value
    rank = {t: i for i, t in enumerate(_BBOX_RANK)}
    best = min(cands, key=lambda c: rank[c.type])
    bboxes = locate_value(pdf_bytes, page, value)
    starts = _occurrence_starts(text, value)
    by_start = {c.start: c for c in cands}
    chosen = [by_start.get(s, best) for s in starts] if len(starts) == len(bboxes) else [best] * len(bboxes)
    return [(page, c.type, c.value, bbox, c.confidence, c.rule) for bbox, c in zip(bboxes, chosen)]


def detect_pii(pdf_bytes: bytes) -> list[Detection]:
    """Detecta datos personales en un PDF con texto extraíble.

    Devuelve un `Detection` por cada bbox localizado, con id `p{page}-{type}-{n}`
    y `selected=False`, ordenados por página y posición.

    Raises:
        ValueError: PDF inválido, cifrado o sin texto (mensaje sin contenido).
    """
    items: list[_Item] = []
    for page_info in extract_text(pdf_bytes):
        page = int(page_info["page"])
        text = page_info["text"]
        by_value: dict[str, list[Candidate]] = {}
        for cand in find_candidates(text):
            by_value.setdefault(cand.value, []).append(cand)
        for cands in by_value.values():
            items.extend(_items_for_value(pdf_bytes, page, text, cands))

    rank = {t: i for i, t in enumerate(_BBOX_RANK)}

    def is_shadowed(item: _Item) -> bool:
        page, dtype, bbox = item[0], item[1], item[3]
        for other in items:
            if other is item or other[0] != page or not _contains(other[3], bbox):
                continue
            if other[1] != dtype and rank[other[1]] < rank[dtype]:
                return True  # contenido en un dato de mayor prioridad
            if other[1] == dtype and _area(other[3]) > _area(bbox) + 1e-6:
                return True  # anidado en un valor más largo del mismo tipo
        return False

    kept: list[_Item] = []
    for item in items:
        if is_shadowed(item):
            continue
        if any(k[0] == item[0] and k[1] == item[1] and _contains(k[3], item[3]) and _contains(item[3], k[3]) for k in kept):
            continue  # mismo tipo y mismo bbox ya registrado
        kept.append(item)
    kept.sort(key=lambda it: (it[0], it[3][1], it[3][0]))

    counters: dict[tuple[int, str], int] = {}
    detections: list[Detection] = []
    for page, dtype, value, bbox, confidence, rule in kept:
        n = counters.get((page, dtype), 0)
        counters[(page, dtype)] = n + 1
        detections.append(
            {
                "id": f"p{page}-{dtype}-{n}",
                "type": dtype,
                "value": value,
                "page": page,
                "bbox": [float(v) for v in bbox],
                "confidence": "alta" if confidence == "alta" else "media",
                "rule": rule,
                "selected": False,
            }
        )
    return detections
