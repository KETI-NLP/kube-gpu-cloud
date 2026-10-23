"""Pure decode frame is NOT permission: live before/after, never native IO."""

import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace
from pathlib import Path

import pytest
from gpu_platform_agent import rm_vma_custody_decode as m
from test_rm_task_page_origins import tracescope
from test_rm_vma_joint_custody import material


def captured(monkeypatch):
    original, callbacks = m.root.decode, []

    def decode(raw, scope, *, current):
        callbacks.append(current)
        return original(raw, scope, current=current)

    monkeypatch.setattr(m.root, "decode", decode)
    return callbacks


@pytest.mark.parametrize("case", ["child", "missing", "pending-dup", "pending-free"])
def test_live_current_brackets_the_whole_pure_decode_and_no_permission_result_is_cached(case):
    scope = tracescope()
    raw = material(scope, case=case)
    before = deepcopy(raw)
    calls = []

    def current():
        calls.append(threading.get_ident())
        return scope

    first = m.decode_joint(raw, scope, current=current)
    second = m.decode_joint(raw, scope, current=current)
    assert len(calls) == 4 and first is not second and raw == before
    assert first.joint.original is first.mmaps
    assert first.joint.mmap_unresolved is first.mmaps.unresolved
    assert all(getattr(first, f.name) is False for f in fields(first) if not f.init)


@pytest.mark.parametrize("fault", ["before", "after", "changed-scope", "exception"])
def test_live_revocation_or_scope_drift_never_returns_a_view(monkeypatch, fault):
    scope = tracescope()
    raw = material(scope)
    callbacks = captured(monkeypatch)
    calls = []
    error = ValueError("TEST current revoked")

    def current():
        calls.append(True)
        if fault == "before" or fault == "after" and len(calls) == 2:
            return None
        if fault == "changed-scope" and len(calls) == 2:
            return replace(scope, epoch=scope.epoch + 1)
        if fault == "exception" and len(calls) == 2:
            raise error
        return scope

    with pytest.raises(ValueError) as caught:
        m.decode_joint(raw, scope, current=current)
    assert len(calls) == (1 if fault == "before" else 2)
    assert not callbacks if fault == "before" else len(callbacks) == 1
    if fault == "exception":
        assert caught.value is error
    for callback in callbacks:
        with pytest.raises(ValueError):
            callback()


@pytest.mark.parametrize("fault", ["none", "parse", "postcheck"])
def test_namespace_callback_cannot_be_reused_after_success_failure_or_lost_postcheck(
    monkeypatch, fault
):
    scope = tracescope()
    raw = material(scope)
    callbacks = captured(monkeypatch)
    calls = []
    if fault == "parse":
        fs = list(raw["frames"])
        fs[-1] = fs[-1][:-1] + b"\x01"
        raw["frames"] = tuple(fs)

    def current():
        calls.append(True)
        return None if fault == "postcheck" and len(calls) == 2 else scope

    if fault == "none":
        m.decode_joint(raw, scope, current=current)
    else:
        with pytest.raises(ValueError):
            m.decode_joint(raw, scope, current=current)
    assert len(callbacks) == 1
    with pytest.raises(ValueError):
        callbacks[0]()


def test_namespace_callback_is_not_cross_thread_authority_even_while_decode_is_active(monkeypatch):
    scope = tracescope()
    original, rejected = m.joint.tables, []

    def tables(*args, current):
        def foreign():
            with pytest.raises(ValueError):
                current()
            rejected.append(True)

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(foreign).result()
        return original(*args, current=current)

    monkeypatch.setattr(m.joint, "tables", tables)
    value = m.decode_joint(material(scope), scope, current=lambda: scope)
    assert rejected == [True] and not value.physical_authority


def test_revocation_during_last_child_interpretation_is_checked_before_result(monkeypatch):
    scope = tracescope()
    original, revoked = m.joint.tables, []

    def tables(*args, **kwargs):
        value = original(*args, **kwargs)
        revoked.append(True)
        return value

    monkeypatch.setattr(m.joint, "tables", tables)
    with pytest.raises(ValueError):
        m.decode_joint(material(scope), scope, current=lambda: None if revoked else scope)
    assert revoked == [True]


def test_later_call_rechecks_current_even_after_an_earlier_positive_decode():
    scope = tracescope()
    raw = material(scope)
    m.decode_joint(raw, scope, current=lambda: scope)
    with pytest.raises(ValueError):
        m.decode_joint(raw, scope, current=lambda: None)


def test_namespace_frame_cannot_survive_a_changed_process_identity(monkeypatch):
    scope = tracescope()
    raw = material(scope)
    original, pid, changed = m.root.decode, os.getpid(), []

    def decode(*args, **kwargs):
        changed.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(m.root, "decode", decode)
    monkeypatch.setattr(m.os, "getpid", lambda: pid + bool(changed))
    with pytest.raises(ValueError):
        m.decode_joint(raw, scope, current=lambda: scope)


@pytest.mark.parametrize("revoked", [False, True])
def test_new_decoder_process_has_no_prior_permission_or_namespace_frame(tmp_path, revoked):
    scope = tracescope()
    raw = material(scope)
    repo = Path(__file__).resolve().parents[1]
    paths = [str(p) for p in sorted((repo / "packages").glob("*/src"))]
    code = """
import json,sys
sys.path[:0]=json.loads(sys.argv[1])
from gpu_platform_agent.rm_dispatch_completion import Scope
from gpu_platform_agent.rm_vma_custody_decode import decode_joint
v=json.load(sys.stdin);scope=Scope(**v['scope']);calls=[]
def current():
 calls.append(True)
 return None if v['revoked']and len(calls)==2 else scope
raw=dict(mode=v['mode'],frames=tuple(bytes.fromhex(x)for x in v['frames']),status=v['status'])
try:
 value=decode_joint(raw,scope,current=current)
 result=dict(rejected=False,calls=len(calls),physical=value.physical_authority)
except ValueError:result=dict(rejected=True,calls=len(calls),physical=False)
print(json.dumps(result))
"""
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, json.dumps(paths)],
        input=json.dumps(
            dict(
                scope=asdict(scope),
                mode=raw["mode"],
                frames=[x.hex() for x in raw["frames"]],
                status=raw["status"],
                revoked=revoked,
            )
        ),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) == dict(rejected=revoked, calls=2, physical=False)
    assert not list(tmp_path.iterdir())
