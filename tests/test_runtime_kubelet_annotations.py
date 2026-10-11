"""Original wire/local Go/Unix/pidfd/S1; positive native/central/Pod are TEST.

No actual pilot first Run/GPU/fence/physical return/settlement acceptance.
"""

import base64
from copy import deepcopy

import pytest
import test_runtime_deferred_run as original
import test_runtime_gpu_host_execution as legacy
import test_runtime_member_requests as member
import test_runtime_member_resolution_startup as pending
from gpu_platform_agent import runtime_gpu_host_execution as host
from gpu_platform_agent import runtime_member_requests as contract
from gpu_platform_agent import runtime_member_resolution as resolution
from gpu_platform_agent import runtime_sandbox_rpc as sandbox_rpc
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_kubelet_annotations as module
from gpu_platform_evidence.runtime_cri_wire import message, sandbox_opaque
from test_runtime_cri_request_order import reordered

APPROVAL = {"profile": module.PROFILE}
DIAGNOSTICS = {
    "kubernetes.io/config.source": "api",
    "kubernetes.io/config.seen": "2026-10-10T23:33:54.153250745Z",
}
target = original.target
image = original.image
case = original.case
bridge_binary = original.bridge_binary
coordinator = original.coordinator
pipeline = original.pipeline
wire = original.wire
METHODS = original.METHODS


def local_pair(pair):
    run = message("RunPodSandboxRequest").FromString(pair[0])
    run.config.annotations.update(DIAGNOSTICS)
    create = message("CreateContainerRequest").FromString(pair[1])
    create.sandbox_config.CopyFrom(run.config)
    return wire(run), wire(create)


@pytest.fixture
def declaration(target, case, tmp_path_factory):
    value = original.declaration.__wrapped__(target, case, tmp_path_factory)
    value["rpc"]["kubelet_annotations"] = deepcopy(APPROVAL)
    case["pair"] = local_pair(case["pair"])
    return value


@pytest.mark.parametrize(
    "stamp",
    [
        "2026-10-10T23:33:54.153250745Z",
        "2026-10-10T23:33:54Z",
        "2026-10-11T08:33:54.1+09:00",
        "2000-02-29T00:00:00-03:30",
        "1900-01-01T00:00:00Z",
        "9999-12-31T23:59:59.999999999Z",
    ],
)
def test_diagnostic_stamp_is_not_clock_or_permission(stamp):
    values = DIAGNOSTICS | {"kubernetes.io/config.seen": stamp, "ordinary": "exact"}
    assert module.runtime_annotations(values, APPROVAL) == {"ordinary": "exact"}
    assert values["kubernetes.io/config.seen"] == stamp


@pytest.mark.parametrize(
    "stamp",
    [
        "",
        "not-a-date",
        "2026-02-29T00:00:00Z",
        "2026-13-01T00:00:00Z",
        "2026-10-10T24:00:00Z",
        "2026-10-10T23:33:60Z",
        "2026-10-10 23:33:54Z",
        "2026-10-10T23:33:54",
        "2026-10-10T23:33:54.1234567890Z",
        "2026-10-10T23:33:54+24:00",
        "2026-10-10T23:33:54+01:60",
        "2026-10-10T23:33:54Z\0",
        "2026-10-10T23:33:54Z\n",
        None,
        1,
        True,
    ],
)
def test_malformed_timestamp_denied(stamp):
    with pytest.raises(ValueError):
        module.runtime_annotations(DIAGNOSTICS | {"kubernetes.io/config.seen": stamp}, APPROVAL)


@pytest.mark.parametrize(
    "value",
    [
        None,
        {},
        {"profile": "foreign"},
        {"profile": module.PROFILE, "extra": False},
        {"profile": True},
        {"profile": module.PROFILE, "keys": list(module.LOCAL)},
    ],
)
def test_closed_policy(value):
    with pytest.raises(ValueError):
        module.runtime_annotations(DIAGNOSTICS, value)


@pytest.mark.parametrize("source", ["file", "http", "", "API", "api\0", None])
def test_other_source_not_adopted(source):
    with pytest.raises(ValueError):
        module.runtime_annotations(DIAGNOSTICS | {"kubernetes.io/config.source": source}, APPROVAL)


@pytest.mark.parametrize("key", sorted(module.LOCAL))
def test_missing_or_operator_API_injected_local_keys_denied(key):
    values = dict(DIAGNOSTICS)
    del values[key]
    with pytest.raises(ValueError):
        module.runtime_annotations(values, APPROVAL)
    with pytest.raises(ValueError):
        module.runtime_annotations({key: ""}, APPROVAL, approved=True)
    with pytest.raises(ValueError):
        module.api_annotations({key: DIAGNOSTICS[key]}, APPROVAL)


@pytest.mark.parametrize("key", sorted(module.RESULT))
def test_CNI_results_only_API_side_never_approved_or_incoming(key):
    values = {key: "TEST post-CNI result", "ordinary": "exact"}
    assert module.api_annotations(values, APPROVAL) == {"ordinary": "exact"}
    with pytest.raises(ValueError):
        module.runtime_annotations(values, APPROVAL, approved=True)
    with pytest.raises(ValueError):
        module.runtime_annotations(values | DIAGNOSTICS, APPROVAL)
    assert values[key] == "TEST post-CNI result"


@pytest.mark.parametrize(
    "key",
    [
        "kubernetes.io/config.hash",
        "kubernetes.io/foreign",
        "cni.projectcalico.org/ipAddrs",
        "cni.projectcalico.org/ipv4pools",
        "cni.projectcalico.org/podIP-extra",
        "ordinary",
    ],
)
def test_no_prefix_wildcards(key):
    values = {key: "must match"}
    assert module.runtime_annotations(values | DIAGNOSTICS, APPROVAL) == values
    assert module.api_annotations(values, APPROVAL) == values


def test_empty_policy_and_full_wire_kept_separate(case):
    assert module.residue(b"", APPROVAL, approved=True) == b""
    run, _ = local_pair(case["pair"])
    assert module.residue(run, APPROVAL) == sandbox_opaque(case["pair"][0])
    assert sandbox_opaque(run) != sandbox_opaque(case["pair"][0])
    with pytest.raises(ValueError):
        module.residue(sandbox_opaque(run), APPROVAL, approved=True)
    with pytest.raises(ValueError):
        module.residue(run + b"\x98\x06\x01", APPROVAL)
    assert (
        dict(message("RunPodSandboxRequest").FromString(run).config.annotations).items()
        >= DIAGNOSTICS.items()
    )


@pytest.mark.parametrize("field", ["hostname", "dns", "security", "ordinary"])
def test_all_other_runtime_residue_stays_exact(case, field):
    raw, _ = local_pair(case["pair"])
    run = message("RunPodSandboxRequest").FromString(raw)
    if field == "hostname":
        run.config.hostname = "foreign"
    elif field == "dns":
        run.config.dns_config.servers.append("192.0.2.1")
    elif field == "security":
        run.config.linux.security_context.seccomp.profile_type = 1
    else:
        run.config.annotations["ordinary"] = "foreign"
    assert module.residue(wire(run), APPROVAL) != sandbox_opaque(case["pair"][0])


def test_declaration_closed_before_IO_or_central_lookup(declaration, monkeypatch):
    monkeypatch.setattr(host.os, "open", lambda *_a, **_kw: pytest.fail("unexpected IO"))
    assert canonical(host.inputs(declaration)) == canonical(declaration)
    for change in ({"kubelet_annotations": {}}, {"request_custody": "foreign"}):
        bad = deepcopy(declaration)
        bad["rpc"].update(change)
        with pytest.raises(host.GPUHostExecutionError):
            host.inputs(bad)
    for key in sorted(module.LOCAL | module.RESULT):
        bad = deepcopy(declaration)
        run = message("RunPodSandboxRequest").FromString(
            base64.b64decode(bad["rpc"]["sandbox_opaque_base64"])
        )
        run.config.annotations[key] = ""
        bad["rpc"]["sandbox_opaque_base64"] = base64.b64encode(wire(run)).decode()
        with pytest.raises(host.GPUHostExecutionError):
            host.inputs(bad)


@pytest.mark.parametrize("bad", ["profile", "custody", "approved-local", "approved-CNI"])
def test_pending_independent_policy_rejects_before_central_query(target, bad):
    value, member_target = pending.pending(legacy.declaration.__wrapped__(target))
    value["rpc"]["kubelet_annotations"] = deepcopy(APPROVAL)
    resolution.declaration(value)
    if bad == "profile":
        value["rpc"]["kubelet_annotations"]["extra"] = True
    elif bad == "custody":
        del value["rpc"]["request_custody"]
    else:
        run = message("RunPodSandboxRequest").FromString(
            base64.b64decode(value["rpc"]["sandbox_opaque_base64"])
        )
        key = (
            "kubernetes.io/config.seen"
            if bad == "approved-local"
            else "cni.projectcalico.org/podIP"
        )
        run.config.annotations[key] = ""
        value["rpc"]["sandbox_opaque_base64"] = base64.b64encode(wire(run)).decode()
    remote, queries = pending.reader(member_target)
    callbacks = []
    with pytest.raises(ValueError):
        resolution.bind_execution(value, remote, current=lambda: callbacks.append(True))
    assert queries == callbacks == []


@pytest.mark.parametrize("rank", [0, 1])
def test_real_member_program_gate_and_full_Pod_view(rank):
    c = member.case(rank)
    run, create = local_pair(c["pair"])
    before = contract.pod_view(c["pod"])
    for key in module.RESULT:
        c["pod"]["metadata"].setdefault("annotations", {})[key] = "TEST post-CNI result"
    assert contract.pod_view(c["pod"]) != before
    args = (c["target"], c["prepared"], c["pod"], run, create, c["runtime"])
    with pytest.raises(contract.RuntimeMemberRequestError):
        contract.validate_requests(*args, api=c["graph"].upstream)
    contract.validate_requests(*args, api=c["graph"].upstream, kubelet_annotations=APPROVAL)
    c["pod"]["metadata"]["annotations"]["ordinary"] = "foreign"
    with pytest.raises(contract.RuntimeMemberRequestError):
        contract.validate_requests(*args, api=c["graph"].upstream, kubelet_annotations=APPROVAL)


def test_first_Run_Create_restart_replay_preserves_original_diagnostics(pipeline, case):
    ingress, frame, events, _, _, query, *_ = pipeline
    first = reordered(case["pair"][0], message("RunPodSandboxRequest").DESCRIPTOR)
    assert "raw" in query(METHODS[0], first)
    assert frame.materialized_sandbox == case["pair"][0]
    assert frame.sandbox_rpc.kwargs["kubelet_annotations"] == APPROVAL
    for key in module.RESULT:
        case["pod"]["metadata"].setdefault("annotations", {})[key] = "TEST after CNI"
    create = original.custody.deferred.actual_create(frame, case, resolved=True)
    assert "raw" in query(METHODS[1], create)
    assert "raw" in query(
        METHODS[2], wire(message("StartContainerRequest")(container_id=frame.created_id))
    )
    frame.restart_workers()
    assert "raw" in query(METHODS[0], first)
    assert (
        frame.cri_capture.journal.host_cri_wire(
            frame.cri_capture.execution, "RunPodSandbox", "HostCRIIntent"
        )
        == first
    )
    assert ingress.responses[METHODS[0]][0] == first
    assert events.count("sandbox-rpc.run") == events.count("create.run") == 1


def test_32_authenticated_dispatch_race_one_effect(pipeline, case):
    original.test_32_authenticated_dispatch_race_one_native_attempt(pipeline, case)


def test_lost_response_Unknown_retains_raw_no_retry(pipeline, case, monkeypatch):
    original.test_uncertain_native_Run_preserves_first_raw_no_resend(pipeline, case, monkeypatch)


@pytest.mark.parametrize("field", ["missing", "source", "stamp", "CNI", "ordinary", "unknown"])
def test_bad_actual_diagnostics_no_journal_effect_or_policy_adoption(pipeline, case, field):
    _, frame, events, _, _, query, *_ = pipeline
    run = message("RunPodSandboxRequest").FromString(case["pair"][0])
    if field == "missing":
        del run.config.annotations["kubernetes.io/config.seen"]
    elif field == "source":
        run.config.annotations["kubernetes.io/config.source"] = "file"
    elif field == "stamp":
        run.config.annotations["kubernetes.io/config.seen"] = "invalid"
    elif field == "CNI":
        run.config.annotations["cni.projectcalico.org/podIP"] = "TEST untrusted result"
    elif field == "ordinary":
        run.config.annotations["ordinary"] = "unapproved"
    raw = wire(run) + (b"\x98\x06\x01" if field == "unknown" else b"")
    before = frame.cri_capture.journal.host_read()
    assert query(METHODS[0], raw) == {"error": "INVALID_ARGUMENT"}
    assert frame.materialized_sandbox is None and not frame.failed
    assert frame.cri_capture.journal.host_read() == before and "sandbox-rpc.run" not in events
    assert "raw" in query(METHODS[0], case["pair"][0])


def test_concrete_original_capture_policy_is_detached_no_native_or_journal_effect(
    coordinator, case
):
    frame, _, events, *_ = coordinator
    frame.prepare()
    before = frame.cri_capture.journal.host_read()
    approved = deepcopy(APPROVAL)
    result = sandbox_rpc._annotation_policy(frame.cri_capture, case["pair"][0], approved)
    approved["profile"] = "foreign"
    assert result == canonical(APPROVAL)
    assert frame.cri_capture.journal.host_read() == before and "sandbox-rpc.run" not in events


@pytest.mark.parametrize("bad", ["capture", "policy", "raw", "declaration"])
def test_actual_original_capture_cannot_borrow_another_policy(coordinator, case, bad):
    frame, _, events, *_ = coordinator
    frame.prepare()
    before = frame.cri_capture.journal.host_read()
    capture, raw, approval = frame.cri_capture, case["pair"][0], deepcopy(APPROVAL)
    if bad == "capture":
        capture = object()
    elif bad == "policy":
        approval["profile"] = "foreign"
    elif bad == "raw":
        run = message("RunPodSandboxRequest").FromString(raw)
        run.config.hostname = "foreign"
        raw = wire(run)
    else:
        del frame.value["rpc"]["kubelet_annotations"]
    with pytest.raises(ValueError):
        sandbox_rpc._annotation_policy(capture, raw, approval)
    assert frame.cri_capture.journal.host_read() == before and "sandbox-rpc.run" not in events


@pytest.mark.parametrize("key", sorted(module.LOCAL | module.RESULT))
def test_current_Pod_annotation_race_still_denies_before_effect(pipeline, case, monkeypatch, key):
    _, frame, events, _, _, query, *_ = pipeline
    validate = contract.validate_sandbox_request

    def race(*args, **kwargs):
        validate(*args, **kwargs)
        case["pod"]["metadata"].setdefault("annotations", {})[key] = "TEST raced"

    monkeypatch.setattr(contract, "validate_sandbox_request", race)
    before = frame.cri_capture.journal.host_read()
    assert "error" in query(METHODS[0], case["pair"][0])
    assert frame.failed and frame.materialized_sandbox is None
    assert frame.cri_capture.journal.host_read() == before and "sandbox-rpc.run" not in events
