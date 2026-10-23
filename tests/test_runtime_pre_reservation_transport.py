"""Real local stdin/exec carrier with TEST source, never host/source authority."""

import hashlib
import json
import subprocess
import sys

import pytest
from gpu_platform_evidence import canonical

from scripts import probe_runtime_pre_reservation_inputs as m


def declaration():
    return dict(
        prefix="/var/lib/gpu-platform/runtime-pilot-TEST",
        manifest_sha256="1" * 64,
        boot_id="11111111-1111-4111-8111-111111111111",
    )


@pytest.fixture
def source(monkeypatch):
    code = (
        """import json,sys
# TEST-only source, not a collector/host identity or execution grant.
def main():
 value=json.load(sys.stdin)
 print(json.dumps(dict(TEST=value,authority=False)),flush=True)
 return 0
"""
        + "# harmless public source padding\n" * 1024
    )
    monkeypatch.setattr(m, "_source", lambda: code)
    return code


def run(launcher, wire):
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", launcher],
        input=wire,
        capture_output=True,
        check=False,
        timeout=10,
    )


def test_long_source_is_only_stdin_and_short_SHA_pinned_argv_forwards_original_result(source):
    value = declaration()
    launcher, wire = m.launcher(), m.packet(value)
    assert len(launcher.encode()) < 1536 and len(source.encode()) > 16384
    assert source not in launcher and hashlib.sha256(source.encode()).hexdigest() in launcher
    value["prefix"] = "TEST caller mutation after detached packet"
    result = run(launcher, wire)
    assert result.returncode == 0 and not result.stderr
    assert json.loads(result.stdout) == dict(TEST=declaration(), authority=False)


@pytest.mark.parametrize(
    "mutation",
    [
        "missing-newline",
        "truncated",
        "duplicate",
        "noncanonical",
        "extra",
        "wrong-hash",
        "replace-both",
        "oversized",
    ],
)
def test_bad_or_replaced_header_never_executes_even_with_recomputed_wire_hash(source, mutation):
    launcher, wire = m.launcher(), m.packet(declaration())
    header, body, empty = wire.split(b"\n")
    assert empty == b""
    value = json.loads(header)
    if mutation == "missing-newline":
        altered = header
    elif mutation == "truncated":
        altered = header[:20] + b"\n"
    elif mutation == "duplicate":
        altered = b'{"code":"TEST",' + header[1:] + b"\n"
    elif mutation == "noncanonical":
        altered = json.dumps(value, indent=2).encode() + b"\n"
    elif mutation == "extra":
        altered = canonical(value | dict(extra=True)) + b"\n"
    elif mutation == "wrong-hash":
        altered = canonical(value | dict(sha256="0" * 64)) + b"\n"
    elif mutation == "replace-both":
        other = "raise RuntimeError('TEST secret must not appear')"
        altered = (
            canonical(dict(code=other, sha256=hashlib.sha256(other.encode()).hexdigest())) + b"\n"
        )
    else:
        altered = b"x" * (m.MAX_PACKET + 1) + b"\n"
    result = run(launcher, altered + body + b"\n")
    assert result.returncode == 1 and not result.stderr
    assert json.loads(result.stdout) == dict(error="PreReservationTransportRejected")
    assert b"TEST secret" not in result.stdout


@pytest.mark.parametrize("status", [0, 1, 2, None, True])
def test_exact_main_status_is_forwarded_not_silently_discarded(monkeypatch, status):
    code = f"def main():\n print('{{\"TEST-main\":true}}',flush=True)\n return {status!r}\n"
    monkeypatch.setattr(m, "_source", lambda: code)
    result = run(m.launcher(), m.packet(declaration()))
    assert result.returncode == (status if type(status) is int and status in (0, 1) else 1)
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    assert rows[0] == {"TEST-main": True} and not result.stderr
    assert (len(rows) == 1) == (type(status) is int and status in (0, 1))


@pytest.mark.parametrize("code", ["def main(:", "def main():\n raise ValueError('TEST secret')\n"])
def test_compile_or_main_exception_is_generic_without_exception_text(monkeypatch, code):
    monkeypatch.setattr(m, "_source", lambda: code)
    result = run(m.launcher(), m.packet(declaration()))
    assert result.returncode == 1 and not result.stderr
    assert result.stdout == b'{"error":"PreReservationTransportRejected"}\n'


@pytest.mark.parametrize(
    "field,value",
    [
        ("prefix", "/tmp/other"),
        ("boot_id", "bad"),
        ("manifest_sha256", "bad"),
        ("extra", "TEST secret"),
    ],
)
def test_invalid_declaration_rejected_before_reading_source_or_any_transport(
    monkeypatch, field, value
):
    monkeypatch.setattr(m, "_source", lambda: pytest.fail("no source read before shape validation"))
    with pytest.raises(ValueError):
        m.packet(declaration() | {field: value})


def test_total_wire_is_bounded_before_external_IO(monkeypatch):
    monkeypatch.setattr(m, "_source", lambda: "#" * m.MAX_PACKET)
    with pytest.raises(ValueError):
        m.packet(declaration())


def test_actual_source_and_packet_SHA_are_bound_without_running_actual_collector():
    header, body, empty = m.packet(declaration()).split(b"\n")
    assert empty == b"" and json.loads(body) == declaration()
    value = json.loads(header)
    assert value["code"] == m._source()
    assert value["sha256"] == hashlib.sha256(m._source().encode()).hexdigest()
    assert value["sha256"] in m.launcher()
    assert len(m.launcher().encode()) < 1536
