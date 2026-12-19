"""Pruebas del generador de PDFs sintéticos y de los ejemplos del repositorio."""

import re
import sys
from pathlib import Path

import pymupdf

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import generate_test_pdfs as gen  # noqa: E402
from src.pii_detector import detect_pii  # noqa: E402
from src.redactor import redact_pdf  # noqa: E402
from src.verifier import verify_redaction  # noqa: E402

TIPOS = ["EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"]
NOMBRES_PLAN = ("mal_tachado.pdf", "arriendo_sintetico.pdf", "extracto_sintetico.pdf", "sin_datos.pdf")


def _texto(pdf: bytes) -> str:
    doc = pymupdf.open("pdf", pdf)
    t = "".join(p.get_text() for p in doc)
    doc.close()
    return t


def test_documento_de_ejemplo_tiene_los_cinco_tipos() -> None:
    dets = detect_pii(gen.build_documento_ejemplo())
    assert sorted({d["type"] for d in dets}) == sorted(TIPOS)


def test_mal_tachado_conserva_el_texto_bajo_los_rectangulos() -> None:
    pdf = gen.build_mal_tachado()
    dets = detect_pii(pdf)
    assert {"ID_CO", "PHONE_CO"} <= {d["type"] for d in dets}
    doc = pymupdf.open("pdf", pdf)
    assert len(doc[0].get_drawings()) >= 2  # hay rectángulos dibujados
    doc.close()
    for d in dets:
        if d["type"] in ("ID_CO", "PHONE_CO"):
            assert d["value"] in _texto(pdf)  # Ctrl+A y copiar lo recupera


def test_mal_tachado_se_redacta_y_verifica() -> None:
    pdf = gen.build_mal_tachado()
    dets = detect_pii(pdf)
    for d in dets:
        d["selected"] = True
    out = redact_pdf(pdf, dets)
    resultado = verify_redaction(pdf, out, dets)
    assert resultado["passed"] is True
    for d in dets:
        assert d["value"] not in _texto(out)


def test_ejemplos_sin_metadatos_personales_y_con_datos_ficticios() -> None:
    for build in (gen.build_documento_ejemplo, gen.build_mal_tachado):
        doc = pymupdf.open("pdf", build())
        meta = doc.metadata
        doc.close()
        for campo in ("title", "author", "subject", "keywords"):
            assert not meta.get(campo)


def test_solo_datos_sinteticos() -> None:
    sintetico = {
        "usuario@example.test", "300 000 0001", "1.000.000.001", "4111 1111 1111 1111",
    }
    for build in (gen.build_documento_ejemplo, gen.build_mal_tachado):
        for d in detect_pii(build()):
            if d["type"] == "EMAIL":
                assert d["value"].endswith("@example.test")
            elif d["type"] == "CARD":
                assert d["value"] in sintetico or re.fullmatch(r"[\d ]+", d["value"])
            elif d["type"] in ("PHONE_CO", "ID_CO"):
                assert d["value"] in sintetico or d["value"].replace(" ", "").replace(".", "") in {
                    "3000000001", "1000000001", "573000000001"
                }


def test_write_examples_escribe_solo_en_el_directorio_indicado(tmp_path: Path) -> None:
    rutas = gen.write_examples(tmp_path)
    assert {r.name for r in rutas} == set(NOMBRES_PLAN) | {"documento_sintetico.pdf", "mal_tachado_sintetico.pdf"}
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(r.name for r in rutas)
    for r in rutas:
        assert r.read_bytes().startswith(b"%PDF")


def test_examples_del_repositorio_son_los_generados() -> None:
    ejemplos = RAIZ / "examples"
    for nombre, build in (
        ("documento_sintetico.pdf", gen.build_documento_ejemplo),
        ("mal_tachado_sintetico.pdf", gen.build_mal_tachado),
        ("mal_tachado.pdf", gen.build_mal_tachado),
        ("arriendo_sintetico.pdf", gen.build_arriendo_sintetico),
        ("extracto_sintetico.pdf", gen.build_extracto_sintetico),
        ("sin_datos.pdf", gen.build_sin_datos),
    ):
        ruta = ejemplos / nombre
        assert ruta.exists(), f"falta {nombre}; ejecuta scripts/generate_test_pdfs.py"
        assert _texto(ruta.read_bytes()) == _texto(build())


# ------------------------------------------------ los cuatro PDFs del plan


def test_arriendo_sintetico_tiene_los_cinco_tipos(pdf_arriendo: bytes) -> None:
    assert sorted({d["type"] for d in detect_pii(pdf_arriendo)}) == sorted(TIPOS)


def test_extracto_sintetico_tiene_dos_paginas_y_un_dato_repetido(pdf_extracto: bytes) -> None:
    doc = pymupdf.open("pdf", pdf_extracto)
    assert len(doc) == 2
    doc.close()
    dets = detect_pii(pdf_extracto)
    assert {d["page"] for d in dets} == {0, 1}
    repetidos = [d for d in dets if d["value"] == "usuario@example.test"]
    assert len(repetidos) >= 3
    assert {d["page"] for d in repetidos} == {0, 1}


def test_extracto_seleccion_parcial_de_un_valor_repetido(pdf_extracto: bytes) -> None:
    """Se selecciona solo una aparición: el verificador revisa su zona y no falla por las otras."""
    dets = detect_pii(pdf_extracto)
    repetidos = [d for d in dets if d["value"] == "usuario@example.test"]
    repetidos[0]["selected"] = True
    out = redact_pdf(pdf_extracto, dets)
    resultado = verify_redaction(pdf_extracto, out, dets)
    assert resultado["checked"][0]["found_in_output"] is False
    assert resultado["passed"] is True
    assert resultado["control"]["unselected_total"] == len(dets) - 1


def test_extracto_seleccion_por_valor_elimina_todas_las_apariciones(pdf_extracto: bytes) -> None:
    dets = detect_pii(pdf_extracto)
    for d in dets:
        d["selected"] = d["value"] == "usuario@example.test"
    out = redact_pdf(pdf_extracto, dets)
    assert "usuario@example.test" not in _texto(out)
    assert verify_redaction(pdf_extracto, out, dets)["passed"] is True


def test_mal_tachado_nombre_del_plan_equivale_al_existente(pdf_mal_tachado: bytes) -> None:
    assert {"EMAIL", "PHONE_CO", "ID_CO"} <= {d["type"] for d in detect_pii(pdf_mal_tachado)}


def test_los_cuatro_pdfs_sin_metadatos_personales(
    pdf_arriendo: bytes, pdf_extracto: bytes, pdf_sin_datos: bytes, pdf_mal_tachado: bytes
) -> None:
    for pdf in (pdf_arriendo, pdf_extracto, pdf_sin_datos, pdf_mal_tachado):
        doc = pymupdf.open("pdf", pdf)
        meta = doc.metadata
        doc.close()
        for campo in ("title", "author", "subject", "keywords"):
            assert not meta.get(campo)