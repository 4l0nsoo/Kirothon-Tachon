"""Pruebas obligatorias de privacidad (steering privacy.md). Solo datos sintéticos."""

import logging
import re
import sys
from pathlib import Path

import pymupdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pii_detector import detect_pii  # noqa: E402
from src.redactor import redact_pdf  # noqa: E402
from src.verifier import verify_redaction  # noqa: E402

VALORES = [
    "usuario@example.test",
    "300 000 0001",
    "800.197.268-4",
    "4111 1111 1111 1111",
    "1.000.000.001",
]
LINEAS = [
    "Correo usuario@example.test",
    "Movil 300 000 0001",
    "NIT 800.197.268-4",
    "Tarjeta 4111 1111 1111 1111",
    "CC 1.000.000.001",
]

# Patrones de datos personales que no deben aparecer en logs ni consola.
PATRONES = [
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(?<!\d)3\d{2}[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"),
    re.compile(r"\d{1,3}(?:\.\d{3}){2}-\d"),
    re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)"),
    re.compile(r"(?<!\d)\d{1,3}(?:\.\d{3}){2,3}(?!\d)"),
]


def _pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    for i, linea in enumerate(LINEAS):
        page.insert_text((72, 72 + 24 * i), linea, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_no_se_registran_valores(caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]) -> None:
    """Flujo completo con logging en DEBUG: cero coincidencias de datos personales."""
    original = _pdf()
    mensajes_error: list[str] = []
    with caplog.at_level(logging.DEBUG):
        dets = detect_pii(original)
        for d in dets:
            d["selected"] = True
        output = redact_pdf(original, dets)
        verify_redaction(original, output, dets)
        for malo in (b"no es pdf", b""):
            for fn in (detect_pii,):
                with pytest.raises(ValueError) as exc:
                    fn(malo)
                mensajes_error.append(str(exc.value))
        with pytest.raises(ValueError) as exc:
            verify_redaction(original, original, dets)
        mensajes_error.append(str(exc.value))
    out = capsys.readouterr()
    capturado = "\n".join([caplog.text, out.out, out.err, *mensajes_error])
    for valor in VALORES:
        assert valor not in capturado
    for patron in PATRONES:
        assert patron.findall(capturado) == []


def test_original_intacto() -> None:
    """El original no se modifica: mismos bytes y el texto sigue extraíble."""
    original = _pdf()
    copia = bytes(original)
    dets = detect_pii(original)
    for d in dets:
        d["selected"] = True
    output = redact_pdf(original, dets)
    verify_redaction(original, output, dets)
    assert original == copia
    assert output != original
    doc = pymupdf.open("pdf", original)
    texto = doc[0].get_text()
    doc.close()
    for valor in VALORES:
        assert valor in texto


def test_no_se_escriben_archivos_temporales(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """El flujo no crea archivos en el directorio de trabajo."""
    monkeypatch.chdir(tmp_path)
    original = _pdf()
    dets = detect_pii(original)
    for d in dets:
        d["selected"] = True
    verify_redaction(original, redact_pdf(original, dets), dets)
    assert list(tmp_path.iterdir()) == []


def test_streamlit_sin_telemetria() -> None:
    config = Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml"
    contenido = config.read_text(encoding="utf-8")
    assert re.search(r"gatherUsageStats\s*=\s*false", contenido)
