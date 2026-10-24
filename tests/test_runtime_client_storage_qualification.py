"""Fixed production qualification over TEST capture/FD ports, never actual BPF."""

import json
import os
import struct
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform_agent.rm_dispatch_completion import _stamp
from gpu_platform_agent.rm_dispatch_windows import STATE_BYTES
from test_joint_history_transport import coverage
from test_rm_task_page_origins import tracescope

from scripts import runtime_client_storage_qualification as m


def rows():
    original = coverage(m.wire.VMA_CONTEXT_MODE)
    extra = [
        dict(
            kind=k,
            link_id=10001 + i,
            program_id=11001 + i,
            program_tag="0" * 16,
            kernel_probe_missed=0,
            BPF_recursion_missed=0,
        )
        for i, k in enumerate(m.EXTRA_KINDS)
    ]
    # Original production position is immediately after its one getter4, not the tail.
    return original[:44] + extra + original[44:]


def backend(monkeypatch, fault=None):
    scope, events, values = tracescope(), [], rows()
    raw = bytearray(STATE_BYTES)
    struct.pack_into("<Q", raw, 0, scope.epoch)
    stamp = _stamp(scope)
    raw[64 : 64 + len(stamp)] = stamp
    control = dict(active=False, reads=0, current=0)

    class Capture:
        def __init__(self, current, selected):
            assert selected is scope
            events.append("constructor")
            self.current = current
            self.closed, self.close_result = False, None
            self.native = SimpleNamespace(
                arm_attempted=False, seal_attempted=False, _map=lambda: bytes(raw)
            )
            if fault == "constructor":
                raise ValueError("TEST private message must not be exported")

        def __enter__(self):
            events.append("enter")
            control["active"] = True
            if fault == "entry":
                raise OSError("TEST partial entry")
            if fault in {"armed", "admission", "error", "epoch", "scope"}:
                raw[{"armed": 8, "admission": 32, "error": 48, "epoch": 0, "scope": 64}[fault]] ^= 1
            if fault == "arm-invoked":
                self.native.arm_attempted = True
            if fault == "seal-invoked":
                self.native.seal_attempted = True

        def final_links(self):
            events.append("coverage")
            control["reads"] += 1
            if fault == "coverage-error":
                raise OSError("TEST unknown")
            result = deepcopy(values)
            if fault == "drift" and control["reads"] == 2:
                result[-1]["program_tag"] = "1" * 16
            if fault in {"miss", "recursion"}:
                result[44]["kernel_probe_missed" if fault == "miss" else "BPF_recursion_missed"] = 1
            return result

        def close(self):
            events.append("close")
            control["active"] = False
            self.closed = True
            self.close_result = fault != "close"
            if fault == "close":
                raise OSError("TEST close failed")

        def arm(self):
            pytest.fail("qualification must NEVER arm")

        seal = sample = boundary = arm

    def descriptors():
        value = {0: (1, 2, 3)}
        if control["active"] or fault == "FD-leak" and "close" in events:
            value[10] = (7, 8, 9)
        if fault == "FD-reuse" and "close" in events:
            value[0] = (1, 4, 3)
        return value

    def current():
        control["current"] += 1
        if (
            fault == "current"
            and control["active"]
            or fault == "post-current"
            and "close" in events
        ):
            raise ValueError("TEST original authority lost")

    monkeypatch.setattr(m, "_ClientStorageCapture", Capture)
    monkeypatch.setattr(m, "_descriptors", descriptors)
    return scope, current, events, control


def test_one_real_constructor_port_64_same_getter_unarmed_two_coverage_and_cleanup(monkeypatch):
    scope, current, events, _ = backend(monkeypatch)
    result = m.qualify(scope, current=current)
    assert result["qualified"] and result["synthetic_unqualified_scope"]
    assert events == ["constructor", "enter", "coverage", "coverage", "close"]
    assert len(result["links_verified"]) == 64 and result["retained_extra_FDs_when_ready"] == 1
    assert result["original_descriptor_set_restored"] and result["capture_close_success"]
    assert not result["armed"] and result["samples"] == result["GPU_calls"] == 0
    assert result["source_S1_or_accounting_authority"] is False


@pytest.mark.parametrize(
    "fault",
    [
        "constructor",
        "entry",
        "coverage-error",
        "miss",
        "recursion",
        "drift",
        "armed",
        "admission",
        "error",
        "epoch",
        "scope",
        "arm-invoked",
        "seal-invoked",
        "current",
        "post-current",
        "close",
        "FD-leak",
        "FD-reuse",
    ],
)
def test_failures_do_not_retry_arm_or_turn_missing_cleanup_into_success(monkeypatch, fault):
    scope, current, events, _ = backend(monkeypatch, fault)
    value = m.qualify(scope, current=current)
    assert not value["qualified"]
    assert events.count("enter") == int(fault != "constructor")
    assert events.count("close") == int(fault != "constructor")
    assert "private message" not in str(value)
    if fault not in {"FD-leak", "FD-reuse"}:
        assert value["failures"]
        assert all(set(row) == {"stage", "type"} for row in value["failures"])
    else:
        assert not value["original_descriptor_set_restored"]


@pytest.mark.parametrize(
    "fault",
    [
        "count",
        "kind",
        "order",
        "duplicate-link",
        "duplicate-program",
        "bool-ID",
        "zero-ID",
        "bad-tag",
        "extra-field",
        "miss-negative",
        "miss-bool",
        "old-kind",
    ],
)
def test_exact_64_metadata_closed_while_accepted_39_wire_remains_62(fault):
    values = rows()
    if fault == "count":
        values.pop()
    elif fault == "kind":
        values[44]["kind"] = "caller-hook"
    elif fault == "order":
        values[44:46] = reversed(values[44:46])
    elif fault == "old-kind":
        values[0]["kind"] = "caller-hook"
    elif fault in {"duplicate-link", "duplicate-program"}:
        key = "link_id" if fault == "duplicate-link" else "program_id"
        values[44][key] = values[0][key]
    else:
        key, value = {
            "bool-ID": ("link_id", True),
            "zero-ID": ("program_id", 0),
            "bad-tag": ("program_tag", "f" * 17),
            "extra-field": ("extra", 1),
            "miss-negative": ("kernel_probe_missed", -1),
            "miss-bool": ("BPF_recursion_missed", False),
        }[fault]
        values[44][key] = value
    with pytest.raises(ValueError):
        m._coverage(values)


def test_deadline_loss_closes_original_owner_without_requiring_current(monkeypatch):
    scope, current, events, control = backend(monkeypatch)
    monkeypatch.setattr(m.time, "monotonic", lambda: 100 if control["active"] else 0)
    result = m.qualify(scope, current=current)
    assert not result["qualified"] and result["original_descriptor_set_restored"]
    assert events == ["constructor", "enter", "close"]


def test_bad_scope_or_missing_current_has_no_constructor_or_FD_effect(monkeypatch):
    _, current, events, _ = backend(monkeypatch)
    with pytest.raises(ValueError):
        m.qualify(object(), current=current)
    with pytest.raises(ValueError):
        m.qualify(tracescope(), current=None)
    assert not events


def test_real_cold_process_cannot_adopt_prior_qualification_as_Scope_or_permission(monkeypatch):
    scope, current, _, _ = backend(monkeypatch)
    prior = m.qualify(scope, current=current)
    assert prior["qualified"]
    root = Path(__file__).resolve().parents[1]
    code = """
import json,sys
sys.path[:0] = json.loads(sys.argv[1])
from scripts import runtime_client_storage_qualification as m
calls=[]
def forbidden(*args,**kw):
    calls.append(1)
    raise RuntimeError("TEST must not construct")
m._ClientStorageCapture=forbidden
value=json.loads(sys.stdin.buffer.read())
try:
    m.qualify(value,current=lambda:None)
except ValueError:
    assert not calls
    print(json.dumps(dict(prior_metadata_rejected_before_effects=True,constructor_calls=0)))
else:
    raise AssertionError("prior result adopted")
"""
    paths = [str(root), *map(str, sorted((root / "packages").glob("*/src")))]
    env = {k: v for k, v in os.environ.items() if k in {"PATH", "HOME", "USER", "LANG", "TZ"}}
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, json.dumps(paths)],
        input=json.dumps(prior),
        text=True,
        capture_output=True,
        timeout=20,
        env=env,
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) == dict(
        prior_metadata_rejected_before_effects=True, constructor_calls=0
    )
