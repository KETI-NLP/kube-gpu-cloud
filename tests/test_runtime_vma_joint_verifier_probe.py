"""LOCAL joint verifier contract; fake UAPI is not actual acceptance."""

import errno
import hashlib
import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_vma_custody_capture as capture
from test_runtime_vma_verifier_probe import BOOT, fake_backend, low_level

from scripts import runtime_vma_verifier_probe as m


def test_joint_plan_is_exact_production_ten_programs_and_eighteen_private_maps():
    value = m.plan(joint=True)
    assert value == m.plan(joint=True)
    assert value["profile"] == "unattached-production-vma-joint-verifier/v1"
    assert value["synthetic_scope"] is True and len(value["maps"]) == 18
    assert tuple(tuple(row["shape"]) for row in value["maps"])[8:] == capture._extra_shapes(True)
    assert tuple(row["name"] for row in value["programs"]) == tuple(
        event + ":" + kind for event in capture.JOINT_EVENTS for kind in ("return", "entry")
    )
    native = SimpleNamespace(
        scope=windows.Scope(
            *(f"00000000-0000-0000-0000-{i:012d}" for i in range(1, 7)), 1, 1, 1, 1
        ),
        map_fd=100,
        records_fd=101,
        active_fd=102,
        file_maps=(103, 104, 105),
        task_binding=(998, 999, 106),
    )
    owner = object.__new__(capture._VMATrace)
    owner.event, owner.native, owner.threads_fd, owner.extra = (
        "mmap",
        native,
        107,
        tuple(range(108, 118)),
    )
    owner.capture = SimpleNamespace(joint=True, mapping_context=False)
    for row in value["programs"]:
        event, kind = row["name"].split(":")
        trace = owner if event == "mmap" else object.__new__(capture._VMATrace)
        if event != "mmap":
            trace.event, trace.native, trace.shared, trace.capture = (
                event,
                native,
                owner,
                owner.capture,
            )
        raw = bytes.fromhex(row["instructions"])
        assert raw == trace.instructions(kind)
        assert hashlib.sha256(raw).hexdigest() == row["sha256"]


def test_old_plan_bytes_unchanged_and_joint_not_a_profile_relabel():
    old = m.plan()
    assert hashlib.sha256(m.canonical(old)).hexdigest() == (
        "15f0e92cd0065236f5df94a9f7273fbe7affb4e27a3617c7b30713dcc7051a4b"
    )
    new = m.plan(joint=True)
    assert len(old["maps"]) == 14 and len(old["programs"]) == 6
    assert old["maps"][8] != new["maps"][8]
    assert old["programs"][2] != new["programs"][2]


def test_joint_qualifier_uses_only_create_info_unattached_load_and_reverse_owned_cleanup(
    monkeypatch,
):
    events = low_level(monkeypatch)
    result = m.qualify(m.plan(joint=True), lambda: None)
    assert result["profile"] == "unattached-production-vma-joint-verifier/v1"
    assert result["verifier_accepted"] and result["owned_FDs_closed"]
    assert result["maps_qualified"] == 18 and len(result["programs"]) == 10
    assert result["failure"] is None and result["synthetic_scope"] is True
    assert result["attached_hooks"] == result["VMA_samples"] == result["GPU_calls"] == 0
    assert result["physical_or_accounting_authority"] is False
    assert [e[1] for e in events if e[0] == "syscall"] == [0, 15] * 18 + [5] * 10
    assert [e[1] for e in events if e[0] == "close"] == list(range(57, 29, -1))


@pytest.mark.parametrize("index", range(18))
def test_every_joint_map_failure_stops_before_any_load_and_closes_owned_maps(monkeypatch, index):
    events = fake_backend(monkeypatch, map_fail=index)
    result = m.qualify(m.plan(joint=True), lambda: None)
    assert result["maps_qualified"] == index and result["programs"] == []
    assert result["failure"] == dict(stage="map-create-or-info", errno=errno.EPERM)
    assert result["owned_FDs_closed"] and not result["verifier_accepted"]
    assert [e[0] for e in events] == ["map"] * (index + 1) + ["close"]


@pytest.mark.parametrize("index", range(10))
def test_every_joint_load_failure_stops_without_retry_or_attach(monkeypatch, index):
    events = fake_backend(monkeypatch, load_fail=index)
    value = m.plan(joint=True)
    result = m.qualify(value, lambda: None)
    assert result["programs"][-1] == dict(
        name=value["programs"][index]["name"], accepted=False, errno=errno.EACCES
    )
    assert len(result["programs"]) == index + 1
    assert result["owned_FDs_closed"] and not result["verifier_accepted"]
    assert [e[0] for e in events][-2:] == ["load", "close"]


@pytest.mark.parametrize("where", [0, 1, 17, 18, 27, 28])
def test_joint_current_loss_never_publishes_and_always_cleans(monkeypatch, where):
    events = fake_backend(monkeypatch)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls > where:
            raise ValueError("TEST joint current lost")

    with pytest.raises(ValueError, match="current lost"):
        m.qualify(m.plan(joint=True), current)
    assert events[-1] == ("close",)


@pytest.mark.parametrize("change", ["profile", "scope", "maps", "shape", "name", "hash", "symbol"])
def test_joint_tampering_denied_before_first_kernel_effect(monkeypatch, change):
    events = fake_backend(monkeypatch)
    value = m.plan(joint=True)
    if change == "profile":
        value["profile"] = m.PROFILE
    if change == "scope":
        value["synthetic_scope"] = False
    if change == "maps":
        value["maps"].pop()
    if change == "shape":
        value["maps"][8]["shape"][3] = 64
    if change == "name":
        value["programs"][-1]["name"] = "open:entry"
    if change == "hash":
        value["programs"][-1]["sha256"] = "0" * 64
    if change == "symbol":
        value["maps"][-1]["symbol"] = 999
    with pytest.raises(ValueError):
        m.qualify(value, lambda: None)
    assert not events


def test_joint_packet_contains_current_code_and_fresh_namespaces_get_no_prior_qualification(
    monkeypatch,
):
    monkeypatch.setattr(m.c, "CDLL", lambda *a, **kw: pytest.fail("import-time kernel IO"))
    wire = m.packet(BOOT, joint=True)
    assert wire == m.packet(BOOT, joint=True)
    assert wire["bytes"] == len(wire["code"].encode()) < 128 * 1024
    assert wire["sha256"] == hashlib.sha256(wire["code"].encode()).hexdigest()
    assert wire["plan_sha256"] == hashlib.sha256(m.canonical(m.plan(joint=True))).hexdigest()
    first, second = {}, {}
    for namespace in (first, second):
        exec(compile(wire["code"], "<TEST frozen joint packet>", "exec"), namespace)
        assert namespace["PLAN"] == m.plan(joint=True)
        assert namespace["BOOT"] == BOOT and "owned" not in namespace and "result" not in namespace
    assert first["qualify"] is not second["qualify"]


@pytest.mark.parametrize("joint", [False, True])
@pytest.mark.parametrize("where", [1, 18, 28])
def test_plan_mutation_during_current_denies_result_and_never_changes_approved_effects(
    monkeypatch, joint, where
):
    value = m.plan(joint=joint)
    events = fake_backend(monkeypatch)
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls == min(where, len(value["maps"]) + len(value["programs"]) + 1):
            value["maps"][-1]["shape"][2] += 1

    with pytest.raises(ValueError):
        m.qualify(value, current)
    assert events[-1] == ("close",)
    assert all(
        e[1] in (m.JOINT_MAP_SHAPES if joint else m.MAP_SHAPES) for e in events if e[0] == "map"
    )


@pytest.mark.parametrize("joint", [False, True])
@pytest.mark.parametrize(
    "change", ["extra", "bool-flag", "bool-symbol", "profile-type", "program-type"]
)
def test_closed_plan_types_rejected_before_effects(monkeypatch, joint, change):
    events = fake_backend(monkeypatch)
    value = m.plan(joint=joint)
    if change == "extra":
        value["verifier_accepted"] = True
    if change == "bool-flag":
        value["maps"][0]["shape"][-1] = False
    if change == "bool-symbol":
        value["maps"][0]["symbol"] = True
    if change == "profile-type":
        value["profile"] = []
    if change == "program-type":
        value["programs"][-1]["instructions"] = b"not hex"
    with pytest.raises(ValueError):
        m.qualify(value, lambda: None)
    assert not events


def test_cold_process_cannot_adopt_prior_qualification_report_as_plan(tmp_path):
    packet = m.packet(BOOT, joint=True)
    code = """
import json,sys
v=json.load(sys.stdin);ns={};exec(compile(v['code'],'<TEST frozen joint packet>','exec'),ns)
def forbidden(*a,**kw):raise AssertionError('unexpected kernel IO')
ns['_Verifier']=forbidden
report={'profile':ns['JOINT_PROFILE'],'synthetic_scope':True,'verifier_accepted':True,'owned_FDs_closed':True}
try:ns['qualify'](report,lambda:None)
except ValueError:rejected=True
else:rejected=False
print(json.dumps(dict(rejected=rejected,profile=ns['PLAN']['profile'],no_prior_result='result'not in ns)))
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
    assert json.loads(result.stdout) == dict(
        rejected=True, profile=m.JOINT_PROFILE, no_prior_result=True
    )
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("value", [None, 0, 1, "true", [], {}])
def test_joint_selector_exact_bool_before_build_or_packet(value):
    with pytest.raises(ValueError):
        m.plan(joint=value)
    with pytest.raises(ValueError):
        m.packet(BOOT, joint=value)
