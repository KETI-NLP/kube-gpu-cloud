"""Same original LOCAL S1/actor/Raw; TEST native copies, no GPU authority."""

# ruff: noqa: F401,F811
import pytest
from gpu_platform_agent import rm_history_actor_port as actor
from gpu_platform_agent import runtime_rm_history_capture as m
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.runtime_gsp_raw import GSPRawRejected
from gpu_platform_evidence.runtime_target_driver import V2
from test_joint_history_transport import coverage
from test_page_guard_s1 import sensor as page_sensor
from test_rm_policy_copy_decode import material
from test_runtime_gsp_raw import (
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
from test_runtime_rm_history_capture import start
from test_task_page_s1 import (
    test_commit_uncertainty_never_reinstalls_rearms_reseals_or_resamples,
    test_complete_Raw_and_both_tables_before_diagnosis_same_retry_no_new_user_view,
    test_parent_fork_guard_before_inherited_owner_locks_and_actor_mailbox,
    test_revocation_after_read_keeps_original_Raw_ScopeLost_and_owned_cleanup,
    test_stale_CAS_cannot_consume_Read_seal_or_close_live_history,
    test_task_identity_is_not_native_invocation_or_full_user_authority,
    test_unobserved_task_Raw_stays_same_original_Gap_not_a_new_genesis,
)

pytestmark = pytest.mark.parametrize("installed", [False, V2], indirect=True)


@pytest.fixture
def sensor(installed, monkeypatch):
    _, events, control, capture = page_sensor.__wrapped__(installed, monkeypatch)
    base = actor._PageGuardS1Capture
    mode = m.contract.POLICY_COPY_MODE

    class Trace(base):
        def __init__(self, current, scope):
            super().__init__(current, scope)
            self.baseline_coverage = coverage(mode)

        def seal(self):
            super().seal()
            self.raw = material(self.scope)
            if control["fault"] == "bad-task":
                fs = list(self.raw["frames"])
                fs[8] = fs[8][:4] + (1281 << 12 | 27).to_bytes(4, "little") + fs[8][8:]
                self.raw = dict(self.raw, frames=tuple(fs))

        def sample(self):
            raw, _ = super().sample()
            return raw, coverage(mode)

        def final_links(self):
            self.call("links", False)
            return coverage(mode)

    monkeypatch.setattr(m, "_CopyPolicyCapture", Trace)
    monkeypatch.setattr(actor, "_CopyPolicyCapture", Trace)
    s = m.OriginalRMHistoryCapture(capture, profile=m.POLICY_COPY_PROFILE)
    capture.rm_history = capture.rm_history_pin = s
    append = capture.authority.journal.append

    def committed(kind, *args):
        value = append(kind, *args)
        control["entry"] = s.recorder._entry(s.MODE)
        return value

    monkeypatch.setattr(capture.authority.journal, "append", committed)
    return s, events, control, capture


def test_fixed_decoder_cannot_reopen_original_closed_S1_Gap(sensor, monkeypatch):
    s = start(sensor)
    original = m.policy_copy.decode

    def rejected(*a, **kw):
        raise DiagnosticError("TEST old policy interpretation")

    monkeypatch.setattr(m.policy_copy, "decode", rejected)
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    entry = s.recorder._entry(s.MODE)
    assert entry["end"]["reason"] == "Gap" and entry["cleanup"]["resources_closed"]
    monkeypatch.setattr(m.policy_copy, "decode", original)
    assert original(
        dict(
            mode=s.MODE,
            frames=tuple(bytes.fromhex(f) for f in entry["raw"]["frames"]),
            status=entry["raw"]["status"],
        ),
        s.scope,
        current=lambda: s.scope,
    ).policies
    before = list(sensor[1])
    with pytest.raises(GSPRawRejected):
        s.retain(expected_head=s.recorder.journal.state()["head"])
    assert before == sensor[1] and s.recorder._entry(s.MODE) == entry


def test_committed_policy_copy_does_not_publish_user_view_or_authority(sensor):
    s = start(sensor)
    s.retain(expected_head=s.recorder.journal.state()["head"])
    assert s.last_policy_copy.policies and s.last_task_pages is s.last_policy_copy.original
    assert s.last_user_task_view is None and not s.last_policy_copy.physical_authority
    s.close(reason="Planned", expected_head=s.recorder.journal.state()["head"])
