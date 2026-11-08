"""Closed terminal-loss qualification; API/host/CUDA positives are TEST only.

Real local original S1 serialization, signed hash chains and fresh /tmp PG.
No live cluster, GPU, immutable ioctl or physical return claim.
"""

# ruff: noqa: F811
import base64
import copy
import hashlib
import json

import pytest
import test_incident_pre_native as probe_tests
import test_incident_pre_native_closure as producer_tests
import test_incident_pre_native_resolution as resolution_tests
from gpu_platform_agent import incident_pre_native as native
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
