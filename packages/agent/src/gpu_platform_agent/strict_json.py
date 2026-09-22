"""Reject ambiguous bounded JSON before an observation is interpreted or signed."""

import json
import math

from gpu_platform_agent.journal import ProtocolError


def decode_json(data: bytes, label: str):
    """Decode bytes with unique keys and finite numbers; callers bound input size."""

    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ProtocolError(f"{label} has duplicate field")
            result[key] = value
        return result

    def nonfinite(_value):
        raise ProtocolError(f"{label} has non-finite number")

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ProtocolError(f"{label} has non-finite number")
        return number

    if type(data) is not bytes:
        raise ProtocolError(f"{label} bytes required")
    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_pairs,
            parse_constant=nonfinite,
            parse_float=finite_float,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProtocolError(f"{label} invalid") from error


def decode_retained_json(raw, *, limit=131072):
    """Bound and strictly decode a stored SQLite text row before replay."""
    if type(raw) is not str or len(raw) > limit:
        raise ProtocolError("retained observation invalid")
    try:
        data = raw.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ProtocolError("retained observation invalid") from error
    if len(data) > limit:
        raise ProtocolError("retained observation invalid")
    return decode_json(data, "retained observation")
