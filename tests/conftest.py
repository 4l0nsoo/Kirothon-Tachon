"""Configuración común de pytest (Integrante 3).

Hace importable `src` y `scripts/` y expone como fixtures los PDFs sintéticos
del generador, para que las pruebas no dependan de archivos binarios.
"""

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
for ruta in (RAIZ, RAIZ / "scripts"):
    if str(ruta) not in sys.path:
        sys.path.insert(0, str(ruta))

import generate_test_pdfs as gen  # noqa: E402


@pytest.fixture()
def pdf_arriendo() -> bytes:
    return gen.build_arriendo_sintetico()


@pytest.fixture()
def pdf_extracto() -> bytes:
    return gen.build_extracto_sintetico()


@pytest.fixture()
def pdf_sin_datos() -> bytes:
    return gen.build_sin_datos()


@pytest.fixture()
def pdf_mal_tachado() -> bytes:
    return gen.build_mal_tachado()
