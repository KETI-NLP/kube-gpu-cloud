"""TEST member/native inputs; real private S1 concurrency/process reopen only.

No cluster Create/GPU/fence/physical-return/settlement positive is supplied.
"""

import base64
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent.runtime_cdi_annotations import PREFIX, QUALIFIED, residue
from gpu_platform_agent.runtime_cdi_annotations import declaration as cdi_policy
from gpu_platform_agent.runtime_gpu_host_execution import (
    OriginalGPUHostExecution,
    _rpc_inputs,
    inputs,
)
from gpu_platform_agent.runtime_host_cri_custody import OriginalHostCRICapture
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_cri_policy import create_policy
from gpu_platform_evidence.runtime_cri_wire import create_opaque, message
from test_gpu_device_spec import GPU
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_host_cri_custody import EXECUTION, append, capture_for
from test_runtime_host_cri_custody import stored as stored
from test_runtime_member_create_policy import RECIPE, case

POLICY = {"key_prefix": PREFIX}
SECOND = "GPU-00000000-0000-0000-0000-000000000002"


def wire(v):
    return v.SerializeToString(deterministic=True)


def opaque(devices=(GPU,)):
    return create_policy(
        {
            "annotations": {"operator.example/policy": "independent"},
            "log_path": "engine/0.log",
            "CDI_devices": [{"name": QUALIFIED + d} for d in devices],
        }
    )


def packet(raw, identifier=None):
    request = message("CreateContainerRequest").FromString(raw)
    request.config.annotations[PREFIX + (identifier or str(uuid4()))] = ",".join(
        d.name for d in request.config.CDI_devices
    )
    return wire(request)


def test_closed_pure_comparison_and_original_bytes_preserved(monkeypatch):
    raw = opaque()
    incoming = packet(raw)
    value = deepcopy(POLICY)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    monkeypatch.setattr(subprocess, "run", lambda *_a, **_kw: pytest.fail("RPC"))
    assert cdi_policy(value, raw, [GPU]) == (QUALIFIED + GPU,)
    assert residue(incoming, value, raw, [GPU]) == raw
    assert create_opaque(incoming) == incoming != raw
    assert value == POLICY


@pytest.mark.parametrize(
    "bad",
    [
        "null",
        "unknown",
        "custom-prefix",
        "empty-plan",
        "duplicate-plan",
        "other-plan",
        "bad-uuid",
        "empty-CDI",
        "duplicate-CDI",
        "all-CDI",
        "other-vendor",
        "reserved-annotation",
    ],
)
def test_independent_policy_rejections(bad):
    value, devices, raw = deepcopy(POLICY), [GPU], opaque()
    request = message("CreateContainerRequest").FromString(raw)
    if bad == "null":
        value = None
    elif bad == "unknown":
        value["adopt_received"] = True
    elif bad == "custom-prefix":
        value["key_prefix"] = "other.example/"
    elif bad == "empty-plan":
        devices = []
    elif bad == "duplicate-plan":
        devices *= 2
    elif bad == "other-plan":
        devices = [SECOND]
    elif bad == "bad-uuid":
        devices = ["GPU-invented"]
    elif bad == "empty-CDI":
        request.config.ClearField("CDI_devices")
    elif bad == "duplicate-CDI":
        request.config.CDI_devices.add(name=QUALIFIED + GPU)
    elif bad == "all-CDI":
        request.config.CDI_devices[0].name = QUALIFIED + "all"
    elif bad == "other-vendor":
        request.config.CDI_devices[0].name = "other.example/gpu=" + GPU
    else:
        request.config.annotations[PREFIX + str(uuid4())] = QUALIFIED + GPU
    with pytest.raises(ValueError):
        cdi_policy(value, wire(request), devices)


@pytest.mark.parametrize(
    "bad",
    [
        "missing",
        "second",
        "other-vendor",
        "custom-prefix",
        "uppercase",
        "nil",
        "uuid1",
        "bad-variant",
        "suffix",
        "value-empty",
        "value-other",
        "value-all",
        "value-space",
        "value-duplicate",
        "CDI-empty",
        "CDI-other",
        "CDI-duplicate",
        "unknown-wire",
    ],
)
def test_received_class_rejects_without_adoption(bad):
    raw = opaque()
    request = message("CreateContainerRequest").FromString(packet(raw))
    key = next(k for k in request.config.annotations if k.startswith("cdi.k8s.io/"))
    if bad == "missing":
        del request.config.annotations[key]
    elif bad == "second":
        request.config.annotations[PREFIX + str(uuid4())] = QUALIFIED + GPU
    elif bad in {
        "other-vendor",
        "custom-prefix",
        "uppercase",
        "nil",
        "uuid1",
        "bad-variant",
        "suffix",
    }:
        value = request.config.annotations[key]
        del request.config.annotations[key]
        changes = {
            "other-vendor": "cdi.k8s.io/other_" + str(uuid4()),
            "custom-prefix": "other.example/nvidia_" + str(uuid4()),
            "uppercase": PREFIX + "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA",
            "nil": PREFIX + "00000000-0000-0000-0000-000000000000",
            "uuid1": PREFIX + "00000000-0000-1000-8000-000000000000",
            "bad-variant": PREFIX + "00000000-0000-4000-0000-000000000000",
            "suffix": key + "/escape",
        }
        request.config.annotations[changes[bad]] = value
    elif bad.startswith("value-"):
        request.config.annotations[key] = {
            "value-empty": "",
            "value-other": QUALIFIED + SECOND,
            "value-all": QUALIFIED + "all",
            "value-space": " " + QUALIFIED + GPU,
            "value-duplicate": ",".join([QUALIFIED + GPU] * 2),
        }[bad]
    elif bad == "CDI-empty":
        request.config.ClearField("CDI_devices")
    elif bad == "CDI-other":
        request.config.CDI_devices[0].name = QUALIFIED + SECOND
    elif bad == "CDI-duplicate":
        request.config.CDI_devices.add(name=QUALIFIED + GPU)
    incoming = wire(request) + (b"\xf8\x07\x01" if bad == "unknown-wire" else b"")
    before = wire(request)
    with pytest.raises(ValueError):
        residue(incoming, POLICY, raw, [GPU])
    assert wire(request) == before


def test_independent_order_preserved_not_taken_from_received_list():
    raw = opaque((SECOND, GPU))
    assert cdi_policy(POLICY, raw, [GPU, SECOND]) == (QUALIFIED + SECOND, QUALIFIED + GPU)
    assert residue(packet(raw), POLICY, raw, [GPU, SECOND]) == raw
    with pytest.raises(ValueError):
        residue(packet(opaque((GPU, SECOND))), POLICY, raw, [GPU, SECOND])


@pytest.fixture
def bound(declaration, monkeypatch):
    value, member, _, _, _, graph, _, remote, queries = case(declaration)
    request = message("CreateContainerRequest").FromString(
        base64.b64decode(value["rpc"]["create_opaque_base64"])
    )
    request.config.CDI_devices.add(name=QUALIFIED + GPU)
    value["rpc"]["create_opaque_base64"] = base64.b64encode(wire(request)).decode()
    value["rpc"]["cdi_annotations"] = deepcopy(POLICY)
    before = canonical(value)
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    result = resolution.bind_execution(value, remote, current=lambda: None)
    assert canonical(value) == before and len(queries) == 1 and inputs(result) == result
    frame = object.__new__(OriginalGPUHostExecution)
    frame.value, frame.target = result, member
    frame.materialized_sandbox = base64.b64decode(declaration["rpc"]["sandbox_request_base64"])
    frame.sandbox_target = SimpleNamespace(container_id="a" * 64)
    request = message("CreateContainerRequest").FromString(
        base64.b64decode(result["rpc"]["create_opaque_base64"])
    )
    request.pod_sandbox_id = frame.sandbox_target.container_id
    request.sandbox_config.CopyFrom(
        message("RunPodSandboxRequest").FromString(frame.materialized_sandbox).config
    )
    request.config.metadata.name = "engine"
    request.config.image.image = "TEST/independent-image"
    next(
        m for m in request.config.mounts if m.container_path == "/dev/termination-log"
    ).host_path = RECIPE["pods_directory"] + "/" + member.pod_uid + "/containers/engine/1234abcd"
    return frame, packet(wire(request))


def test_member_and_termination_class_keep_full_CDI_wire(bound):
    frame, raw = bound
    before = canonical(frame.value)
    parsed = message("CreateContainerRequest").FromString(raw)
    parsed.ClearField("pod_sandbox_id")
    assert frame.check_deferred_create(raw) == wire(parsed)
    assert canonical(frame.value) == before
    assert any(k.startswith(PREFIX) for k in parsed.config.annotations)


@pytest.mark.parametrize(
    "bad", ["annotation", "device", "mount", "flags", "log", "privilege", "opt-out"]
)
def test_full_opaque_remains_exact_after_class_comparison(bound, bad):
    frame, raw = bound
    request = message("CreateContainerRequest").FromString(raw)
    if bad == "annotation":
        request.config.annotations["operator.example/policy"] = "received-self-approval"
    elif bad == "device":
        request.config.devices.add(host_path="/dev/nvidia99", container_path="/dev/nvidia99")
    elif bad == "mount":
        request.config.mounts[0].host_path = "/"
    elif bad == "flags":
        request.config.mounts[0].readonly = True
    elif bad == "log":
        request.config.log_path = "different"
    elif bad == "privilege":
        request.config.linux.security_context.privileged = True
    else:
        del frame.value["rpc"]["cdi_annotations"]
    with pytest.raises(ValueError):
        frame.check_deferred_create(wire(request))


@pytest.mark.parametrize("bad", ["empty-CDI", "other-GPU", "reserved", "custody", "policy"])
def test_invalid_independent_CDI_rejects_before_central_query(declaration, monkeypatch, bad):
    value, _, _, _, _, graph, _, remote, queries = case(declaration)
    request = message("CreateContainerRequest").FromString(
        base64.b64decode(value["rpc"]["create_opaque_base64"])
    )
    if bad != "empty-CDI":
        request.config.CDI_devices.add(name=QUALIFIED + (SECOND if bad == "other-GPU" else GPU))
    value["rpc"]["cdi_annotations"] = deepcopy(POLICY)
    if bad == "reserved":
        request.config.annotations[PREFIX + str(uuid4())] = QUALIFIED + GPU
    elif bad == "custody":
        del value["rpc"]["request_custody"]
    elif bad == "policy":
        value["rpc"]["cdi_annotations"]["adopt_received"] = True
    value["rpc"]["create_opaque_base64"] = base64.b64encode(wire(request)).decode()
    monkeypatch.setattr(resolution, "KubernetesHTTPS", lambda _c: graph.upstream)
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: None)
    assert queries == []


def test_32_pure_UUID_comparisons_are_not_replay_or_execution_grants(bound):
    frame, raw = bound
    before = canonical(frame.value)
    request = message("CreateContainerRequest").FromString(raw)
    del request.config.annotations[
        next(k for k in request.config.annotations if k.startswith(PREFIX))
    ]
    wires = [packet(wire(request)) for _ in range(32)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(frame.check_deferred_create, wires))
    assert len(set(wires)) == len(set(results)) == 32 and canonical(frame.value) == before


def test_existing_S1_preserves_first_UUID_wire_and_denies_32_competing_replacements(stored):
    journal, _, _, pair = stored
    assert append(stored) == append(stored, phase="HostCRIResult") == "Recorded"
    request = message("CreateContainerRequest").FromString(pair[0][1])
    request.config.CDI_devices.add(name=QUALIFIED + GPU)
    wires = [packet(wire(request)) for _ in range(32)]

    def submit(raw):
        try:
            return raw, append(stored, index=1, raw=raw)
        except ValueError:
            return raw, "Rejected"

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(submit, wires))
    assert [s for _, s in rows].count("Recorded") == 1
    assert [s for _, s in rows].count("Rejected") == 31
    original = next(raw for raw, status in rows if status == "Recorded")
    assert journal.host_cri_wire(EXECUTION, "CreateContainer", "HostCRIIntent") == original
    before = journal.host_read()
    assert before["unknown_request_outcome"]
    assert append(stored, index=1, raw=original) == "AlreadyRecorded"
    assert journal.host_read() == before


def test_two_fresh_processes_reopen_same_independent_policy_without_adopting_input(tmp_path):
    path = tmp_path / "TEST-policy.json"
    document = {
        "policy": POLICY,
        "approved": base64.b64encode(opaque()).decode(),
        "incoming": base64.b64encode(packet(opaque())).decode(),
        "devices": [GPU],
    }
    path.write_bytes(canonical(document))
    code = "import base64,json,sys; from gpu_platform_agent.runtime_cdi_annotations import residue; v=json.load(open(sys.argv[1])); raw=base64.b64decode(v['approved']); assert residue(base64.b64decode(v['incoming']),v['policy'],raw,v['devices'])==raw; print('TEST-comparison-only')"
    rows = [
        subprocess.run([sys.executable, "-I", "-B", "-c", code, str(path)], capture_output=True)
        for _ in range(2)
    ]
    assert all(r.returncode == 0 for r in rows) and rows[0].stdout == rows[1].stdout
    assert path.read_bytes() == canonical(document)


@pytest.mark.parametrize("lost_ack", [False, True])
def test_CDI_original_Create_Unknown_reopens_without_replacement_or_replay(
    stored, monkeypatch, lost_ack
):
    journal, plan, member, pair = stored
    request = message("CreateContainerRequest").FromString(pair[0][1])
    request.config.CDI_devices.add(name=QUALIFIED + GPU)
    original, changed = packet(wire(request)), packet(wire(request))
    capture = capture_for(journal, plan, member)
    capture.begin("RunPodSandbox", pair[0][0])
    capture.result("RunPodSandbox", pair[1][0])
    real_append = journal.host_cri_event
    if lost_ack:

        def lose(*a, **kw):
            real_append(*a, **kw)
            raise OSError("TEST after durable Create commit")

        monkeypatch.setattr(journal, "host_cri_event", lose)
        with pytest.raises(OSError):
            capture.begin("CreateContainer", original)
        monkeypatch.setattr(journal, "host_cri_event", real_append)
    else:
        capture.begin("CreateContainer", original)
    before = journal.host_read()
    assert before["unknown_request_outcome"]
    for raw in (original, changed):
        with pytest.raises(ValueError):
            capture.begin("CreateContainer", raw)
    assert journal.host_read() == before
    payload = dict(
        args=journal.read_view_args,
        snapshot=before,
        execution=capture.execution,
        original=dict(
            plan=plan.record(),
            execution_sha256=capture.execution,
            member=member.record(),
            method="CreateContainer",
            phase="HostCRIIntent",
        ),
        raw=original.hex(),
        changed=changed.hex(),
    )
    code = """
import json,sys
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
v=json.load(sys.stdin);j=S1InstallJournal(**v['args']);raw=bytes.fromhex(v['raw'])
assert j.host_read()==v['snapshot'] and j.host_read()['unknown_request_outcome']
assert j.host_cri_wire(v['execution'],'CreateContainer','HostCRIIntent')==raw
assert j.host_cri_event(**v['original'],raw=raw)=='AlreadyRecorded'
try:j.host_cri_event(**v['original'],raw=bytes.fromhex(v['changed']))
except ValueError:pass
else:raise AssertionError('TEST UUID must not replace original wire')
assert j.host_read()==v['snapshot'];j.close();print('TEST-original-Unknown-no-RPC')
"""
    rows = [
        subprocess.run(
            [sys.executable, "-I", "-B", "-c", code],
            input=canonical(payload),
            capture_output=True,
            timeout=30,
        )
        for _ in range(2)
    ]
    assert all(r.returncode == 0 for r in rows), [r.stderr.decode() for r in rows]
    assert rows[0].stdout == rows[1].stdout and journal.host_read() == before


@pytest.mark.parametrize("bad", ["prefix", "devices", "opaque"])
def test_CDI_declaration_mutation_rejects_before_original_Create_intent(stored, monkeypatch, bad):
    journal, plan, member, pair = stored
    frame = capture_for(journal, plan, member).frame
    frame.value = {
        "rpc": {
            "cdi_annotations": deepcopy(POLICY),
            "create_opaque_base64": base64.b64encode(opaque()).decode(),
        },
        "allocation_plan": {"device_uuids": [GPU]},
    }
    capture = OriginalHostCRICapture(frame)
    capture.current()
    capture.begin("RunPodSandbox", pair[0][0])
    capture.result("RunPodSandbox", pair[1][0])
    if bad == "prefix":
        capture.frame.value["rpc"]["cdi_annotations"]["key_prefix"] = "received.example/"
    elif bad == "devices":
        capture.frame.value["allocation_plan"]["device_uuids"] = [SECOND]
    else:
        capture.frame.value["rpc"]["create_opaque_base64"] = base64.b64encode(
            opaque((SECOND,))
        ).decode()
    before = journal.host_read()
    with pytest.raises(ValueError):
        capture.begin("CreateContainer", pair[0][1])
    assert journal.host_read() == before and not journal.host_cri_wire(
        capture.execution, "CreateContainer", "HostCRIIntent"
    )


@pytest.mark.parametrize("lost", [False, True])
def test_current_recheck_after_CDI_comparison_precedes_any_materialize_or_native_effect(
    bound, lost
):
    frame, raw = bound
    frame.pid, frame.lock = os.getpid(), threading.RLock()
    frame.cri_capture, frame.failed, frame.failed_pin = None, False, False
    frame.stage, frame.termination_mount = "sandbox", None
    frame._local = lambda: None
    events = []

    def current():
        events.append("current")
        if lost:
            raise ValueError("TEST current permission revoked")

    frame.current = current
    frame._materialize_create = lambda *_a: events.append("materialize")
    frame._create_container = lambda *_a: events.append("native-TEST") or "b" * 64
    if lost:
        with pytest.raises(ValueError):
            frame.create_container(raw)
        assert events == ["current"] and frame.failed
    else:
        assert frame.create_container(raw) == "b" * 64
        assert events == ["current", "materialize", "native-TEST"] and not frame.failed


@pytest.mark.parametrize("mode", ["legacy", "CDI-no-plan", "CDI-plan"])
def test_legacy_RPC_check_signature_kept_but_CDI_requires_independent_devices(declaration, mode):
    if mode == "legacy":
        from gpu_platform_agent.runtime_gpu_host_execution import _target

        member = _target(declaration)
        assert _rpc_inputs(declaration["rpc"], pod_uid=member.pod_uid)[2:] == (False, False)
        return
    value, member, _, _, _, _, _, _, _ = case(declaration)
    request = message("CreateContainerRequest").FromString(
        base64.b64decode(value["rpc"]["create_opaque_base64"])
    )
    request.config.CDI_devices.add(name=QUALIFIED + GPU)
    value["rpc"]["create_opaque_base64"] = base64.b64encode(wire(request)).decode()
    value["rpc"]["cdi_annotations"] = deepcopy(POLICY)
    if mode == "CDI-no-plan":
        with pytest.raises(ValueError):
            _rpc_inputs(value["rpc"], pod_uid=member.pod_uid)
    else:
        assert _rpc_inputs(value["rpc"], pod_uid=member.pod_uid, device_uuids=[GPU])[2:] == (
            True,
            True,
        )
