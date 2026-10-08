"""Real local signed raw/PG/mTLS; root/PID1/GPU/BPF/census positives are TEST."""

import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_gpu_deadline_fact as fixtures
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.runtime_gpu_fence_fact import (
    GPUFenceFactError,
    OriginalGPULaunchFenceFactIssuer,
)
from gpu_platform_agent.runtime_gpu_kernel_custody import OriginalGPUKernelCustody
from gpu_platform_agent.runtime_gpu_release_fact import (
    GPUReleaseFactError,
    _OriginalGPUReleaseFactIssuer,
)
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import runtime_gpu_fence_fact as contract
from test_release_outbox import Remote
from test_runtime_allocation_source import record
from test_runtime_allocation_source_install import current as registered_response
from test_user_serving_metering import metered_user  # noqa: F401

elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared
setup = fixtures.setup
ended = fixtures.ended
certificates = fixtures.certificates
deadline_installed = fixtures.installed


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path, request)
    if request.node.name == "test_existing_API_accepts_fence_raw_not_release_and_revocation_denies":
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


@pytest.fixture
def installed(deadline_installed, tmp_path, monkeypatch):
    setup, deadline_source, deadline, *_ = deadline_installed
    key, pub = generate()
    registered = deepcopy(deadline_source.box.registered)
    registered["registration"].update(
        source_id=str(uuid4()),
        epoch=str(uuid4()),
        public_key=pub,
        principal="TEST-fence-" + uuid4().hex,
        capabilities=["launch_fence"],
        profile="launch-fence-v1",
    )
    parent = tmp_path / "fence-credentials"
    parent.mkdir(mode=0o700)
    box = ReleaseOutbox(parent / "raw", registered, key)
    box.close()
    declared = record(parent / "raw", registered, key, str(uuid4()), parent)
    declared["profile"] = "gpu-platform-runtime-release-source/v1"
    del declared["session_id"], declared["max_age_us"]
    source = RuntimeReleaseSource(declared, threadsafe=True)
    remote = Remote(registered)
    source.remote.get_registration = lambda: registered_response(registered)
    for name in ("list_sessions", "get_session", "get_receipt", "append_fact"):
        monkeypatch.setattr(source.remote, name, getattr(remote, name))
    samples = []
    controls = {"fault": None, "changing": False}
    custody = setup[2].custody
    monkeypatch.delattr(custody, "inspect_end")

    def TEST_native_end(_self, node):
        samples.append("TEST kernel/root/member census")
        if controls["fault"]:
            raise OSError("TEST census unreadable")
        assert _self is custody and node is setup[1]
        state = deadline.authority.journal.state()
        proof = deepcopy(state["gpu_allocation_close"]["proof"])
        proof["anchor_sha256"] = digest(state["deadline_kernel"])
        if controls["changing"]:
            proof["census_sha256"] = digest(("TEST safe foreign host churn", len(samples)))
            proof["tasks_examined"] += len(samples)
        return proof

    monkeypatch.setattr(OriginalGPUKernelCustody, "inspect_end", TEST_native_end)
    issuer = OriginalGPULaunchFenceFactIssuer(
        setup[1], source, session_id=str(uuid4()), bootstrap_sha256=setup[-1]
    )
    try:
        yield setup, source, issuer, samples, remote, controls, declared, deadline
    finally:
        source.close()


def test_independent_fence_live_claim_exact_raw_and_mTLS_no_physical_return(
    installed, certificates
):
    from test_runtime_control_transport import endpoint

    setup, source, issuer, samples, remote, _, _, deadline = installed
    node = setup[1]
    claims, effects = dict(setup[3].gpu_claims), len(setup[5])
    request = {
        "operation": "release-fence",
        "target_sha256": node.target_sha256,
        "custody_sha256": node.custody_sha256,
    }
    with endpoint(node, certificates) as (client, _, calls, _):
        result = client.dispatch(request)
        assert result["retained"] == 1 and result["native_invoked"] is False
        assert client.dispatch(request | {"operation": "release-fence-recover"})["retained"] == 1
        assert calls[-1][-1] == "release-fence-recover"
    raw = issuer._rows()[0]["fact"]
    assert raw["capability"] == "launch_fence" and raw["evidence"]["future_launch_fenced"] is True
    assert raw["evidence"]["fenced_at"] == raw["observed_at"]
    assert raw["evidence"]["effective_until"] == issuer.target.binding.deadline.isoformat()
    assert samples and issuer.flush()["acknowledged"] == 1 and len(remote.values) == 1
    assert issuer.observe()["retained"] == 1
    assert claims == setup[3].gpu_claims and effects == len(setup[5])
    assert all(
        result[k] is False
        for k in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
            "release_verified",
            "accounting_eligible",
            "execution_enabled",
        )
    )
    assert all(
        source.box.registered["registration"][k] != deadline.policy["registered"]["registration"][k]
        for k in ("source_id", "principal", "public_key")
    )


def test_32_races_one_fact_and_fork_cannot_enter_original_locks(installed):
    _, _, issuer, *_ = installed
    with ThreadPoolExecutor(max_workers=16) as pool:
        assert all(r["retained"] == 1 for r in pool.map(lambda _: issuer.observe(), range(32)))
    pid = os.fork()
    if pid == 0:
        try:
            issuer.observe()
        except GPUFenceFactError:
            os._exit(91)
        os._exit(92)
    assert os.waitpid(pid, 0)[1] == 91 << 8


@pytest.mark.parametrize("where", ["journal", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_response_loss_recovers_only_original_committed_raw(installed, where, committed):
    setup, source, issuer, samples, *_ = installed
    obj = issuer.authority.journal if where == "journal" else source.box
    append = obj.append

    def lose(*a, **kw):
        if committed:
            append(*a, **kw)
        raise OSError("TEST response lost")

    obj.append = lose
    try:
        with pytest.raises(GPUFenceFactError):
            issuer.observe()
    finally:
        obj.append = append
    before = len(samples)
    setup[0][5][0] += timedelta(seconds=1000)
    expected = 0 if where == "journal" and not committed else 1
    assert issuer.recover()["retained"] == expected and len(samples) == before


@pytest.mark.parametrize(
    "change",
    [
        "callback",
        "type",
        "lease",
        "claim",
        "issuer",
        "manager",
        "descriptor",
        "reader",
        "registration",
        "permission",
        "ownership",
        "census",
    ],
)
def test_no_generic_positive_or_lost_original_custody(installed, change):
    setup, source, issuer, _, _, controls, _, _ = installed
    custody = issuer.issuer.custody
    if change == "callback":
        custody.inspect_end = lambda *_: {}
    elif change == "type":
        issuer.issuer.custody = SimpleNamespace()
    elif change == "lease":
        custody.lease = SimpleNamespace()
    elif change == "claim":
        setup[3].gpu_claims.clear()
    elif change == "issuer":
        issuer.authority.gpu_fence_fact_issuer = None
    elif change == "manager":
        issuer.authority.gpu_installation_reader_pin.manager = SimpleNamespace()
    elif change == "descriptor":
        issuer.descriptor["changed"] = True
    elif change == "reader":
        issuer.node.device.reader.inspect = lambda *_a, **_kw: {}
    elif change == "registration":
        source.remote.get_registration = lambda: {"current_registration": False}
    elif change in {"permission", "ownership"}:
        setup[0][7][3][0] = replace(setup[0][7][3][0], **{change + "_current": False})
    else:
        controls["fault"] = True
    with pytest.raises(GPUFenceFactError, match="^RuntimeGPUFenceFactRejected$"):
        issuer.observe()
    assert source.box.status()["retained"] == 0 and issuer._rows() == []


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "allocation",
        "kernel",
        "boundary",
        "deny",
        "anchor",
        "census",
        "tasks",
        "fds",
        "time",
        "flags",
        "extra",
    ],
)
def test_signed_fence_contract_rejects_drift_and_authority_escalation(installed, change):
    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    state = issuer.authority.journal.state()
    if change == "source":
        row["source"]["registered"]["registration"]["principal"] = state["gpu_allocation_open"][
            "registered"
        ]["registration"]["principal"]
    elif change == "allocation":
        row["fact"]["allocation"]["rank"] += 1
    elif change == "kernel":
        row["kernel_sha256"] = "f" * 64
    elif change == "boundary":
        row["fence"]["boundary"]["parent"]["inode"] += 1
    elif change == "deny":
        row["fence"]["deny_program"]["program_id"] += 1
    elif change == "anchor":
        row["fence"]["anchor_sha256"] = "f" * 64
    elif change == "census":
        row["fence"]["census_sha256"] = True
    elif change == "tasks":
        row["fence"]["tasks_examined"] = True
    elif change == "fds":
        row["fence"]["fds_examined"] = -1
    elif change == "time":
        row["fact"]["evidence"]["fenced_at"] = row["fact"]["allocation"]["ended_at"]
        row["fact"]["observed_at"] = issuer.target.binding.deadline.isoformat()
    elif change == "flags":
        row["fact"]["release_verified"] = True
    else:
        row["physical_return"] = True
    with pytest.raises((ValueError, TypeError, KeyError)):
        contract.validate(
            row,
            issuer.authority.journal.binding,
            state["operations"],
            state["gpu_allocation_open"],
            state["gpu_allocation_close"],
            state["deadline_kernel"],
            None,
        )


def test_safe_foreign_host_churn_uses_last_census_not_an_unnecessary_global_freeze(installed):
    setup, _, issuer, samples, _, controls, *_ = installed
    controls["changing"] = True
    issuer.observe()
    first = issuer._rows()[0]
    assert first["fence"]["census_sha256"] == digest(("TEST safe foreign host churn", len(samples)))
    setup[0][5][0] += timedelta(seconds=1)
    issuer.observe()
    second = issuer._rows()[1]
    assert second["fact"]["evidence"]["fence_id"] == first["fact"]["evidence"]["fence_id"]
    assert second["fence"]["census_sha256"] != first["fence"]["census_sha256"]


def test_permission_loss_after_native_scan_and_remote_IO_never_commits(installed):
    setup, source, issuer, *_ = installed
    current = source.remote.get_registration

    def revoke():
        result = current()
        setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
        return result

    source.remote.get_registration = revoke
    with pytest.raises(GPUFenceFactError):
        issuer.observe()
    assert issuer._rows() == []


def test_deadline_expiry_preserves_raw_without_a_fresh_fence_fallback(installed):
    setup, _, issuer, samples, *_ = installed
    issuer.observe()
    original = deepcopy(issuer._rows())
    setup[0][5][0] = issuer.target.binding.deadline
    with pytest.raises(GPUFenceFactError):
        issuer.observe()
    before = len(samples)
    assert (
        issuer.recover()["retained"] == 1 and len(samples) == before and issuer._rows() == original
    )


def test_same_creator_source_reopen_without_fresh_census(installed):
    _, source, issuer, samples, _, _, declared, _ = installed
    issuer.observe()
    original, before = deepcopy(issuer._rows()), len(samples)
    source.close()
    reopened = RuntimeReleaseSource(declared, threadsafe=True)
    try:
        issuer.authority.gpu_fence_fact_issuer = None
        new = OriginalGPULaunchFenceFactIssuer(
            issuer.node,
            reopened,
            session_id=issuer.policy["session_id"],
            bootstrap_sha256=issuer.policy["bootstrap_sha256"],
        )
        assert new.recover()["retained"] == 1 and new._rows() == original and len(samples) == before
    finally:
        reopened.close()


def test_existing_API_accepts_fence_raw_not_release_and_revocation_denies(installed, h):
    from conftest import query
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from test_release_authority import register
    from test_runtime_allocation_head_api import APITransport

    setup, source, issuer, *_ = installed
    tables = ("ledger", "usage_intervals")
    before = {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in tables}
    register(h, source.box.registered, token=source.remote.token)
    for name in ("get_registration", "list_sessions", "get_session", "get_receipt", "append_fact"):
        setattr(source.remote, name, getattr(AuthorityRemote, name).__get__(source.remote))
    source.remote.http = APITransport(h.client)
    issuer.observe()
    assert issuer.flush()["acknowledged"] == 1
    assert {t: query(h, f"SELECT count(*) AS n FROM control.{t}")[0]["n"] for t in tables} == before
    with h.db.uow() as u:
        u.release_authority.revoke(source.box.registered["registration"]["source_id"], 1)
        u.commit()
    setup[0][5][0] += timedelta(seconds=1)
    with pytest.raises(GPUFenceFactError):
        issuer.observe()
    assert len(issuer._rows()) == 1


def test_private_engine_is_not_a_generic_callback_or_capability_factory(installed):
    _, source, issuer, *_ = installed

    class CallerIssuer(_OriginalGPUReleaseFactIssuer):
        def _native(self):
            return True

    for cls in (_OriginalGPUReleaseFactIssuer, CallerIssuer):
        with pytest.raises(GPUReleaseFactError):
            cls(
                issuer.node,
                source,
                session_id=str(uuid4()),
                bootstrap_sha256=issuer.policy["bootstrap_sha256"],
            )
