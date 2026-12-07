"""Closed terminal-loss qualification; API/host/CUDA positives are TEST only.

Real local original S1 serialization, signed hash chains and fresh /tmp PG.
No live cluster, GPU, immutable ioctl or physical return claim.
"""

# ruff: noqa: F811
import base64
import copy
import hashlib
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_incident_pre_native as probe_tests
import test_incident_pre_native_closure as producer_tests
import test_incident_pre_native_resolution as resolution_tests
from gpu_platform_agent import incident_pre_native as native
from gpu_platform_agent import incident_systemd_session as systemd
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_contracts.incident_custody import LOST_PROFILE as CUSTODY_PROFILE
from gpu_platform_contracts.incident_pre_native import LOSS_PROFILE
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_pre_native as evidence
from gpu_platform_evidence import incident_pre_native_closure as closure
from gpu_platform_evidence.boundary_events import signed
from test_incident_pre_native import producer as producer
from test_incident_pre_native_api import sample as sample
from test_incident_pre_native_resolution import final as final
from test_incident_pre_native_resolution import originals as originals
from test_incident_s1_write_fence import case as case
from test_incident_terminal_loss import lost
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case


def convert(node, ready_raw):
    """Construct explicit TEST originals before the receipt is retained."""
    result = lost(node)
    ready = json.loads(ready_raw)
    target = ready["originals"]["startup"]["journal"]["host_bootstrap"]["target"]
    holder = result["original_holder"]
    holder.update(
        namespace=target["system_namespace"], namespace_uid=target["system_namespace_uid"]
    )
    ready["originals"]["actor"] = dict(boot_id=node["boot_id"], cgroup=holder["cgroup"])
    ready["originals_sha256"] = digest(ready["originals"])
    raw = canonical(ready)
    result["bootstrap_ready_sha256"] = hashlib.sha256(raw).hexdigest()
    return result, raw


def systemd_original(node, ready_raw):
    reference = {k: copy.deepcopy(v) for k, v in node.items() if not k.startswith("terminal")}
    reference.pop("transport_exit_code", None)
    reference.update(
        terminal_status=systemd.STATUS,
        original_holder=dict(
            unit="gpu-platform-runtime@5-222-0.service",
            invocation_id="a" * 32,
            wrapper_pid=222,
            wrapper_start_ticks=100,
            worker_pid=223,
            worker_start_ticks=101,
            prepared_image_child=None,
        ),
    )
    ready = json.loads(ready_raw)
    ready["originals"]["actor"] = dict(
        boot_id=reference["boot_id"],
        cgroup=r"/system.slice/system-gpu\x2dplatform\x2druntime.slice/gpu-platform-runtime@5-222-0.service",
        parent_pid=222,
        pid=223,
        start_ticks=101,
    )
    ready["originals_sha256"] = digest(ready["originals"])
    raw = canonical(ready)
    reference["bootstrap_ready_sha256"] = hashlib.sha256(raw).hexdigest()
    return reference, raw


@pytest.mark.parametrize("foreign_socket", [False, True])
def test_detached_systemd_trigger_rechecks_the_retained_launch_and_socket(
    tmp_path, monkeypatch, foreign_socket
):
    attempt, boot = str(uuid4()), str(uuid4())
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    session = state / ("service-control-" + attempt.replace("-", ""))
    session.mkdir(mode=0o700)
    info = session.stat()
    pin = SimpleNamespace(device=info.st_dev, inode=info.st_ino, owner=0, mode=0o40700)
    monkeypatch.setattr(systemd, "DirectoryPin", SimpleNamespace(capture=lambda path: pin))
    pin.matches = lambda fd: None
    holder = SimpleNamespace(wrapper_pid=222, worker_pid=223)
    for name, payload in (
        (
            "launch-intent.json",
            dict(
                boot_id=boot,
                wrapper_pid=222,
                automatic_retry=False,
                credentials_recorded=False,
                physical_authority=False,
            ),
        ),
        (
            "stream-intent.json",
            dict(
                profile="gpu-platform-retained-installer-stream/v1",
                original_wrapper_pid=222,
                original_child_pid=223,
                directory_pin=[pin.device, pin.inode, pin.owner, pin.mode],
                automatic_retry=False,
                physical_return_or_settlement_authority=False,
            ),
        ),
    ):
        record = session / name
        record.write_bytes(canonical(payload))
        record.chmod(0o600)
    monkeypatch.setattr(systemd.os, "readlink", lambda path: "socket:[581]")
    netpath = b"/run/foreign.sock" if foreign_socket else b"/run/gpu-platform-runtime/session.sock"
    monkeypatch.setattr(
        systemd, "bounded_read", lambda path: b"000: 00000003 0 0 0001 03 581 " + netpath
    )
    marker = dict(
        boot_id=boot,
        native_attempt_id=attempt,
        original_directory=str(state / "journal/host" / attempt),
    )
    if foreign_socket:
        with pytest.raises(ValueError):
            systemd.verify_retained_socket_origin(holder, marker)
    else:
        systemd.verify_retained_socket_origin(holder, marker)


def test_systemd_reference_needs_original_holder_and_current_exit(producer, monkeypatch):
    f = producer
    witness = native.observe(f.case.journal, f.binding, f.case.original.ready)
    payload = native.qualify(f.case.journal, f.binding, f.case.original.ready, None, witness)
    reference, raw = systemd_original(f.binding["original"], f.case.original.ready)
    binding = {**f.binding, "original": reference}
    witness["marker"]["bootstrap_ready_sha256"] = reference["bootstrap_ready_sha256"]
    holder = closure.original_systemd_holder(reference, json.loads(raw))
    payload.update(
        ready_base64=base64.b64encode(raw).decode(),
        original_terminal_status=systemd.STATUS,
    )
    evidence.inputs({k: binding[k] for k in evidence.BASE.split()})
    with pytest.raises(ValueError):
        closure.qualification(payload, binding, witness)
    payload["systemd_exit"] = closure.systemd_exit_document(holder, binding["boot_id"])
    result = closure.qualification(payload, binding, witness)
    assert result["original_systemd_exit_sha256"] == digest(payload["systemd_exit"])
    assert result["original_terminal_verified"] is False
    payload["systemd_exit"]["original_cgroup_empty"] = False
    with pytest.raises(ValueError):
        closure.qualification(payload, binding, witness)

    marker = witness["marker"]
    monkeypatch.setattr(systemd, "on_current_boot", lambda boot: boot == binding["boot_id"])
    monkeypatch.setattr(
        systemd.fence, "_stored", lambda parent, name: systemd.intent(holder, marker)
    )
    unit = dict(MainPID="0", ActiveState="inactive", InvocationID="", ControlGroup="")
    monkeypatch.setattr(systemd, "unit_properties", lambda _: unit)
    monkeypatch.setattr(systemd, "bounded_read", lambda _: b"populated 0\nfrozen 0\n")
    monkeypatch.setattr(systemd, "original_alive", lambda pid, ticks: pid == holder.worker_pid)
    with pytest.raises(ValueError):
        systemd.observe_exit(0, holder, marker)
    monkeypatch.setattr(systemd, "original_alive", lambda pid, ticks: False)
    assert systemd.observe_exit(0, holder, marker) == closure.systemd_exit_document(
        holder, marker["boot_id"]
    )
    unit["InvocationID"] = "b" * 32
    with pytest.raises(ValueError):
        systemd.observe_exit(0, holder, marker)
    # A previously closed service cannot invent a dispatch receipt. It must
    # still have systemd's exact historical identity at the time of the read.
    monkeypatch.setattr(systemd.fence, "_stored", lambda parent, name: None)
    unit["InvocationID"] = ""
    with pytest.raises(ValueError):
        systemd.observe_exit(0, holder, marker)
    unit["InvocationID"] = holder.invocation_id
    assert systemd.observe_exit(0, holder, marker) == closure.systemd_exit_document(
        holder, marker["boot_id"]
    )


@pytest.fixture
def original_custody_factory(originals, tmp_path, monkeypatch):
    # Reuse the existing complete-byte/final-cut fixtures, only replace the
    # closed mode and signed kind. Never replace the legacy v1 validator.
    previous = resolution_tests.append_qualification

    def append(journal, key, payload):
        if journal["scope"]["profile"] != LOSS_PROFILE:
            return previous(journal, key, payload)
        value = previous(journal, key, payload)
        body = evidence.verify_signed(value["records"][-1], value["journal_key"], evidence.JOURNAL)
        body.update(kind=closure.LOSS_KIND, payload=payload, payload_sha256=digest(payload))
        value["records"][-1] = signed(key, evidence.JOURNAL, body)
        return value

    monkeypatch.setattr(resolution_tests, "append_qualification", append)

    def prepare(custody, target):
        for index, node in enumerate(custody["nodes"]):
            directory = tmp_path / node["native_attempt_id"]
            directory.mkdir(mode=0o700)
            payload = resolution_tests.original_bytes(node, target, directory)
            if index == 0:
                node, raw = convert(node, base64.b64decode(payload["ready_base64"]))
                custody["nodes"][index] = node
                payload.pop("terminal_base64")
                payload.update(
                    profile=closure.LOSS_PROFILE,
                    original_terminal_status="OriginalTerminalLost",
                    ready_base64=base64.b64encode(raw).decode(),
                )
            originals.append(payload)
        custody["profile"] = CUSTODY_PROFILE

    return prepare


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    gen = producer_tests.prepared.__wrapped__(tmp_path, monkeypatch)
    s = next(gen)
    custody = s.view["custody"]["custody"]
    node, s.ready = convert(custody["custody"]["nodes"][0], s.ready)
    custody["custody"]["profile"] = CUSTODY_PROFILE
    custody["custody"]["nodes"][0] = node
    custody["custody_sha256"] = digest(custody["custody"])
    s.terminal = None
    monkeypatch.setattr(probe_tests, "PROFILE", LOSS_PROFILE)
    try:
        yield s
    finally:
        next(gen, None)


def test_loss_is_qualified_without_manufacturing_a_terminal_and_replays_once(producer):
    f = producer
    answer = producer_tests.execute(f, True)
    state = probe_tests.state(f)
    assert state["sequence"] == 4 and len(f.calls) == 1
    proof = state["qualification"]
    assert proof["profile"] == closure.LOSS_PROFILE
    assert proof["original_terminal_status"] == "OriginalTerminalLost"
    assert proof["original_terminal_verified"] is False
    assert "original_terminal_sha256" not in proof
    assert producer_tests.execute(f) == answer and len(f.calls) == 1
    assert not state["release_verified"] and not state["accounting_eligible"]


@pytest.mark.parametrize("when", ["before-commit", "lost-reply"])
def test_loss_qualification_append_failure_resume_never_redispatches_GPU(
    producer, monkeypatch, when
):
    f = producer
    append = SignedDispatchJournal.append

    def fail(self, kind, *a, **kw):
        if kind == closure.LOSS_KIND and when == "before-commit":
            raise RuntimeError("TEST interrupted")
        answer = append(self, kind, *a, **kw)
        if kind == closure.LOSS_KIND:
            raise RuntimeError("TEST lost reply")
        return answer

    with monkeypatch.context() as p:
        p.setattr(SignedDispatchJournal, "append", fail)
        with pytest.raises(RuntimeError):
            producer_tests.execute(f, True)
    assert probe_tests.state(f)["sequence"] == (3 if when == "before-commit" else 4)
    assert len(producer_tests.execute(f)["records"]) == 4 and len(f.calls) == 1


def test_loss_unknown_dispatch_cannot_retry_or_invent_terminal(producer, monkeypatch):
    f = producer
    with monkeypatch.context() as p:
        p.setattr(native, "run_child", lambda *a: (_ for _ in ()).throw(RuntimeError("TEST died")))
        with pytest.raises(RuntimeError):
            producer_tests.execute(f, True)
    with pytest.raises(ValueError, match="PreNativeProbeOutcomeUnknown"):
        producer_tests.execute(f)
    assert probe_tests.state(f)["sequence"] == 2 and not f.calls


@pytest.mark.parametrize("fault", ["terminal", "dirty-root", "writable", "authority-revoked"])
def test_loss_fails_before_dispatch_without_full_current_exclusion(producer, monkeypatch, fault):
    f = producer
    if fault == "terminal":
        f.case.original.terminal = b"{}"  # Even supplied positive bytes cannot change loss mode.
    elif fault == "dirty-root":
        (f.case.original.test_root / "TEST-old-effect").touch()
    elif fault == "writable":
        monkeypatch.setattr(native.fence, "flags", lambda _: 0)
    else:
        monkeypatch.setattr(f.remote, "view", lambda: (_ for _ in ()).throw(ValueError("revoked")))
    with pytest.raises(ValueError):
        producer_tests.execute(f, True)
    assert not f.calls and probe_tests.state(f)["sequence"] == 0


@pytest.mark.parametrize(
    "fault", ["legacy-mode", "legacy-payload", "extra-terminal", "holder", "raw", "intent"]
)
def test_loss_cannot_be_coerced_to_legacy_or_qualify_incomplete_originals(producer, fault):
    f = producer
    witness = native.observe(f.case.journal, f.binding, f.case.original.ready)
    proof = native.qualify(f.case.journal, f.binding, f.case.original.ready, None, witness)
    binding = copy.deepcopy(f.binding)
    if fault == "legacy-mode":
        binding["profile"] = probe_tests.contract.PROFILE
    elif fault == "legacy-payload":
        proof["profile"] = closure.PROFILE
    elif fault == "extra-terminal":
        proof["terminal_base64"] = base64.b64encode(b"{}").decode()
    elif fault == "holder":
        binding["original"]["original_holder"]["container_id"] = "containerd://" + "b" * 64
    elif fault == "raw":
        raw = base64.b64decode(proof["S1_base64"]) + b"TEST-corrupt"
        proof["S1_base64"] = base64.b64encode(raw).decode()
    else:
        import sqlite3
        from contextlib import closing

        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(base64.b64decode(proof["S1_base64"]))
            db.execute("INSERT INTO events VALUES(1,'{}',?,?)", ("0" * 64, "a" * 64))
            db.commit()
            raw = db.serialize()
        proof["S1_base64"] = base64.b64encode(raw).decode()
        binding["original"].update(
            S1_metadata_sha256=hashlib.sha256(raw).hexdigest(), S1_metadata_bytes=len(raw)
        )
    with pytest.raises((ValueError, KeyError)):
        closure.qualification(proof, binding, witness)


def test_loss_cut_reuses_atomic_original_disposition_and_keeps_unknown(h, final):
    assert [n["scope"]["profile"] for n in final.inputs] == [LOSS_PROFILE, evidence.PROFILE]
    resolution_tests.test_qualified_pre_effect_cut_reuses_atomic_original_disposition_and_preserves_unknown(
        h, final
    )
    result = resolution_tests.resolve(h, final)
    assert (
        result["readmission"]["profile"]
        == "incident-original-terminal-loss-readmission-input-cut/v1"
    )
    assert result["readmission"]["original_terminal_loss"]
    assert not result["readmission"]["original_terminal_verified"]


@pytest.mark.parametrize(
    "fault",
    [
        "boot",
        "node",
        "namespace",
        "source",
        "decision",
        "self",
        "no-catalog",
        "financial",
        "runtime-event",
    ],
)
def test_loss_current_authority_identity_and_financial_drift_refuses_atomic_commit(h, final, fault):
    resolution_tests.test_current_or_authorization_drift_cannot_commit(h, final, fault)


@pytest.mark.parametrize("same", [True, False])
def test_loss_competing_reviewers_cannot_double_release(h, final, same):
    resolution_tests.test_competing_final_decisions_never_double_release(h, final, same)


def test_loss_audit_rollback_restart_and_lost_reply_are_atomic(h, final, monkeypatch):
    resolution_tests.test_audit_failure_rolls_back_all_then_restart_lost_reply_replays(
        h, final, monkeypatch
    )


def test_loss_cannot_relabel_positive_accounted_usage_as_pre_native(h, final):
    resolution_tests.test_positive_accounted_usage_cannot_be_relabelled_pre_native(h, final)


@pytest.mark.parametrize("fault", ["runtime-evidence", "occupied-slot"])
def test_loss_qualification_cannot_cover_existing_effect_or_external_engine(final, fault):
    resolution_tests.test_valid_originals_cannot_cover_other_effect_or_remote_engine(final, fault)
