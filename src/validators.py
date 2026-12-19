"""Validadores independientes de datos personales (sin I/O, sin registro de valores)."""

from __future__ import annotations

import re

_LUHN_SEPARATORS = " -"
_NIT_WEIGHTS = (3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71)
_NIT_SEPARATORS = " .-"
_DIGITS_ONLY_TYPES = frozenset({"PHONE_CO", "CARD", "ID_CO", "NIT"})


def _clean_digits(value: object, separators: str) -> str | None:
    """Quita separadores permitidos. Devuelve None si queda algo que no sea dígito ASCII o vacío."""
    if not isinstance(value, str):
        return None
    cleaned = "".join(ch for ch in value if ch not in separators)
    if not cleaned or not re.fullmatch(r"[0-9]+", cleaned):
        return None
    return cleaned


def luhn_ok(value: str) -> bool:
    """Indica si el número cumple el algoritmo de Luhn.

    Solo comprueba la estructura numérica; no implica que la tarjeta exista o esté activa.
    """
    digits = _clean_digits(value, _LUHN_SEPARATORS)
    if digits is None:
        return False
    total = 0
    for index, ch in enumerate(reversed(digits)):
        n = int(ch)
        if index % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def nit_dv_ok(nit: str, dv: str) -> bool:
    """Indica si `dv` es el dígito de verificación correcto para `nit` (sin DV)."""
    digits = _clean_digits(nit, _NIT_SEPARATORS)
    if digits is None or len(digits) > len(_NIT_WEIGHTS):
        return False
    if not isinstance(dv, str) or not re.fullmatch(r"[0-9]", dv.strip()):
        return False
    total = sum(int(ch) * w for ch, w in zip(reversed(digits), _NIT_WEIGHTS))
    remainder = total % 11
    expected = remainder if remainder in (0, 1) else 11 - remainder
    return expected == int(dv.strip())


def normalize(value: str, data_type: str) -> str:
    """Normaliza un valor según su tipo.

    EMAIL: sin espacios exteriores y en minúsculas.
    PHONE_CO, CARD, ID_CO, NIT: solo dígitos.
    Tipo desconocido: se devuelve el valor sin espacios exteriores.
    """
    if not isinstance(value, str):
        return ""
    if data_type == "EMAIL":
        return value.strip().lower()
    if data_type in _DIGITS_ONLY_TYPES:
        return "".join(ch for ch in value if ch in "0123456789")
    return value.strip()
