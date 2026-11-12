"""CPU/fake syscall boundary; no host sudo, actual root/GPU or allocation."""

import ctypes
import errno
import inspect
import json
import os
import shlex
import subprocess
import sys
from types import SimpleNamespace

import pytest
from gpu_platform_agent.runtime_daemon_process import NATIVE_IMAGES, execution_capabilities
from gpu_platform_agent.runtime_gpu_current import GPU_ADMISSION_CAPS
from test_runtime_ssh_installer_transport import plan as ssh_plan

from scripts import runtime_native_child_envelope as module
from scripts import runtime_ssh_installer_transport as transport
from scripts.runtime_original_installer_startup import LAUNCHER


@pytest.fixture
def model(monkeypatch):
    mask = module.required()
    before = {k: (1 << 41) - 1 for k in (b"CapEff", b"CapPrm", b"CapBnd", b"CapInh", b"CapAmb")}
    before[b"NoNewPrivs"] = 0
    state = SimpleNamespace(value=before, calls=[], fault=None, last=41, uid=(0, 0, 0), tasks=1)

    def prctl(op, a, b, c, d):
        state.calls.append((op, a))
        assert b == c == d == 0
        if op == 23:
            if a == state.last:
                ctypes.set_errno(errno.EINVAL)
                return -1
            if state.fault == "read" and a == 3:
                ctypes.set_errno(errno.EPERM)
                return -1
            return int(bool(state.value[b"CapBnd"] & (1 << a)))
        if state.fault == str(op):
            return -1
        if op == 38:
            assert a == 1
            state.value[b"NoNewPrivs"] = 1
        elif op == 47:
            assert a == 4
            state.value[b"CapAmb"] = 0
        elif op == 24:
            assert state.value[b"CapEff"] & (1 << 8)
            assert not mask & (1 << a)
            state.value[b"CapBnd"] &= ~(1 << a)
        else:
            pytest.fail("unexpected syscall")
        return 0

    def capset(header, data):
        state.calls.append(("capset",))
        assert header._obj.version == 0x20080522 and header._obj.pid == 0
        if state.fault == "capset":
            return -1
        for field, key in (
            ("effective", b"CapEff"),
            ("permitted", b"CapPrm"),
            ("inheritable", b"CapInh"),
        ):
            state.value[key] = sum(getattr(data[i], field) << (32 * i) for i in range(2))
        if state.fault == "postcondition":
            state.value[b"CapInh"] = 1
        return 0

    monkeypatch.setattr(module.os, "getresuid", lambda: state.uid)
    monkeypatch.setattr(module.os, "getresgid", lambda: (0, 0, 0))
    monkeypatch.setattr(module.Path, "iterdir", lambda _: iter(range(state.tasks)))
    monkeypatch.setattr(module, "observed", lambda: state.value.copy())
    monkeypatch.setattr(module, "library", lambda: SimpleNamespace(prctl=prctl, capset=capset))
    return state


def test_policy_reuses_existing_native_envelope_not_incoming_mask():
    assert module.required() == GPU_ADMISSION_CAPS | execution_capabilities(NATIVE_IMAGES)
    assert module.required() == sum(
        1 << b for b in (0, 1, 3, 4, 5, 6, 7, 8, 12, 13, 18, 19, 21, 27)
    )
    assert list(inspect.signature(module.prepare).parameters) == []


def test_drop_only_new_child_envelope_and_verify_exact_postcondition(model):
    module.prepare()
    mask = module.required()
    assert model.value == {
        b"CapEff": mask,
        b"CapPrm": mask,
        b"CapBnd": mask,
        b"CapInh": 0,
        b"CapAmb": 0,
        b"NoNewPrivs": 1,
    }
    assert model.calls[-1] == ("capset",)
    assert [op for op, *args in model.calls if op != 23][:2] == [38, 47]
    assert all(not mask & (1 << a) for op, a in model.calls[:-1] if op == 24)


@pytest.mark.parametrize(
    "fault", ["uid", "tasks", "effective", "permitted", "bounding", "read", "short-kernel"]
)
def test_bad_precondition_no_irreversible_calls(model, fault):
    if fault == "uid":
        model.uid = (1000, 0, 0)
    elif fault == "tasks":
        model.tasks = 2
    elif fault in {"effective", "permitted", "bounding"}:
        model.value[
            {"effective": b"CapEff", "permitted": b"CapPrm", "bounding": b"CapBnd"}[fault]
        ] &= ~(1 << 21)
    elif fault == "short-kernel":
        model.last = 27
    else:
        model.fault = fault
    with pytest.raises(ValueError, match="OriginalNativeChildEnvelopeRejected"):
        module.prepare()
    assert all(op == 23 for op, *args in model.calls)


@pytest.mark.parametrize("fault", ["38", "47", "24", "capset", "postcondition"])
def test_partial_drop_failure_never_claims_ready_or_expands_caps(model, fault):
    model.fault = fault
    with pytest.raises(ValueError):
        module.prepare()
    assert model.value[b"CapEff"] & ~((1 << 41) - 1) == 0
    if fault == "38":
        assert not any(op in (47, 24, "capset") for op, *args in model.calls)
    if fault == "24":
        assert not any(op == "capset" for op, *args in model.calls)


def test_ssh_native_launcher_restricts_before_input_diagnostic_unchanged(tmp_path):
    plan = ssh_plan.__wrapped__(tmp_path)
    argv, _, _ = transport.command(plan)
    launcher = shlex.split(argv[-1])[-1]
    assert launcher == inspect.getsource(module) + "\nprepare()\n" + LAUNCHER
    assert launcher.index("\nprepare()\n") < launcher.index("sys.stdin.buffer.readline")
    diagnostic, _, _ = transport.command(plan, purpose="kubelet-control")
    assert "OriginalNativeChildEnvelopeRejected" not in diagnostic[-1]


def test_actual_nonroot_cpu_rejects_before_any_capability_change():
    if os.getuid() == 0:
        pytest.skip("nonroot CPU check requires nonroot test runner")
    code = (
        inspect.getsource(module)
        + """
import json
def status():
 return {k:v for k,_,v in (line.partition(':') for line in Path('/proc/self/status').read_text().splitlines()) if k.startswith('Cap') or k=='NoNewPrivs'}
before=status()
try: prepare()
except ValueError as error: assert str(error)=='OriginalNativeChildEnvelopeRejected'
else: raise AssertionError('nonroot accepted')
assert status()==before
print(json.dumps({'nonroot_rejected':True,'capabilities_unchanged':True}))
"""
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code], capture_output=True, timeout=5
    )
    assert result.returncode == 0 and not result.stderr
    assert json.loads(result.stdout) == dict(nonroot_rejected=True, capabilities_unchanged=True)
