"""Pruebas de src/pii_detector.py. Solo datos sintéticos."""

import logging
import sys
from pathlib import Path

import pymupdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pii_detector import detect_pii, find_candidates  # noqa: E402
from src.validators import luhn_ok  # noqa: E402

EMAIL = "usuario@example.test"
PHONE = "300 000 0001"
NIT_OK = "800.197.268-4"
NIT_BAD_DV = "800.197.268-5"
CARD = "4111 1111 1111 1111"
CEDULA = "1.000.000.001"


def _luhn_number(body: str) -> str:
    """Completa `body` con el dígito de control de Luhn (solo para pruebas)."""
    for check in "0123456789":
        if luhn_ok(body + check):
            return body + check
    raise AssertionError("sin dígito de control")


def make_pdf(pages: list[list[str]]) -> bytes:
    """Crea un PDF sintético en memoria; cada página es una lista de líneas."""
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        y = 72.0
        for line in lines:
            page.insert_text((72, y), line, fontsize=11)
            y += 24
    data = doc.tobytes()
    doc.close()
    return data


def by_type(cands: list, data_type: str) -> list:
    return [c for c in cands if c.type == data_type]


# ---------------------------------------------------------------- texto plano


def test_email_alta() -> None:
    cands = find_candidates(f"Correo: {EMAIL}.")
    assert [(c.type, c.value, c.confidence, c.rule) for c in cands] == [
        ("EMAIL", EMAIL, "alta", "regex_email")
    ]


@pytest.mark.parametrize("value", ["+57 300 000 0001", "573000000001", "300-000-0001", "300.000.0001", "3000000001"])
def test_phone_variantes(value: str) -> None:
    cands = find_candidates(f"Móvil {value} fin")
    phones = by_type(cands, "PHONE_CO")
    assert len(phones) == 1
    assert phones[0].value == value
    assert phones[0].confidence == "alta"
    assert phones[0].rule == "regex_phone_co"


def test_phone_no_detecta_mas_digitos() -> None:
    assert by_type(find_candidates("30000000012"), "PHONE_CO") == []
    assert by_type(find_candidates("1300 000 0001"), "PHONE_CO") == []


def test_nit_dv_valido_alta() -> None:
    cands = find_candidates(f"Proveedor {NIT_OK}")
    assert [(c.type, c.value, c.confidence, c.rule) for c in cands] == [
        ("NIT", NIT_OK, "alta", "nit_dv_ok")
    ]


def test_nit_sin_puntos() -> None:
    cands = find_candidates("800197268-4")
    assert [(c.type, c.confidence) for c in cands] == [("NIT", "alta")]


def test_nit_dv_invalido_con_etiqueta_media() -> None:
    cands = find_candidates(f"NIT: {NIT_BAD_DV}")
    assert [(c.type, c.value, c.confidence, c.rule) for c in cands] == [
        ("NIT", NIT_BAD_DV, "media", "ctx:nit")
    ]


def test_nit_dv_invalido_sin_etiqueta_no_se_detecta() -> None:
    assert find_candidates(f"Ref {NIT_BAD_DV}") == []


@pytest.mark.parametrize("value", ["4111 1111 1111 1111", "5555-5555-5555-4444", "5555555555554444"])
def test_card_16_alta(value: str) -> None:
    cands = find_candidates(f"Tarjeta {value}")
    assert [(c.type, c.value, c.confidence, c.rule) for c in cands] == [("CARD", value, "alta", "luhn_ok")]


def test_card_15_alta() -> None:
    cands = find_candidates("3782 822463 10005")
    assert [(c.type, c.confidence) for c in cands] == [("CARD", "alta")]


def test_card_13_y_19_media() -> None:
    card13 = "4222222222222"
    card19 = _luhn_number("411111111111111111")
    assert len(card19) == 19
    assert luhn_ok(card13)
    for value in (card13, card19):
        cands = find_candidates(f"N {value} fin")
        assert [(c.type, c.confidence) for c in cands] == [("CARD", "media")]


def test_card_luhn_invalido_no_se_detecta() -> None:
    assert find_candidates("Tarjeta 4111 1111 1111 1112") == []


@pytest.mark.parametrize(
    "text,value",
    [
        ("CC 1.000.000.001", CEDULA),
        ("C.C. 1000000001", "1000000001"),
        ("Cédula: 123456", "123456"),
        ("cédula No. 12.345.678", "12.345.678"),
        ("Documento 87654321", "87654321"),
        ("Identificación: 1.000.000.001", CEDULA),
    ],
)
def test_id_co_con_contexto(text: str, value: str) -> None:
    cands = find_candidates(text)
    assert [(c.type, c.value, c.confidence, c.rule) for c in cands] == [("ID_CO", value, "media", "ctx:cedula")]


def test_id_sin_contexto_no_se_detecta() -> None:
    assert find_candidates("Total 1.000.000.001 pesos") == []
    assert find_candidates("Referencia 87654321") == []


def test_id_co_digitos_fuera_de_rango() -> None:
    assert find_candidates("CC 12345") == []
    assert find_candidates("CC 12345678901") == []


def test_cedula_que_empieza_por_3_no_es_telefono() -> None:
    cands = find_candidates("CC 3001234567")
    assert [(c.type, c.value) for c in cands] == [("ID_CO", "3001234567")]


def test_telefono_sin_contexto_sigue_siendo_telefono() -> None:
    cands = find_candidates("Tel 3001234567")
    assert [(c.type, c.value) for c in cands] == [("PHONE_CO", "3001234567")]


def test_solape_telefono_dentro_de_tarjeta() -> None:
    value = "3782 822463 10005"  # contiene 3782822463 pero es tarjeta
    assert [c.type for c in find_candidates(value)] == ["CARD"]
    value = "3000000001234"  # 13 dígitos; el prefijo parece teléfono
    cands = find_candidates(value)
    assert by_type(cands, "PHONE_CO") == []


def test_solape_telefono_dentro_de_email() -> None:
    cands = find_candidates("3000000001@example.test")
    assert [c.type for c in cands] == ["EMAIL"]


def test_solape_nit_prevalece_sobre_id() -> None:
    cands = find_candidates(f"CC {NIT_OK}")
    assert [c.type for c in cands] == ["NIT"]


def test_varios_tipos_ordenados_por_posicion() -> None:
    text = f"{EMAIL} {PHONE} {NIT_OK} {CARD} CC {CEDULA}"
    cands = find_candidates(text)
    assert [c.type for c in cands] == ["EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"]
    assert [c.start for c in cands] == sorted(c.start for c in cands)


def test_texto_vacio() -> None:
    assert find_candidates("") == []


# ------------------------------------------------------------------ con PDF


def test_detect_pii_contrato() -> None:
    pdf = make_pdf([[f"Correo: {EMAIL}"]])
    dets = detect_pii(pdf)
    assert len(dets) == 1
    d = dets[0]
    assert d["id"] == "p0-EMAIL-0"
    assert d["type"] == "EMAIL"
    assert d["value"] == EMAIL
    assert d["page"] == 0
    assert d["confidence"] == "alta"
    assert d["rule"] == "regex_email"
    assert d["selected"] is False
    x0, y0, x1, y1 = d["bbox"]
    assert x1 > x0 and y1 > y0


def test_detecta_email_movil_nit_tarjeta_id() -> None:
    pdf = make_pdf([[f"Correo {EMAIL}", f"Movil {PHONE}", f"NIT {NIT_OK}", f"Tarjeta {CARD}", f"CC {CEDULA}"]])
    dets = detect_pii(pdf)
    assert [d["type"] for d in dets] == ["EMAIL", "PHONE_CO", "NIT", "CARD", "ID_CO"]
    assert all(d["selected"] is False for d in dets)
    assert [d["id"] for d in dets] == [
        "p0-EMAIL-0", "p0-PHONE_CO-0", "p0-NIT-0", "p0-CARD-0", "p0-ID_CO-0",
    ]


def test_detect_pii_un_detection_por_bbox() -> None:
    pdf = make_pdf([[f"A {EMAIL}", "texto", f"B {EMAIL}"]])
    dets = detect_pii(pdf)
    assert [d["id"] for d in dets] == ["p0-EMAIL-0", "p0-EMAIL-1"]
    assert dets[0]["bbox"][1] < dets[1]["bbox"][1]


def test_detect_pii_orden_y_ids_por_pagina() -> None:
    pdf = make_pdf([["otro texto", f"Correo {EMAIL}"], [f"Correo b@example.test", f"Movil {PHONE}"]])
    dets = detect_pii(pdf)
    assert [(d["page"], d["id"]) for d in dets] == [
        (0, "p0-EMAIL-0"),
        (1, "p1-EMAIL-0"),
        (1, "p1-PHONE_CO-0"),
    ]


def test_detect_pii_ordena_por_posicion_no_por_tipo() -> None:
    pdf = make_pdf([[f"Movil {PHONE}", f"Correo {EMAIL}"]])
    dets = detect_pii(pdf)
    assert [d["type"] for d in dets] == ["PHONE_CO", "EMAIL"]


def test_detect_pii_cedula_con_3_no_es_telefono() -> None:
    pdf = make_pdf([["CC 3001234567"]])
    assert [d["type"] for d in detect_pii(pdf)] == ["ID_CO"]


def test_detect_pii_telefono_dentro_de_tarjeta_no_se_duplica() -> None:
    pdf = make_pdf([["Tarjeta 3782 822463 10005"]])
    assert [d["type"] for d in detect_pii(pdf)] == ["CARD"]


def test_documento_sin_datos_devuelve_vacio(pdf_sin_datos: bytes) -> None:
    doc = pymupdf.open("pdf", pdf_sin_datos)
    assert doc[0].get_text().strip() != ""  # el PDF tiene texto extraíble
    doc.close()
    assert detect_pii(pdf_sin_datos) == []


def _pdf_cifrado() -> bytes:
    doc = pymupdf.open("pdf", make_pdf([[f"Correo {EMAIL}"]]))
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y")
    doc.close()
    return data


def _pdf_sin_texto() -> bytes:
    doc = pymupdf.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    return data


@pytest.mark.parametrize(
    "caso,esperado",
    [("no_pdf", "pdf válido"), ("vacio", "pdf válido"), ("cifrado", "cifrado"), ("sin_texto", "texto")],
)
def test_errores_controlados(caso: str, esperado: str) -> None:
    entradas = {
        "no_pdf": b"no es un pdf",
        "vacio": b"",
        "cifrado": _pdf_cifrado(),
        "sin_texto": _pdf_sin_texto(),
    }
    with pytest.raises(ValueError) as exc:
        detect_pii(entradas[caso])
    mensaje = str(exc.value)
    assert esperado in mensaje.lower()
    assert EMAIL not in mensaje  # sin contenido del documento


def test_detect_pii_no_modifica_entrada() -> None:
    pdf = make_pdf([[f"Correo {EMAIL}"]])
    copia = bytes(pdf)
    detect_pii(pdf)
    assert pdf == copia


def _contenido(a: list[float], b: list[float], tol: float = 0.5) -> bool:
    return a[0] - tol <= b[0] and a[1] - tol <= b[1] and a[2] + tol >= b[2] and a[3] + tol >= b[3]


# Defecto 1 (revisión T4): detecciones anidadas del mismo tipo.
def test_telefono_con_prefijo_no_genera_detection_anidada() -> None:
    pdf = make_pdf([["Movil +57 300 000 0001", "tel 300 000 0001"]])
    dets = detect_pii(pdf)
    assert [d["type"] for d in dets] == ["PHONE_CO", "PHONE_CO"]
    assert [d["id"] for d in dets] == ["p0-PHONE_CO-0", "p0-PHONE_CO-1"]
    assert dets[0]["value"] == "+57 300 000 0001"
    assert dets[1]["value"] == PHONE
    for a in dets:
        for b in dets:
            if a is not b:
                assert not _contenido(a["bbox"], b["bbox"])


# Defecto 2 (revisión T4): el mismo número en dos contextos conserva el tipo de cada aparición.
@pytest.mark.parametrize(
    "lineas,esperado",
    [
        (["CC 3000000001", "Movil 3000000001"], [("ID_CO", "ctx:cedula"), ("PHONE_CO", "regex_phone_co")]),
        (["Movil 3000000001", "CC 3000000001"], [("PHONE_CO", "regex_phone_co"), ("ID_CO", "ctx:cedula")]),
    ],
)
def test_mismo_numero_en_dos_contextos_conserva_tipo_por_aparicion(
    lineas: list[str], esperado: list[tuple[str, str]]
) -> None:
    dets = detect_pii(make_pdf([lineas]))
    assert [(d["type"], d["rule"]) for d in dets] == esperado


def test_misma_cedula_sin_contexto_en_otra_linea_tambien_se_reporta() -> None:
    # Decisión: el mismo valor personal se localiza en todas sus apariciones de la página.
    dets = detect_pii(make_pdf([[f"CC {CEDULA}", f"Ref {CEDULA}"]]))
    assert [d["type"] for d in dets] == ["ID_CO", "ID_CO"]


def test_telefono_dentro_de_correo_y_suelto_en_otra_linea() -> None:
    dets = detect_pii(make_pdf([["3000000001@example.test", "Movil 3000000001"]]))
    assert [d["type"] for d in dets] == ["EMAIL", "PHONE_CO"]


# Limitación conocida (documentada en design.md y en pii_detector.py): `locate_value`
# busca texto exacto, así que un valor partido entre líneas no se detecta. Esta prueba
# fija el comportamiento actual para no prometer más de lo que se hace.
def test_limitacion_valores_partidos_entre_lineas_no_se_detectan_todos() -> None:
    correo_partido = make_pdf([["Correo usuario@", "example.test"]])
    assert detect_pii(correo_partido) == []
    tarjeta_partida = make_pdf([["Tarjeta 4111 1111", "1111 1111"]])
    assert detect_pii(tarjeta_partida) == []


def test_detect_pii_no_registra_valores(caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = make_pdf([[f"Correo {EMAIL}", f"Movil {PHONE}", f"NIT {NIT_OK}", f"Tarjeta {CARD}", f"CC {CEDULA}"]])
    with caplog.at_level(logging.DEBUG):
        detect_pii(pdf)
    out = capsys.readouterr()
    todo = caplog.text + out.out + out.err
    for value in (EMAIL, PHONE, NIT_OK, CARD, CEDULA, "4111", "800.197"):
        assert value not in todo
