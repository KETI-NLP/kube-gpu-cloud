"""Local fake UAPI and frozen packets, never actual verifier/source authority."""

import errno
import hashlib
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_vma_custody_capture as capture
from gpu_platform_agent.rm_client_context_capture import _ClientContextNative
from test_runtime_vma_verifier_probe import BOOT, fake_backend, low_level

from scripts import runtime_vma_verifier_probe as m


def plan():
    return m.plan(joint=True, mapping_context=True)


def test_exact_production_fourteen_programs_and_twentyseven_map_shapes():
    value = plan()
    assert value == plan() and value["profile"] == m.CONTEXT_PROFILE
    assert len(value["maps"]) == 27 and len(value["programs"]) == 14
    shapes = tuple(tuple(r["shape"]) for r in value["maps"])
    assert shapes[7] == (1, 8, 56, 64, 0)
    assert shapes[8:22] == capture._extra_shapes(True, True)
    assert shapes[22:24] == _ClientContextNative.MAP_SHAPES[:2]
    assert shapes[24:] == ((1, 8, 8, 1024, 0),) * 3
    scope = windows.Scope(*(f"00000000-0000-0000-0000-{i:012d}" for i in range(1, 7)), 1, 1, 1, 1)
    native = SimpleNamespace(
        scope=scope,
        map_fd=100,
        records_fd=101,
        active_fd=102,
        file_maps=(103, 104, 105),
        task_binding=(122, 123, 106),
    )
    owner = object.__new__(capture._VMATrace)
    owner.event, owner.native, owner.threads_fd, owner.extra = (
        "mmap",
        native,
        107,
        tuple(range(108, 122)),
    )
    owner.capture = SimpleNamespace(
        joint=True,
        mapping_context=True,
        resource_pin=tuple((None, fd, None, None) for fd in range(124, 127)),
        _resources_current=lambda: None,
    )
    assert [r["name"] for r in value["programs"]] == [
        e + ":" + k for e in capture.CONTEXT_EVENTS for k in ("return", "entry")
    ]
    for row in value["programs"]:
        event, kind = row["name"].split(":")
        trace = owner if event == "mmap" else object.__new__(capture._VMATrace)
        if trace is not owner:
            trace.event, trace.native, trace.shared, trace.capture = (
                event,
                native,
                owner,
                owner.capture,
            )
        raw = bytes.fromhex(row["instructions"])
        assert raw == trace.instructions(kind)
        assert hashlib.sha256(raw).hexdigest() == row["sha256"]
        owned = {i: i + 1000 for i in range(100, 127)}
        relocated = m.relocate(raw, owned)
        assert m.relocate(relocated, {v: k for k, v in owned.items()}) == raw


def test_old_plan_goldens_stay_fixed_context_is_not_old_profile_relabel():
    assert (
        hashlib.sha256(m.canonical(m.plan())).hexdigest()
        == "15f0e92cd0065236f5df94a9f7273fbe7affb4e27a3617c7b30713dcc7051a4b"
    )
    old = m.plan(joint=True)
    assert (
        hashlib.sha256(m.canonical(old)).hexdigest()
        == "ab74b7e29a561cf8e13895a9df123fa53702d0a3ba3074e9a833461e05b31bd1"
    )
    new = plan()
    assert new["programs"][2:10] == old["programs"][2:]
    assert new["programs"][:2] != old["programs"][:2]


def test_low_level_only_create_info_unattached_load_reverse_owned_cleanup(monkeypatch):
    events = low_level(monkeypatch)
    result = m.qualify(plan(), lambda: None)
    assert result["verifier_accepted"] and result["maps_qualified"] == 27
    assert len(result["programs"]) == 14 and result["owned_FDs_closed"]
    assert result["attached_hooks"] == result["VMA_samples"] == result["GPU_calls"] == 0
    assert result["physical_or_accounting_authority"] is False
    assert [e[1] for e in events if e[0] == "syscall"] == [0, 15] * 27 + [5] * 14
    assert [e[1] for e in events if e[0] == "close"] == list(range(70, 29, -1))


@pytest.mark.parametrize("index", range(27))
def test_each_map_failure_stops_before_loading_and_cleans_owned_only(monkeypatch, index):
    events = fake_backend(monkeypatch, map_fail=index)
    value = m.qualify(plan(), lambda: None)
    assert value["maps_qualified"] == index and value["programs"] == []
    assert value["failure"] == dict(stage="map-create-or-info", errno=errno.EPERM)
    assert value["owned_FDs_closed"] and not value["verifier_accepted"]
    assert [e[0] for e in events] == ["map"] * (index + 1) + ["close"]


@pytest.mark.parametrize("index", range(14))
def test_each_load_failure_keeps_original_failed_program_no_retry_attach(monkeypatch, index):
    events = fake_backend(monkeypatch, load_fail=index)
    value = plan()
    result = m.qualify(value, lambda: None)
    assert result["programs"][-1] == dict(
        name=value["programs"][index]["name"], accepted=False, errno=errno.EACCES
    )
    assert len(result["programs"]) == index + 1 and result["owned_FDs_closed"]
    assert not result["verifier_accepted"] and [e[0] for e in events][-2:] == ["load", "close"]


@pytest.mark.parametrize("where", [0, 1, 26, 27, 40, 41])
def test_current_loss_cleans_without_requiring_permission_for_close(monkeypatch, where):
    events = fake_backend(monkeypatch)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls > where:
            raise ValueError("TEST revoked")

    with pytest.raises(ValueError, match="revoked"):
        m.qualify(plan(), current)
    assert events[-1] == ("close",)


@pytest.mark.parametrize(
    "field",
    [
        "profile",
        "scope",
        "map",
        "task-map",
        "resource-map",
        "name",
        "hash",
        "symbol",
        "bool",
        "extra",
    ],
)
def test_whole_plan_tamper_rejected_before_any_effect(monkeypatch, field):
    events = fake_backend(monkeypatch)
    v = plan()
    if field == "profile":
        v["profile"] = m.JOINT_PROFILE
    elif field == "scope":
        v["synthetic_scope"] = False
    elif field == "map":
        v["maps"].pop()
    elif field == "task-map":
        v["maps"][22]["shape"][1] = 8
    elif field == "resource-map":
        v["maps"][24]["shape"][2] = 16
    elif field == "name":
        v["programs"][-1]["name"] = "open:entry"
    elif field == "hash":
        v["programs"][-1]["sha256"] = "0" * 64
    elif field == "symbol":
        v["maps"][-1]["symbol"] = 999
    elif field == "bool":
        v["maps"][-1]["shape"][-1] = False
    else:
        v["verifier_accepted"] = True
    with pytest.raises(ValueError):
        m.qualify(v, lambda: None)
    assert not events


@pytest.mark.parametrize("where", [1, 27, 28, 41, 42])
def test_mutation_cannot_change_snapshot_or_publish_success(monkeypatch, where):
    v = plan()
    expected = deepcopy(v)
    events = fake_backend(monkeypatch)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls == where:
            v["maps"][-1]["shape"][2] += 1

    with pytest.raises(ValueError):
        m.qualify(v, current)
    assert events[-1] == ("close",)
    assert all(
        e[1] in [tuple(r["shape"]) for r in expected["maps"]] for e in events if e[0] == "map"
    )


@pytest.mark.parametrize("value", [None, 0, 1, "true", [], {}])
def test_context_exact_bool_and_joint_required_before_plan_or_packet(value):
    with pytest.raises(ValueError):
        m.plan(joint=True, mapping_context=value)
    with pytest.raises(ValueError):
        m.packet(BOOT, joint=True, mapping_context=value)


def test_context_without_joint_rejected_not_implicit_upgrade():
    with pytest.raises(ValueError):
        m.plan(mapping_context=True)
    with pytest.raises(ValueError):
        m.packet(BOOT, mapping_context=True)


def test_frozen_packet_cold_process_has_no_adoptable_qualification(tmp_path):
    packet = m.packet(BOOT, joint=True, mapping_context=True)
    assert packet == m.packet(BOOT, joint=True, mapping_context=True)
    assert packet["bytes"] == len(packet["code"].encode()) < 128 * 1024
    assert packet["plan_sha256"] == hashlib.sha256(m.canonical(plan())).hexdigest()
    code = """
import json,sys
v=json.load(sys.stdin);ns={};exec(compile(v['code'],'<TEST frozen context packet>','exec'),ns)
def forbidden(*a,**kw):raise AssertionError('unexpected kernel IO')
ns['_Verifier']=forbidden
try:ns['qualify']({'profile':ns['CONTEXT_PROFILE'],'verifier_accepted':True},lambda:None)
except ValueError:rejected=True
else:rejected=False
print(json.dumps(dict(rejected=rejected,maps=len(ns['PLAN']['maps']),programs=len(ns['PLAN']['programs']),no_result='result'not in ns)))
"""
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(packet),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == dict(rejected=True, maps=27, programs=14, no_result=True)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("workers", [2, 4])
def test_concurrent_plans_keep_separate_owned_backends_and_no_shared_results(monkeypatch, workers):
    barrier = threading.Barrier(workers)
    backends = []

    class Backend:
        def __init__(self, current):
            self.current, self.owner = current, threading.get_ident()
            self.maps, self.loads, self.close_ok = [], [], None
            backends.append(self)

        def map(self, shape):
            assert self.owner == threading.get_ident() and self.current() is None
            if not self.maps:
                barrier.wait(timeout=20)
            self.maps.append(shape)
            return 30 + len(self.maps)

        def load(self, raw):
            assert self.owner == threading.get_ident() and self.current() is None
            self.loads.append(raw)

        def close(self):
            assert self.owner == threading.get_ident() and self.close_ok is None
            self.close_ok = True

    monkeypatch.setattr(m, "_Verifier", Backend)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda _: m.qualify(plan(), lambda: None), range(workers)))
    assert len(backends) == workers and len({id(r) for r in results}) == workers
    assert all(len(b.maps) == 27 and len(b.loads) == 14 and b.close_ok for b in backends)
    assert all(r == results[0] and not r["physical_or_accounting_authority"] for r in results)
    assert all(backends[0].loads == b.loads for b in backends)
