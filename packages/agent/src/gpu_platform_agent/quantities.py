"""Exact comparison of Kubernetes resource quantities at the resource envelope boundary."""

import re
from fractions import Fraction

PATTERN = re.compile(
    r"([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))([eE][+-]?[0-9]+|[numkKMGTPE]|[KMGTPE]i)?"
)
DECIMAL = {
    "n": -9,
    "u": -6,
    "m": -3,
    "": 0,
    "k": 3,
    "K": 3,
    "M": 6,
    "G": 9,
    "T": 12,
    "P": 15,
    "E": 18,
}
BINARY = {unit + "i": 2 ** (10 * index) for index, unit in enumerate("KMGTPE", 1)}


def quantity(value):
    if not isinstance(value, str) or len(value) > 80:
        raise ValueError("bounded quantity string required")
    match = PATTERN.fullmatch(value)
    if not match:
        raise ValueError("invalid resource quantity")
    number, suffix = match.groups()
    suffix = suffix or ""
    base = Fraction(number)
    if base < 0:
        raise ValueError("negative resource quantity")
    if suffix in BINARY:
        return base * BINARY[suffix]
    exponent = DECIMAL[suffix] if suffix in DECIMAL else int(suffix[1:])
    if abs(exponent) > 24:
        raise ValueError("resource exponent exceeds supported envelope")
    return base * (Fraction(10**exponent) if exponent >= 0 else Fraction(1, 10**-exponent))


def same_resources(expected, actual):
    if not isinstance(actual, dict) or set(actual) != set(expected):
        return False
    try:
        return all(quantity(value) == quantity(actual[key]) for key, value in expected.items())
    except (ValueError, TypeError, ZeroDivisionError):
        return False
