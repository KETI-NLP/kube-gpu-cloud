"""Verify native bootstrap code against the launcher's installation pins."""

import hashlib
import json
import math
import sys

MAX_PACKET_BYTES = 2 * 1024**2
ATTACHED_MODULES = ("first_driver", "driver_probe", "observer_reader")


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
    require(set(installed) == {"frame", "bootstrap_journal", *ATTACHED_MODULES})
    loader_raw = read_line(stream, MAX_PACKET_BYTES)
    inputs_raw = read_line(stream, MAX_PACKET_BYTES - len(loader_raw))
    options = dict(
        object_pairs_hook=unique_fields, parse_constant=finite_number, parse_float=finite_number
    )
    loader = json.loads(loader_raw.decode("utf-8"), **options)
    value = json.loads(inputs_raw.decode("utf-8"), **options)
    require(type(loader) is dict and set(loader) == {"code"} and type(value) is dict)
    require(code_digest(loader["code"]) == installed["frame"])
    require("bootstrap_journal_code" not in value)
    require(value.get("bootstrap_journal_sha256") == installed["bootstrap_journal"])
    for module in ATTACHED_MODULES:
        require(code_digest(value.get(module + "_code")) == installed[module])
        require(value.get(module + "_sha256") == installed[module])
    return loader["code"], value


def run_pinned_packet(installed, *, host_binding=None, installed_journal=None):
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
    if installed_journal is None:
        import inspect

        from gpu_platform_agent import runtime_first_bootstrap_journal

        require(
            code_digest(inspect.getsource(runtime_first_bootstrap_journal))
            == installed["bootstrap_journal"]
        )
        journal_type = runtime_first_bootstrap_journal.FirstBootstrapJournal
    else:
        # Only the generated host launcher supplies this installation artifact.
        # The packet reader rejects journal sources supplied on the socket.
        require(code_digest(installed_journal) == installed["bootstrap_journal"])
        journal_module = {"__name__": "installed_first_bootstrap_journal"}
        exec(
            compile(installed_journal, "<installed-first-bootstrap-journal>", "exec"),
            journal_module,
        )
        journal_type = journal_module["FirstBootstrapJournal"]
    namespace = {"__name__": "official_original_native_frame"}
    exec(compile(code, "<official-original-native-frame>", "exec"), namespace)
    with namespace["credential_stage"](value["stage"]) as (fd, expected):
        namespace["_main"](value, fd, expected, journal_type=journal_type)
