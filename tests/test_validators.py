"""Pruebas de src/validators.py. Solo datos sintéticos o públicos de prueba."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.validators import luhn_ok, nit_dv_ok, normalize  # noqa: E402


@pytest.mark.parametrize(
    "value",
    ["4111111111111111", "378282246310005", "5555555555554444", "4111 1111 1111 1111", "4111-1111-1111-1111"],
)
def test_luhn_validos(value: str) -> None:
    assert luhn_ok(value) is True


@pytest.mark.parametrize(
    "value",
    ["4111111111111112", "", "   ", "4111a111111111111", "4111.1111.1111.1111", "abcd", "٤١١١"],
)
def test_luhn_invalidos(value: str) -> None:
    assert luhn_ok(value) is False


def test_luhn_devuelve_bool() -> None:
    assert isinstance(luhn_ok("4111111111111111"), bool)
    assert isinstance(luhn_ok(""), bool)


def test_nit_correcto() -> None:
    assert nit_dv_ok("800197268", "4") is True


def test_nit_con_separadores() -> None:
    assert nit_dv_ok("800.197.268", "4") is True


@pytest.mark.parametrize("dv", ["0", "1", "5", "9"])
def test_nit_dv_incorrecto(dv: str) -> None:
    assert nit_dv_ok("800197268", dv) is False


@pytest.mark.parametrize(
    "nit,dv",
    [("", "4"), ("800197268", ""), ("80019726x", "4"), ("800197268", "a"), ("800197268", "44"), ("1" * 16, "0")],
)
def test_nit_entradas_invalidas(nit: str, dv: str) -> None:
    assert nit_dv_ok(nit, dv) is False


def test_normalize_email() -> None:
    assert normalize("  Usuario@Example.TEST ", "EMAIL") == "usuario@example.test"


@pytest.mark.parametrize(
    "value,data_type,expected",
    [
        ("+57 300 000 0001", "PHONE_CO", "573000000001"),
        ("4111 1111-1111 1111", "CARD", "4111111111111111"),
        ("1.000.000.001", "ID_CO", "1000000001"),
        ("800.197.268-4", "NIT", "8001972684"),
    ],
)
def test_normalize_solo_digitos(value: str, data_type: str, expected: str) -> None:
    assert normalize(value, data_type) == expected


@pytest.mark.parametrize("data_type", ["DESCONOCIDO", "", "email"])
def test_normalize_tipo_desconocido(data_type: str) -> None:
    assert normalize("  Valor X ", data_type) == "Valor X"


def test_normalize_vacio() -> None:
    assert normalize("", "EMAIL") == ""
    assert normalize("", "CARD") == ""


def test_luhn_y_nit_validos_e_invalidos() -> None:
    """Vectores del plan: tarjetas de prueba públicas y el NIT público 800197268."""
    for valida in ("4111111111111111", "378282246310005", "5555555555554444"):
        assert luhn_ok(valida) is True
    assert luhn_ok("4111111111111112") is False
    assert nit_dv_ok("800197268", "4") is True
    assert nit_dv_ok("800197268", "5") is False
