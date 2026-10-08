"""Exact bounded Kubernetes quantity value, not resource/admission authority."""

import re
from fractions import Fraction


def quantity(raw):
    if type(raw) is not str or not 0 < len(raw) <= 64:
        raise ValueError("RuntimePodQuantityRejected")
    match = re.fullmatch(
        r"([+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))([eE][+-]?[0-9]+|[numkMGTPE]|[KMGTPE]i)?",
        raw,
    )
    if match is None:
        raise ValueError("RuntimePodQuantityRejected")
    number, suffix = match.groups()
    value = Fraction(number)
    suffix = suffix or ""
    if suffix.endswith("i"):
        multiplier = Fraction(1024) ** ("KMGTPE".index(suffix[0]) + 1)
    elif suffix.startswith(("e", "E")) and len(suffix) > 1:
        power = int(suffix[1:])
        if not -30 <= power <= 30:
            raise ValueError("RuntimePodQuantityRejected")
        multiplier = Fraction(10) ** power
    else:
        powers = {"": 0, "n": -9, "u": -6, "m": -3, "k": 3}
        powers.update({unit: 3 * (i + 2) for i, unit in enumerate("MGTPE")})
        multiplier = Fraction(10) ** powers[suffix]
    value *= multiplier
    if not 0 <= value <= 2**63 - 1:
        raise ValueError("RuntimePodQuantityRejected")
    return value


def quantity_field(path):
    """Only actual Pod quantity fields, never labels/env/argv/arbitrary strings."""
    resource = (
        len(path) >= 5
        and path[-5] == "containers"
        and type(path[-4]) is int
        and path[-3] == "resources"
        and path[-2] in {"requests", "limits"}
    )
    scratch = (
        len(path) >= 4
        and path[-4] == "volumes"
        and type(path[-3]) is int
        and path[-2:] == ("emptyDir", "sizeLimit")
    )
    return resource or scratch
