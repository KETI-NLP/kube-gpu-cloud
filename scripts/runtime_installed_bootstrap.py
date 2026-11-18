"""Verify native bootstrap code against the launcher's installation pins."""

import hashlib
import json
import math
import sys

MAX_PACKET_BYTES = 2 * 1024**2
ATTACHED_MODULES = ("first_driver", "bootstrap_journal", "driver_probe")


def require(condition):
    if not condition:
        raise ValueError("InstalledNativeBootstrapRejected")


def unique_fields(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value)
        value[key] = item
    return value


def read_line(stream, limit):
    raw = stream.readline(limit + 1)
    require(len(raw) <= limit and raw.endswith(b"\n"))
    return raw


def code_digest(code):
    require(type(code) is str)
    return hashlib.sha256(code.encode()).hexdigest()


def finite_number(number):
    value = float(number)
    require(math.isfinite(value))
    return value


def read_pinned_packet(stream, installed):
    """Read the two bootstrap lines without consuming the subsequent command."""
    require(set(installed) == {"frame", *ATTACHED_MODULES})
    loader_raw = read_line(stream, MAX_PACKET_BYTES)
    inputs_raw = read_line(stream, MAX_PACKET_BYTES - len(loader_raw))
    options = dict(
        object_pairs_hook=unique_fields, parse_constant=finite_number, parse_float=finite_number
    )
    loader = json.loads(loader_raw.decode("utf-8"), **options)
    value = json.loads(inputs_raw.decode("utf-8"), **options)
    require(type(loader) is dict and set(loader) == {"code"} and type(value) is dict)
    require(code_digest(loader["code"]) == installed["frame"])
    for module in ATTACHED_MODULES:
        require(code_digest(value.get(module + "_code")) == installed[module])
        require(value.get(module + "_sha256") == installed[module])
    return loader["code"], value


def run_pinned_packet(installed, *, host_binding=None):
    require(not sys.flags.optimize)
    try:
        code, value = read_pinned_packet(sys.stdin.buffer, installed)
        if host_binding is not None:
            target = value.get("target")
            require(type(target) is dict)
            for field in ("cluster_uid", "node_uid", "boot_id"):
                require(target.get(field) == host_binding[field])
            for field in ("attempt_id", "prefix", "manifest_sha256", "stage"):
                require(value.get(field) == host_binding[field])
    except (ValueError, RecursionError):
        # Parsing errors can contain private bootstrap bytes.
        raise ValueError("InstalledNativeBootstrapRejected") from None
    namespace = {"__name__": "official_original_native_frame"}
    exec(compile(code, "<official-original-native-frame>", "exec"), namespace)
    with namespace["credential_stage"](value["stage"]) as (fd, expected):
        namespace["_main"](value, fd, expected)
