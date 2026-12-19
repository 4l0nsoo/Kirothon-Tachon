"""Contrato congelado de TACHÓN (fuente de verdad de tipos).

Reglas generales:
- Todas las funciones del proyecto reciben y devuelven bytes en memoria.
  No se escriben archivos temporales con contenido del documento.
- Páginas desde 0. Coordenadas de PyMuPDF en puntos: [x0, y0, x1, y1],
  con origen arriba a la izquierda.
- Los módulos lanzan ValueError con mensaje en español y sin contenido
  del documento (PDF inválido, cifrado, sin texto).
- Nunca registrar `Detection["value"]` en logs, consola ni excepciones.

Firmas de referencia (solo documentación, no se implementan aquí):
    extract_text(pdf_bytes: bytes) -> list[dict]
    locate_value(pdf_bytes: bytes, page: int, value: str) -> list[list[float]]
    detect_pii(pdf_bytes: bytes) -> list[Detection]
    redact_pdf(pdf_bytes: bytes, detections: list[Detection]) -> bytes
    verify_redaction(original: bytes, output: bytes,
                     detections: list[Detection]) -> VerificationResult
    generate_report(detections: list[Detection],
                    result: VerificationResult) -> dict

Este contrato solo se cambia con acuerdo de los tres integrantes.
"""

from typing import Literal, TypedDict

DetType = Literal["EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"]

class PageText(TypedDict):
    page: int
    text: str


class Detection(TypedDict):
    id: str  # único y estable: "p0-EMAIL-0"
    type: DetType
    value: str  # el dato tal como aparece. NUNCA a logs ni consola
    page: int
    bbox: list[float]  # coordenadas PyMuPDF [x0, y0, x1, y1]
    confidence: Literal["alta", "media"]
    rule: str  # "regex_email", "luhn_ok", "nit_dv_ok", "ctx:cedula"...
    selected: bool  # el detector siempre devuelve False


class VerificationResult(TypedDict):
    checked: list[dict]  # [{"id", "type", "found_in_output": bool}]
    control: dict  # {"unselected_total", "unselected_still_present"}
    metadata: dict  # {"clean": bool, "fields_with_values": list[str]}
    passed: bool
    scope: str  # texto fijo que declara qué se comprobó y qué no
