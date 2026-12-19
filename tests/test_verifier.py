"""Pruebas de src/verifier.py y de la cadena detectar, redactar y verificar.

Solo datos sintéticos. `test_redaccion_elimina_el_texto` es la prueba central:
demuestra que el texto seleccionado ya no se extrae del PDF resultante,
comprobándolo con PyMuPDF directamente y no con el verificador.
"""

import ast
import logging
import sys
from pathlib import Path

import pymupdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.contracts import Detection  # noqa: E402
from src.pii_detector import detect_pii  # noqa: E402
from src.redactor import redact_pdf  # noqa: E402
from src.verifier import SCOPE, verify_redaction  # noqa: E402

EMAIL = "usuario@example.test"
PHONE = "300 000 0001"
NIT_OK = "800.197.268-4"
CARD = "4111 1111 1111 1111"
CEDULA = "1.000.000.001"
LINES = [
    f"Correo {EMAIL}",
    f"Movil {PHONE}",
    f"NIT {NIT_OK}",
    f"Tarjeta {CARD}",
    f"CC {CEDULA}",
    "Texto comun sin datos",
]


def make_pdf(lines: list[str], *, author: str = "", cover: bool = False) -> bytes:
    """PDF sintético. Con `cover=True` dibuja un rectángulo negro sobre cada línea."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 72.0
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        if cover:
            page.draw_rect(pymupdf.Rect(70, y - 11, 300, y + 4), color=(0, 0, 0), fill=(0, 0, 0))
        y += 24
    if author:
        doc.set_metadata({"author": author, "title": "Documento ficticio"})
    data = doc.tobytes()
    doc.close()
    return data


def full_text(pdf: bytes) -> str:
    doc = pymupdf.open("pdf", pdf)
    text = "".join(page.get_text() for page in doc)
    doc.close()
    return text


def select(dets: list[Detection], types: set[str]) -> list[Detection]:
    return [{**d, "selected": d["type"] in types} for d in dets]  # type: ignore[typeddict-item]


@pytest.fixture()
def original() -> bytes:
    return make_pdf(LINES)


# ------------------------------------------------------------ prueba central


def test_redaccion_elimina_el_texto(original: bytes) -> None:
    """El texto seleccionado ya no se extrae; el no seleccionado sigue."""
    dets = select(detect_pii(original), {"EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"})
    assert {d["type"] for d in dets if d["selected"]} == {"EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"}
    before = full_text(original)
    for value in (EMAIL, PHONE, NIT_OK, CARD, CEDULA):
        assert value in before  # el dato era extraíble antes
    output = redact_pdf(original, dets)
    after = full_text(output)
    for value in (EMAIL, PHONE, NIT_OK, CARD, CEDULA):
        assert value not in after
    assert "Texto comun sin datos" in after


def test_redaccion_conserva_el_resto(original: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL"})
    after = full_text(redact_pdf(original, dets))
    assert EMAIL not in after
    assert PHONE in after and NIT_OK in after and CARD in after and CEDULA in after


def test_pdf_mal_tachado_se_arregla_con_redaccion_real() -> None:
    """Demo: un rectángulo negro tapa pero el texto sigue copiable."""
    mal_tachado = make_pdf(LINES, cover=True)
    assert CEDULA in full_text(mal_tachado)
    dets = select(detect_pii(mal_tachado), {"ID_CO"})
    output = redact_pdf(mal_tachado, dets)
    assert CEDULA not in full_text(output)


# --------------------------------------------------------------- verificador


def test_verificador_pasa_tras_redaccion_real(original: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"})
    output = redact_pdf(original, dets)
    result = verify_redaction(original, output, dets)
    assert result["passed"] is True
    assert [c["found_in_output"] for c in result["checked"]] == [False] * 5
    assert {c["id"] for c in result["checked"]} == {d["id"] for d in dets}
    assert result["metadata"]["clean"] is True
    assert result["metadata"]["fields_with_values"] == []
    assert result["control"] == {"unselected_total": 0, "unselected_still_present": 0}


def test_verificador_control_con_no_seleccionados(original: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL", "CARD"})
    output = redact_pdf(original, dets)
    result = verify_redaction(original, output, dets)
    assert result["passed"] is True
    assert [c["type"] for c in result["checked"]] == ["EMAIL", "CARD"]
    assert result["control"] == {"unselected_total": 3, "unselected_still_present": 3}


def test_verificador_falla_con_mal_tachado() -> None:
    """El verificador no se califica a sí mismo: un tapado sin borrar debe fallar."""
    mal_tachado = make_pdf(LINES, cover=True)
    dets = select(detect_pii(mal_tachado), {"ID_CO", "EMAIL"})
    result = verify_redaction(mal_tachado, mal_tachado + b"\n", dets)
    assert result["passed"] is False
    assert all(c["found_in_output"] is True for c in result["checked"])


def test_verificador_detecta_valor_con_otro_formato_de_espacios() -> None:
    original = make_pdf(["Tarjeta 4111 1111 1111 1111", "Otro texto"])
    dets = select(detect_pii(original), {"CARD"})
    # El resultado conserva los dígitos separados por saltos de línea.
    resultado = make_pdf(["Tarjeta 4111", "1111", "1111 1111", "Otro texto"])
    result = verify_redaction(original, resultado, dets)
    assert result["checked"][0]["found_in_output"] is True
    assert result["passed"] is False


@pytest.mark.parametrize(
    "lineas_resultado",
    [
        ["Correo usuario@", "example.test"],  # partido por salto de línea
        ["Correo usuario@exam-", "ple.test"],  # partido con guion de corte
        ["Correo usuario", "@", "example.test"],  # partido en tres líneas
        ["Correo  usuario@example.test"],  # espacios dobles
    ],
)
def test_verificador_detecta_correo_dividido_por_espacios_guiones_o_saltos(lineas_resultado: list[str]) -> None:
    """Falso aprobado corregido: un valor seleccionado partido sigue contando como presente."""
    original = make_pdf(["Correo usuario@example.test", "Otro texto"])
    dets = select(detect_pii(original), {"EMAIL"})
    resultado = make_pdf([*lineas_resultado, "Otro texto"])
    result = verify_redaction(original, resultado, dets)
    assert result["checked"][0]["found_in_output"] is True
    assert result["passed"] is False


def test_verificador_no_confunde_texto_parecido_con_el_valor() -> None:
    original = make_pdf(["Correo usuario@example.test", "Otro texto"])
    dets = select(detect_pii(original), {"EMAIL"})
    resultado = make_pdf(["Correo usuario2@example.test", "Otro texto"])
    result = verify_redaction(original, resultado, dets)
    assert result["checked"][0]["found_in_output"] is False


def test_verificador_detecta_documento_vaciado(original: bytes) -> None:
    """Si el resultado queda sin los no seleccionados, el control lo delata."""
    dets = select(detect_pii(original), {"EMAIL"})
    vacio = make_pdf(["    "])
    result = verify_redaction(original, vacio, dets)
    assert result["control"]["unselected_total"] == 4
    assert result["control"]["unselected_still_present"] == 0
    assert result["passed"] is False


def test_metadatos_limpios() -> None:
    """La redacción deja los metadatos vacíos o genéricos, comprobado con PyMuPDF directo."""
    sucio = make_pdf(LINES, author="Autor Ficticio")
    doc = pymupdf.open("pdf", sucio)
    assert doc.metadata["author"] == "Autor Ficticio"  # el original sí tenía metadatos
    doc.close()
    dets = select(detect_pii(sucio), {"EMAIL"})
    output = redact_pdf(sucio, dets)
    doc = pymupdf.open("pdf", output)
    meta = doc.metadata
    xmp = doc.get_xml_metadata()
    doc.close()
    for campo in ("title", "author", "subject", "keywords", "creationDate", "modDate"):
        assert not meta[campo]
    assert meta["creator"] in ("", "TACHÓN") and meta["producer"] in ("", "TACHÓN")
    assert not xmp.strip()
    assert "Autor Ficticio" not in str(meta)
    assert verify_redaction(sucio, output, dets)["metadata"] == {"clean": True, "fields_with_values": []}


def test_verificador_detecta_metadatos_con_valores(original: bytes) -> None:
    sucio = make_pdf(LINES, author="Autor Ficticio")
    dets = select(detect_pii(original), {"EMAIL"})
    output = redact_pdf(sucio, dets)
    assert verify_redaction(original, output, dets)["metadata"]["clean"] is True
    result = verify_redaction(original, sucio, select(dets, set()))
    assert result["metadata"]["clean"] is False
    assert "author" in result["metadata"]["fields_with_values"]
    assert "title" in result["metadata"]["fields_with_values"]
    assert result["passed"] is False


def test_verificador_mismo_valor_repetido_solo_una_vez_seleccionado() -> None:
    original = make_pdf([f"A {EMAIL}", f"B {EMAIL}", "Texto comun"])
    dets = detect_pii(original)
    assert len(dets) == 2
    dets[0]["selected"] = True
    output = redact_pdf(original, dets)
    result = verify_redaction(original, output, dets)
    assert result["checked"][0]["found_in_output"] is False
    assert result["control"] == {"unselected_total": 1, "unselected_still_present": 1}
    assert result["passed"] is True


def test_verificador_alcance_declarado(original: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL"})
    result = verify_redaction(original, redact_pdf(original, dets), dets)
    assert result["scope"] == SCOPE
    low = SCOPE.lower()
    for termino in ("texto extraíble", "metadatos", "imágenes", "adjuntos", "escaneados"):
        assert termino in low
    for prohibida in ("100 %", "100%", "elimina todo rastro", "ley 1581", "garantiza"):
        assert prohibida not in low


def test_verificador_sin_selecciones(original: bytes) -> None:
    dets = detect_pii(original)
    result = verify_redaction(original, redact_pdf(original, dets), dets)
    assert result["checked"] == []
    assert result["control"]["unselected_total"] == len(dets)
    assert result["control"]["unselected_still_present"] == len(dets)
    assert result["passed"] is True


# ------------------------------------------------------------------ errores


@pytest.mark.parametrize("malo", [b"", b"no es un pdf"])
def test_verificador_pdf_invalido(original: bytes, malo: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL"})
    with pytest.raises(ValueError) as exc:
        verify_redaction(original, malo, dets)
    assert "pdf" in str(exc.value).lower()
    with pytest.raises(ValueError):
        verify_redaction(malo, original, dets)


def test_verificador_pdf_cifrado(original: bytes) -> None:
    doc = pymupdf.open("pdf", original)
    cifrado = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y")
    doc.close()
    dets = select(detect_pii(original), {"EMAIL"})
    with pytest.raises(ValueError) as exc:
        verify_redaction(original, cifrado, dets)
    assert "cifrado" in str(exc.value).lower()


def test_verificador_resultado_identico_con_seleccion_es_error(original: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL"})
    with pytest.raises(ValueError):
        verify_redaction(original, original, dets)


# ---------------------------------------------------------------- privacidad


def test_verificador_no_modifica_entradas(original: bytes) -> None:
    dets = select(detect_pii(original), {"EMAIL"})
    output = redact_pdf(original, dets)
    copia_original, copia_output = bytes(original), bytes(output)
    copia_dets = [dict(d) for d in dets]
    verify_redaction(original, output, dets)
    assert original == copia_original and output == copia_output
    assert dets == copia_dets


def test_verificador_no_registra_valores(
    original: bytes, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    dets = select(detect_pii(original), {"EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"})
    output = redact_pdf(original, dets)
    with caplog.at_level(logging.DEBUG):
        verify_redaction(original, output, dets)
        with pytest.raises(ValueError) as exc:
            verify_redaction(original, original, dets)
    out = capsys.readouterr()
    todo = caplog.text + out.out + out.err + str(exc.value)
    for value in (EMAIL, PHONE, NIT_OK, CARD, CEDULA, "4111", "800.197"):
        assert value not in todo


def test_verificador_es_independiente_del_redactor() -> None:
    """verifier.py no importa redactor.py ni nada de él."""
    tree = ast.parse((Path(__file__).resolve().parent.parent / "src" / "verifier.py").read_text(encoding="utf-8"))
    nombres: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            nombres += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            nombres.append(node.module or "")
            nombres += [a.name for a in node.names]
    assert not any("redactor" in n for n in nombres)
