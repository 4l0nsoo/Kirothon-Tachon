"""Contrato de `locate_value` (Integrante 2), comprobado desde las pruebas de calidad."""

import pymupdf

from src.text_extractor import locate_value

EMAIL = "usuario@example.test"


def test_locate_value_devuelve_todas_las_apariciones(pdf_extracto: bytes) -> None:
    # El extracto sintético tiene el correo una vez en la página 0 y dos en la 1.
    assert len(locate_value(pdf_extracto, 0, EMAIL)) == 1
    en_pagina_1 = locate_value(pdf_extracto, 1, EMAIL)
    assert len(en_pagina_1) == 2
    assert en_pagina_1[0] != en_pagina_1[1]
    doc = pymupdf.open("pdf", pdf_extracto)
    area = doc[1].rect
    doc.close()
    for x0, y0, x1, y1 in en_pagina_1:  # formato [x0, y0, x1, y1] de PyMuPDF
        assert area.x0 <= x0 < x1 <= area.x1
        assert area.y0 <= y0 < y1 <= area.y1


def test_locate_value_sin_coincidencias_devuelve_lista_vacia(pdf_extracto: bytes) -> None:
    assert locate_value(pdf_extracto, 0, "otro@example.test") == []
