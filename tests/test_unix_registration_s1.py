"""Same LOCAL original S1/actor, TEST registration kernel bytes only."""

# ruff: noqa: F401,F811

import pytest
import test_policy_copy_s1 as prior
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
from test_rm_unix_registration_decode import material
from test_runtime_rm_history_capture import assert_same_retained_retry, start

pytestmark = pytest.mark.parametrize("installed", [False, prior.V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    _, events, control, capture = prior.sensor.__wrapped__(installed, monkeypatch)
    monkeypatch.setattr(prior, "material", material)
    trace = m._CopyPolicyCapture  # original fake capture only, not a runtime replacement
    monkeypatch.setattr(m, "_RegistrationCapture", trace)
    monkeypatch.setattr(actor, "_RegistrationCapture", trace)
    value = m.OriginalRMHistoryCapture(capture, profile=m.UNIX_REGISTRATION_PROFILE)
    capture.rm_history = capture.rm_history_pin = value
    append = capture.authority.journal.append

    def committed(kind, *args):
        result = append(kind, *args)
        control["entry"] = value.recorder._entry(value.MODE)
        return result

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return value, events, control, capture


def test_original_registration_COMMIT_before_semantics_no_FD_adoption(sensor, monkeypatch):
    s = start(sensor)
    original = m.unix_registration.decode
    seen = []

    def decode(*args, **kwargs):
        assert "raw" in s.recorder._entry(s.MODE)
        result = original(*args, **kwargs)
        seen.append(result)
        return result

    monkeypatch.setattr(m.unix_registration, "decode", decode)
    value = s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.last_unix_registration.registrations and s.last_user_task_view is None
    item = s.last_unix_registration.registrations[0]
    assert not item.FD_generation_established and not item.physical_authority
    assert_same_retained_retry(sensor, value)
    assert len(seen) == 1 and seen[0] is s.last_unix_registration
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])


def test_original_registration_Gap_cannot_be_reopened_by_later_fixed_decoder(sensor, monkeypatch):
    s = start(sensor)
    original = m.unix_registration.decode

    def rejected(*a, **kw):
        raise ValueError("TEST registration interpretation")

    monkeypatch.setattr(m.unix_registration, "decode", rejected)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(m.unix_registration, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=tuple(bytes.fromhex(f) for f in entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).registrations
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert before == sensor[1] and entry == s.recorder._entry(s.MODE)


@pytest.mark.parametrize("failure", ["CAS", "revoked", "fork"])
def test_registration_existing_current_CAS_and_fork_boundaries(sensor, monkeypatch, failure):
    tests = {
        "CAS": prior.test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
        "revoked": prior.test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
        "fork": prior.test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    }
    if failure == "revoked":
        tests[failure](sensor, monkeypatch)
    else:
        tests[failure](sensor)


@pytest.mark.parametrize("phase", ["GSPDiagnosticRead", "GSPDiagnosticRaw"])
@pytest.mark.parametrize("committed", [False, True])
def test_registration_ambiguous_commit_same_Raw_no_rearm_or_resample(
    sensor, monkeypatch, phase, committed
):
    prior.test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples(
        sensor, monkeypatch, phase, committed
    )
