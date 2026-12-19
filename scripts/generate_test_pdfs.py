"""Genera PDFs sintéticos para pruebas y demos de TACHÓN (Integrante 3).

Solo datos evidentemente ficticios (steering privacy.md, regla 5). Los PDFs se
construyen en memoria; solo `write_examples` escribe, y únicamente los ejemplos
públicos en el directorio indicado.

PDFs del plan: mal_tachado.pdf, arriendo_sintetico.pdf, extracto_sintetico.pdf
y sin_datos.pdf. Se conservan además documento_sintetico.pdf y
mal_tachado_sintetico.pdf, de una versión anterior del generador.

Uso:  python scripts/generate_test_pdfs.py
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import pymupdf

# Datos ficticios. El NIT usa un DV válido calculado con el validador del proyecto.
EMAIL = "usuario@example.test"
PHONE = "300 000 0001"
NIT = "800.197.268-4"
CARD = "4111 1111 1111 1111"
CEDULA = "1.000.000.001"

_FONT_SIZE = 11
_LINE_HEIGHT = 26


def _new_pdf(pages: list[list[str]], cover: set[tuple[int, int]] | None = None) -> bytes:
    """Crea un PDF con una página por entrada y una línea de texto por elemento.

    `cover` son pares (página, índice de línea) sobre los que se dibuja un
    rectángulo negro (tachado falso: el texto queda debajo y se puede copiar).
    """
    doc = pymupdf.open()
    for page_no, lines in enumerate(pages):
        page = doc.new_page()
        page.insert_text((72, 60), "Documento sintetico de TACHON", fontsize=14)
        y = 100.0
        for index, line in enumerate(lines):
            page.insert_text((72, y), line, fontsize=_FONT_SIZE)
            if cover and (page_no, index) in cover:
                width = pymupdf.get_text_length(line, fontsize=_FONT_SIZE)
                page.draw_rect(pymupdf.Rect(70, y - 11, 74 + width, y + 4), color=(0, 0, 0), fill=(0, 0, 0))
            y += _LINE_HEIGHT
    doc.set_metadata({})
    data = doc.tobytes()
    doc.close()
    return data


def build_documento_ejemplo() -> bytes:
    """Contrato de arriendo ficticio con los cinco tipos de datos (versión anterior)."""
    return _new_pdf(
        [
            [
                "Contrato de arriendo (ficticio)",
                f"Arrendador: correo {EMAIL}",
                f"Contacto movil {PHONE}",
                f"Proveedor NIT {NIT}",
                f"Pago con tarjeta {CARD}",
                f"Arrendatario CC {CEDULA}",
                "Valor del canon: 1 salario minimo",
            ]
        ]
    )


def build_arriendo_sintetico() -> bytes:
    """Contrato de arriendo corto con correo, móvil, NIT, cédula con contexto y tarjeta."""
    return _new_pdf(
        [
            [
                "Contrato de arriendo de vivienda (ficticio)",
                f"Arrendador: correo {EMAIL}",
                f"Telefono de contacto {PHONE}",
                f"Inmobiliaria NIT {NIT}",
                f"Arrendatario CC {CEDULA}",
                f"Pago del deposito con tarjeta {CARD}",
                "Canon mensual: 1 salario minimo",
                "Duracion del contrato: 12 meses",
            ]
        ]
    )


def build_extracto_sintetico() -> bytes:
    """Extracto de dos páginas con un mismo correo y una misma cédula repetidos."""
    return _new_pdf(
        [
            [
                "Extracto de cuenta (ficticio)",
                f"Titular CC {CEDULA}",
                f"Correo registrado {EMAIL}",
                f"Tarjeta asociada {CARD}",
            ],
            [
                "Detalle de movimientos (ficticio)",
                f"Notificaciones a {EMAIL}",
                f"Movil registrado {PHONE}",
                f"Titular CC {CEDULA}",
                f"Reenviar copia a {EMAIL}",
            ],
        ]
    )


def build_sin_datos() -> bytes:
    """Control: documento con texto pero sin datos personales."""
    return _new_pdf(
        [
            [
                "Acta de reunion (ficticia)",
                "Se aprobo el orden del dia.",
                "Total de asistentes: 12",
                "Fecha de la proxima reunion: 19 de diciembre",
                "Presupuesto aprobado: 4.500.000 pesos",
            ]
        ]
    )


def build_mal_tachado() -> bytes:
    """PDF 'mal tachado': rectángulos negros sobre el móvil y la cédula."""
    return _new_pdf(
        [
            [
                "Comprobante de pago (ficticio)",
                f"Correo de contacto {EMAIL}",
                f"Movil {PHONE}",
                f"Titular CC {CEDULA}",
                "Concepto: arriendo de enero",
            ]
        ],
        cover={(0, 2), (0, 3)},
    )


EXAMPLES: dict[str, Callable[[], bytes]] = {
    "mal_tachado.pdf": build_mal_tachado,
    "arriendo_sintetico.pdf": build_arriendo_sintetico,
    "extracto_sintetico.pdf": build_extracto_sintetico,
    "sin_datos.pdf": build_sin_datos,
    # Versión anterior del generador; se conserva hasta aprobar su retiro.
    "documento_sintetico.pdf": build_documento_ejemplo,
    "mal_tachado_sintetico.pdf": build_mal_tachado,
}


def write_examples(directory: Path) -> list[Path]:
    """Escribe los PDFs de ejemplo (solo sintéticos) en `directory`."""
    directory.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for name, build in EXAMPLES.items():
        path = directory / name
        path.write_bytes(build())
        paths.append(path)
    return paths


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    for path in write_examples(root / "examples"):
        print(f"Generado: {path.relative_to(root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
