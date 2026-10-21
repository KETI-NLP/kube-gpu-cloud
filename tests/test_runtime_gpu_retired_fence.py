"""Retired original fence integration; PID1/BPF/end ports are TEST, not pilot.

Fresh TEST journals only. Never rewrite a retained product or pilot journal.
"""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_gpu_fence_fact as live
from gpu_platform_agent.runtime_gpu_fence_fact import GPUFenceFactError
from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_allocation as allocation
from gpu_platform_evidence import runtime_gpu_fence_fact as contract

target = live.target
elf = live.elf
native_setup = live.native_setup
native_os = live.native_os
head = live.head
handler_setup = live.handler_setup
gpu_setup = live.gpu_setup
image_native = live.image_native
inputs = live.inputs
prepared = live.prepared
setup = live.setup
ended = live.ended
certificates = live.certificates
deadline_installed = live.deadline_installed
installed = live.installed


@pytest.fixture(params=["Empty", "Retired"])
def retired(installed, request, monkeypatch):
    setup, source, issuer, samples, remote, controls, declared, deadline = installed
    journal = issuer.authority.journal
    state = journal.state()
    kernel = state["deadline_kernel"]
    closed = deepcopy(state["gpu_allocation_close"])
    closed["profile"] = allocation.RETIRED_PROFILE
    proof = closed["proof"]
    proof.update(
        anchor_sha256=digest(kernel),
        original_anchor=deepcopy(kernel),
        anchor_exit=dict(
            profile="original-pidfd-exit/v1",
            original_sha256=digest(
                {"profile": "runtime-cri-shim-incarnation/v1", **kernel["anchor"]}
            ),
            device=1,
            inode=2,
            mode=0o600,
            exited=True,
        ),
        member_end=dict(state=request.param, identity=deepcopy(kernel["cgroup"])),
    )
    if request.param == "Retired":
        proof["deny_program"] = None
    # The old fixture seeds a live Close. Re-sign a fresh TEST retired prefix;
    # no product mutation or positive native end is claimed by this fixture.
    previous, rows = "0" * 64, []
    for seq, record in enumerate(journal.bundle()["records"], 1):
        body = deepcopy(record["body"])
        if body["kind"] == "GPUAllocationClose":
            body["payload"] = closed
            body["operation_id"] = allocation.close_record_id(journal.binding, closed)
        body.update(sequence=seq, previous_hash=previous, payload_sha256=digest(body["payload"]))
        signed = dispatch.signed(journal.key, dispatch.JOURNAL, body)
        rows.append((seq, canonical(signed).decode()))
        previous = digest(signed)
    with journal.db:
        journal.db.execute("DROP TRIGGER records_no_delete")
        journal.db.execute("DELETE FROM records")
        journal.db.executemany("INSERT INTO records VALUES (?,?)", rows)
        journal.db.execute(
            "CREATE TRIGGER records_no_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END"
        )
    assert journal.state()["gpu_allocation_close"] == closed

    def TEST_retired_end(self, node):
        assert self is issuer.issuer.custody and node is issuer.node
        samples.append("TEST original positive pidfd/cgroup/root/end census")
        if controls["fault"]:
            raise OSError("TEST original end unreadable")
        return deepcopy(proof)

    def dead_anchor(*_a, **_kw):
        pytest.fail("Retired path must not demand a live anchor or armed timer")

    monkeypatch.setattr(OriginalGPUKernelCustody, "inspect_retired_end", TEST_retired_end)
    monkeypatch.setattr(issuer.authority.gpu_deadline_kernel_custody, "inspect", dead_anchor)
    monkeypatch.setattr(issuer.node.device.reader, "inspect", dead_anchor)
    return installed, proof


def test_original_retired_fence_without_inventing_live_timer_or_physical_return(retired, h):
    from conftest import query

    installed, proof = retired
    setup, source, issuer, samples, remote, *_ = installed
    before = {
        t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"]
        for t in ("ledger", "usage_intervals")
    }
    claims, effects = dict(setup[3].gpu_claims), len(setup[5])
    result = issuer.observe()
    row = issuer._rows()[0]
    assert row["readback"] is None and row["fence"] == proof
    assert samples and result["retained"] == 1
    assert issuer.flush()["acknowledged"] == 1 and len(remote.values) == 1
    assert setup[3].gpu_claims == claims and len(setup[5]) == effects
    assert before == {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in before}
    assert row["fact"]["evidence"]["effective_until"] == issuer.target.binding.deadline.isoformat()
    assert all(
        row["fact"][k] is False
        for k in (
            "accounting_eligible",
            "release_verified",
            "settlement_authorized",
            "execution_enabled",
        )
    )
    assert not result["physical_release_verified"] and not issuer.issuer.current()


@pytest.mark.parametrize(
    "fault", ["claim", "current", "manager", "permission", "ownership", "end", "callback"]
)
def test_retired_fence_never_uses_cached_or_caller_positive(retired, fault, monkeypatch):
    installed, _ = retired
    setup, source, issuer, _, _, controls, *_ = installed
    if fault == "claim":
        setup[3].gpu_claims.clear()
    elif fault == "current":
        issuer.authority.gpu_installation_reader = None
    elif fault == "manager":
        issuer.authority.gpu_installation_reader_pin.manager = None
    elif fault in {"permission", "ownership"}:
        setup[0][7][3][0] = replace(setup[0][7][3][0], **{fault + "_current": False})
    elif fault == "end":
        controls["fault"] = True
    else:
        monkeypatch.setattr(issuer.issuer.custody, "inspect_retired_end", lambda *_: {})
    with pytest.raises(GPUFenceFactError):
        issuer.observe()
    assert issuer._rows() == [] and source.box.status()["retained"] == 0


@pytest.mark.parametrize(
    "fault",
    [
        "exit",
        "identity",
        "kernel",
        "boundary",
        "deny",
        "state",
        "readback",
        "legacy",
        "until",
        "flags",
    ],
)
def test_retired_signed_bytes_cannot_replace_original_end_or_escalate(retired, fault):
    installed, _ = retired
    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    proof = row["fence"]
    state = issuer.authority.journal.state()
    if fault == "exit":
        proof["anchor_exit"]["exited"] = False
    elif fault == "identity":
        proof["member_end"]["identity"]["inode"] += 1
    elif fault == "kernel":
        proof["original_anchor"]["anchor"]["start_ticks"] += 1
    elif fault == "boundary":
        proof["boundary"]["program"]["program_id"] += 1
    elif fault == "deny":
        proof["deny_program"] = {} if proof["deny_program"] is None else None
    elif fault == "state":
        proof["member_end"]["state"] = "Missing"
    elif fault == "readback":
        row["readback"] = {"production_OS_timer_metadata_current": True}
    elif fault == "legacy":
        row["profile"] = "runtime-gpu-launch-fence-fact/v1"
    elif fault == "until":
        row["fact"]["evidence"]["effective_until"] = row["fact"]["allocation"]["started_at"]
    else:
        row["fact"]["settlement_authorized"] = True
    with pytest.raises((ValueError, KeyError, TypeError)):
        contract.validate(
            row,
            issuer.authority.journal.binding,
            state["operations"],
            state["gpu_allocation_open"],
            state["gpu_allocation_close"],
            state["deadline_kernel"],
            None,
        )


def test_retired_fence_races_reopen_loss_and_current_revocation(retired, monkeypatch):
    installed, _ = retired
    setup, source, issuer, samples, _, _, declared, _ = installed
    append = source.box.append
    fired = []

    def loss(raw):
        if not fired:
            fired.append(True)
            raise OSError("TEST outbox precommit response loss")
        return append(raw)

    monkeypatch.setattr(source.box, "append", loss)
    with pytest.raises(GPUFenceFactError):
        issuer.observe()
    assert len(issuer._rows()) == 1 and source.box.status()["retained"] == 0
    count = len(samples)
    setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(r["retained"] == 1 for r in pool.map(lambda _: issuer.recover(), range(16)))
    source.close()
    reopened = live.RuntimeReleaseSource(declared, threadsafe=True)
    try:
        issuer.authority.gpu_fence_fact_issuer = None
        replacement = live.OriginalGPULaunchFenceFactIssuer(
            issuer.node,
            reopened,
            session_id=issuer.policy["session_id"],
            bootstrap_sha256=issuer.policy["bootstrap_sha256"],
        )
        assert replacement.recover()["retained"] == 1 and len(samples) == count
        setup[0][5][0] += timedelta(seconds=1)
        with pytest.raises(GPUFenceFactError):
            replacement.observe()
    finally:
        reopened.close()


def test_retired_fence_does_not_extend_original_deadline(retired):
    installed, _ = retired
    setup, source, issuer, *_ = installed
    setup[0][5][0] = issuer.target.binding.deadline
    with pytest.raises(GPUFenceFactError):
        issuer.observe()
    assert issuer._rows() == [] and source.box.status()["retained"] == 0


def test_legacy_live_fence_still_replays_with_its_original_digest(installed):
    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    row["profile"] = "runtime-gpu-launch-fence-fact/v1"
    state = issuer.authority.journal.state()
    # v1 digest is fixed, independent of the newest producer profile.
    row["fact"]["evidence"]["fence_id"] = digest(
        dict(
            scope=issuer.authority.journal.binding,
            profile=row["profile"],
            allocation_id=row["fact"]["allocation"]["allocation_id"],
            generation=row["fact"]["allocation"]["generation"],
            boundary=state["gpu_allocation_open"]["boundary"],
            deny_program=row["fence"]["deny_program"],
            anchor_sha256=row["fence"]["anchor_sha256"],
            kernel_sha256=row["kernel_sha256"],
        )
    )
    contract.validate(
        row,
        issuer.authority.journal.binding,
        state["operations"],
        state["gpu_allocation_open"],
        state["gpu_allocation_close"],
        state["deadline_kernel"],
        None,
    )
