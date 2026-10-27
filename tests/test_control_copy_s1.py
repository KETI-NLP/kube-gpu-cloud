"""LOCAL same S1/actor with synthetic GSP interval bytes, never GPU authority."""

# ruff: noqa: F401,F811

import pytest
import test_policy_copy_s1 as policy
import test_unix_registration_s1 as prior
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from test_policy_copy_s1 import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
)
from test_rm_control_copy_decode import material
from test_runtime_rm_history_capture import start

pytestmark = pytest.mark.parametrize("installed", [False, policy.V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    _, events, control, capture = policy.sensor.__wrapped__(installed, monkeypatch)
    monkeypatch.setattr(policy, "material", material)
    trace = m._CopyPolicyCapture
    # The fake trace's existing mode is selected at its factory call only.
    coverage = policy.coverage
    monkeypatch.setattr(policy, "coverage", lambda _: coverage(m.contract.CONTROL_COPY_MODE))
    monkeypatch.setattr(m, "_ControlCopyCapture", trace)
    monkeypatch.setattr(actor, "_ControlCopyCapture", trace)
    value = m.OriginalRMHistoryCapture(capture, profile=m.CONTROL_COPY_PROFILE)
    capture.rm_history = capture.rm_history_pin = value
    append = capture.authority.journal.append

    def committed(kind, *args):
        result = append(kind, *args)
        control["entry"] = value.recorder._entry(value.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return value, events, control, capture


def test_original_context_COMMIT_before_decode_and_same_Raw_retry(sensor, monkeypatch):
    s = start(sensor)
    original = m.control_copies.decode
    seen = []

    def decode(*args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        result = original(*args, **kwargs)
        seen.append(result)
        return result

    monkeypatch.setattr(m.control_copies, "decode", decode)
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert len(s.last_client_context.roots) == 1 and s.last_user_task_view is None
    assert s.last_unix_files is s.last_client_context.original
    assert s.last_control_copies.copies[0].control_status == 0
    assert not s.last_policy_copy.policy_history.core_controls
    assert not s.last_client_context.complete_Unix_FD_lifetime
    before = list(sensor[1])
    graph = s.last_control_copies
    journal_before = s.recorder.journal.state()
    assert s.retain(expected_head="0" * 64) == value and sensor[1] == before
    assert len(seen) == 1 and seen[0] is graph and s.last_control_copies is graph
    assert s.recorder.journal.state() == journal_before
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_original_context_Gap_cannot_be_reopened_by_fixed_decoder(sensor, monkeypatch):
    s = start(sensor)
    original = m.control_copies.decode

    def rejected(*a, **kw):
        raise ValueError("TEST generation interpretation")

    monkeypatch.setattr(m.control_copies, "decode", rejected)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(m.control_copies, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=m.contract.decode_frames(s.MODE, entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).original.roots
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert before == sensor[1] and entry == s.recorder._entry(s.MODE)


@pytest.mark.parametrize("failure", ["CAS", "revoked", "fork"])
def test_context_current_CAS_and_fork_boundaries(sensor, monkeypatch, failure):
    prior.test_registration_existing_current_CAS_and_fork_boundaries(sensor, monkeypatch, failure)


@pytest.mark.parametrize("phase", ["GSPDiagnosticRead", "GSPDiagnosticRaw"])
@pytest.mark.parametrize("committed", [False, True])
def test_context_ambiguous_commit_same_Raw_no_rearm(sensor, monkeypatch, phase, committed):
    prior.test_registration_ambiguous_commit_same_Raw_no_rearm_or_resample(
        sensor,
        monkeypatch,
        phase,
        committed,
    )
