"""Original signed S1/locks/CLI; BPF/driver/central positive ports TEST only."""

import json

import pytest
import test_runtime_target_capture_recovery as f
from gpu_platform_agent import runtime_target_capture_recovery as m
from gpu_platform_evidence import canonical

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
prepared = f.prepared
setup = f.setup
pin_setup = f.pin_setup
original = f.original


def stopped(s):
    s.capture.authority.gpu_allocation_issuer.allocate()
    terminal = s.capture.retain(close=True)
    assert terminal["capture_closed"] is True
    f.release(s)
    return s.value | {"profile": m.RETIRE_PROFILE}


def reader(s, value):
    return m.RuntimeTargetCaptureRecovery(value, remote=s.remote)


def test_signed_terminal_current_delete_only_removes_pins_keeps_S1_and_unknown(original):
    s = original
    value = stopped(s)
    path = s.capture.authority.journal.directory / "boundary.sqlite3"
    before = path.read_bytes()
    claims = dict(s.setup[3].gpu_claims)
    r = reader(s, value)
    try:
        with pytest.raises(m.CaptureRecoveryError):
            r.sample()  # A planned terminal cannot be resampled.
        s.flags["queries"].clear()
        result = r.retire()
        assert result["planned_observation_stop"] and len(result["removed_roles"]) == 26
        assert result["planned_stop_sha256"]
        assert result["physical_release_verified"] is result["settlement_authorized"] is False
        assert not result["continuity_verified"] and not result["all_target_GPU_resources_proven"]
        assert all(q["operation"] == "delete" and q["phase"] == "Owned" for q in s.flags["queries"])
        with pytest.raises(m.CaptureRecoveryError):
            r.retire()
    finally:
        r.close()
    assert not list(s.p.directory.iterdir())
    assert path.read_bytes() == before and s.setup[3].gpu_claims == claims
    with pytest.raises(m.CaptureRecoveryError):
        reader(s, value)  # No absent-path adoption or replacement capture.


def test_active_capture_retirement_profile_rejected_before_credential_or_IO(original, monkeypatch):
    s = original
    f.release(s)
    value = s.value | {"profile": m.RETIRE_PROFILE}
    n = len(s.p.state["opened"])
    monkeypatch.setattr(m, "read_token", lambda *_: pytest.fail("not a signed terminal"))
    with pytest.raises(m.CaptureRecoveryError):
        m.RuntimeTargetCaptureRecovery(value)
    assert not s.flags["queries"] and len(s.p.state["opened"]) == n


def test_read_profile_cannot_invoke_destructive_method(original):
    s = original
    f.release(s)
    r = reader(s, s.value)
    before = sorted(p.name for p in s.p.directory.iterdir())
    try:
        with pytest.raises(m.CaptureRecoveryError):
            r.retire()
    finally:
        r.close()
    assert sorted(p.name for p in s.p.directory.iterdir()) == before


def test_delete_revoked_after_rename_retains_quarantine_no_success_retry_or_S1_change(original):
    s = original
    value = stopped(s)
    r = reader(s, value)
    path = s.capture.authority.journal.directory / "boundary.sqlite3"
    before = path.read_bytes()

    def revoke():
        if any(p.name.startswith("retired_") for p in s.p.directory.iterdir()):
            s.flags["fault"] = "denied"

    s.flags["mutation"] = revoke
    try:
        with pytest.raises(m.CaptureRecoveryError):
            r.retire()
        names = sorted(p.name for p in s.p.directory.iterdir())
        assert len(names) == 26 and sum(n.startswith("retired_") for n in names) == 1
        s.flags["fault"] = None
        s.flags["mutation"] = lambda: None
        with pytest.raises(m.CaptureRecoveryError):
            r.retire()
        assert sorted(p.name for p in s.p.directory.iterdir()) == names
    finally:
        r.close()
    assert path.read_bytes() == before


def test_official_retirement_CLI_does_not_print_success_before_candidate_cleanup(
    original,
    monkeypatch,
    tmp_path,
    capsys,
):
    s = original
    value = stopped(s)
    r = reader(s, value)
    path = tmp_path / "retire.json"
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    monkeypatch.setattr(m, "RuntimeTargetCaptureRecovery", lambda _: r)
    assert m.main(["--input", str(path)]) == 0
    output = capsys.readouterr()
    assert not output.err and r.closed
    assert json.loads(output.out)["profile"] == m.RETIRE_PROFILE
    assert "TEST-secret" not in output.out
