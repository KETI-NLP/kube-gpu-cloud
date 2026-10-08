"""Real signed journals/outbox/locks/PG/mTLS; PID1/kernel/GPU ports are TEST.

TEST prior kernel template is signed locally, not installed pilot provenance.
No actual deadline/fence/physical return or settlement authority is accepted.
"""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_gpu_allocation_close as fixtures
import test_runtime_gpu_slice as managed
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_device_install as device
from gpu_platform_agent.release_outbox import ReleaseOutbox
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineGate
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_gpu_deadline_fact import (
    GPUDeadlineFactError,
    OriginalGPUDeadlineFactIssuer,
)
from gpu_platform_agent.runtime_gpu_deadline_kernel import (
    GPUAnchorSnapshot,
    GPUDeadlineKernelCustody,
)
from gpu_platform_agent.runtime_release_source import RuntimeReleaseSource
from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence import runtime_gpu_deadline_fact as contract
from gpu_platform_evidence.runtime_gpu_deadline_kernel import ANCHOR_PROFILE
from test_release_outbox import Remote
from test_runtime_allocation_source import record
from test_runtime_allocation_source_install import current as registered_response
from test_user_serving_metering import metered_user  # noqa: F401


@pytest.fixture
def target(tmp_path, request):
    value = fixtures.target.__wrapped__(tmp_path)
    if request.node.name == "test_existing_real_API_and_fresh_PG_accept_raw_ACK_but_not_settlement":
        group = request.getfixturevalue("metered_user")["group"]
        value = replace(
            value,
            group_id=str(group["id"]),
            binding=value.binding.model_copy(update={"attempt_id": group["attempt_id"]}),
        )
    return value


elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = managed.inputs
prepared = managed.prepared
setup = fixtures.setup
ended = fixtures.ended
certificates = fixtures.certificates


def seed_TEST_original_kernel(journal, node):
    """Fresh TEST signed prior template only; never modify retained pilot raw."""
    state = journal.state()
    plan = node.handler.installer.plan
    anchor = ShimIdentity(
        100,
        1,
        123,
        plan.target.boot_id,
        0,
        0,
        plan.anchor_sha256,
        plan.anchor_group,
        ((1, 2), (3, 4), (5, 6)),
    )
    with device.opened(node.device.path, directory=True) as fd:
        group = node.device._group(fd)
    original = GPUAnchorSnapshot(
        plan.sha256,
        plan.target.sha256,
        state["operations"]["deadline-anchor"]["invocations"]["anchor"],
        anchor,
        CgroupIdentity(group["device"], group["inode"], 0, 0, group["mode"]),
    )
    kernel = original.with_timer(state["operations"]["deadline-timer"]["invocations"]["timer"])
    bodies = []
    for row in journal.bundle()["records"]:
        body = deepcopy(row["body"])
        payload = body["payload"]
        op = payload.get("operation") if type(payload) is dict else None
        if body["kind"] == "Dispatch" and op in {"deadline-anchor", "deadline-timer"}:
            payload["kernel_identity_profile"] = ANCHOR_PROFILE
        bodies.append(body)
        if body["kind"] == "Observation" and op in {"deadline-anchor", "deadline-timer"}:
            value = original.record() if op == "deadline-anchor" else kernel.record()
            bodies.append(
                body
                | {
                    "kind": "GPUDeadlineAnchor" if op == "deadline-anchor" else "GPUDeadlineKernel",
                    "operation_id": dispatch.anchor_record_id(journal.binding, value)
                    if op == "deadline-anchor"
                    else dispatch.kernel_record_id(journal.binding, value),
                    "payload": value,
                }
            )
    previous, rows = "0" * 64, []
    for seq, body in enumerate(bodies, 1):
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
    assert journal.state()["deadline_kernel"] == kernel.record()
    return kernel


@pytest.fixture
def installed(ended, tmp_path, monkeypatch):
    setup, _ = ended
    prepared, node, issuer, *_ = setup
    authority = node.handler.authority
    kernel = seed_TEST_original_kernel(authority.journal, node)
    issuer.close_allocation()
    key, pub = generate()
    registered = deepcopy(prepared[2].registered)
    r = registered["registration"]
    r.update(
        source_id=str(uuid4()),
        epoch=str(uuid4()),
        public_key=pub,
        principal="TEST-independent-deadline-" + uuid4().hex,
        capabilities=["independent_deadline"],
        profile="independent-deadline-v1",
    )
    box = ReleaseOutbox(tmp_path / "release", registered, key)
    box.close()
    declared = record(tmp_path / "release", registered, key, str(uuid4()), tmp_path)
    declared["profile"] = "gpu-platform-runtime-release-source/v1"
    del declared["session_id"], declared["max_age_us"]
    source = RuntimeReleaseSource(declared, threadsafe=True)
    remote = Remote(registered)
    source.remote.get_registration = lambda: registered_response(registered)
    for name in ("list_sessions", "get_session", "get_receipt", "append_fact"):
        monkeypatch.setattr(source.remote, name, getattr(remote, name))
    scans = []
    manager = object.__new__(PrivateSystemdManager)
    manager.policy = SimpleNamespace(
        original=replace(kernel.anchor, pid=1, parent_pid=0, cgroup="/init.scope")
    )
    manager.owner_pid = os.getpid()
    manager.lock = threading.RLock()
    manager._current = lambda: scans.append("TEST manager current")
    reader = node.device.reader
    run = reader.run
    monkeypatch.setattr(
        PrivateSystemdManager, "__call__", lambda _self, *args, **kw: run(*args, **kw)
    )
    reader.run, reader.boot = manager, manager._boot
    held = object.__new__(GPUDeadlineKernelCustody)
    held.owner_pid = os.getpid()
    held.reader = reader
    held.original = kernel
    held.inspect = lambda target: (
        kernel if target.sha256 == node.target_sha256 else pytest.fail("wrong target")
    )
    held.close = lambda: None
    authority.gpu_deadline_kernel_custody = held
    authority.native_deadline_gate = RuntimeDeadlineGate(
        reader,
        service_invocation=kernel.service_invocation,
        timer_invocation=kernel.timer_invocation,
        clock=node.handler.clock,
        kernel_custody=held,
    )
    current = object.__new__(InstalledGPUCurrent)
    current.manager = manager
    current.installation = SimpleNamespace(controller=SimpleNamespace(cgroup="/TEST-creator"))
    current.check_binding = lambda: scans.append("TEST current binding")
    current.os_reader = lambda _plan: reader
    descriptor = {"TEST_ONLY_original_installation": True, "target_sha256": node.target_sha256}
    current.descriptor = lambda *_: descriptor
    current.close = lambda: None
    authority.gpu_installation_reader = authority.gpu_installation_reader_pin = current
    actual = bootstrap.receipt(str(authority.journal.directory), setup[-1])
    monkeypatch.setattr(
        bootstrap,
        "receipt",
        lambda *_: actual | {"gpu_native_installation": descriptor, "gpu_managed": True},
    )
    fact = OriginalGPUDeadlineFactIssuer(
        node, source, session_id=str(uuid4()), bootstrap_sha256=setup[-1]
    )
    try:
        yield setup, source, fact, scans, remote, current, held, manager, declared
    finally:
        source.close()


def test_original_armed_deadline_fact_is_exact_closed_raw_not_physical_return(installed, h):
    setup, source, issuer, scans, remote, *_ = installed
    before = len(setup[5])
    claims = dict(setup[3].gpu_claims)
    result = issuer.observe()
    rows = issuer._rows()
    assert result["retained"] == result["journaled"] == 1 and result["acknowledged"] == 0
    assert (
        rows[0]["fact"]["allocation"]
        == setup[1].handler.authority.journal.state()["gpu_allocation_close"]["snapshot"][
            "allocation"
        ]
    )
    assert rows[0]["fact"]["capability"] == "independent_deadline" and scans
    assert issuer.observe() == result and len(issuer._rows()) == 1
    assert all(
        result[k] is False
        for k in (
            "execution_enabled",
            "accounting_eligible",
            "release_verified",
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert issuer.flush()["acknowledged"] == 1 and len(remote.values) == 1
    assert len(setup[5]) == before and setup[3].gpu_claims == claims
    from conftest import query

    assert query(h, "SELECT count(*) AS n FROM control.ledger")[0]["n"] == 0
    assert query(h, "SELECT count(*) AS n FROM control.usage_intervals")[0]["n"] == 0


def test_32_racing_observations_one_fact_at_same_clock_and_fork_denied(installed):
    _, _, issuer, *_ = installed
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: issuer.observe(), range(32)))
    assert all(r["retained"] == 1 for r in results)
    pid = os.fork()
    if pid == 0:
        try:
            issuer.observe()
        except GPUDeadlineFactError:
            os._exit(91)
        os._exit(92)
    assert os.waitpid(pid, 0)[1] == 91 << 8


@pytest.mark.parametrize("where", ["journal", "outbox"])
@pytest.mark.parametrize("committed", [False, True])
def test_response_loss_recovery_preserves_original_fact_without_new_OS_sample(
    installed, where, committed
):
    setup, source, issuer, scans, *_ = installed
    obj = issuer.authority.journal if where == "journal" else source.box
    append = obj.append

    def lose(*args, **kw):
        if committed:
            append(*args, **kw)
        raise OSError("TEST private response loss")

    obj.append = lose
    try:
        with pytest.raises(GPUDeadlineFactError):
            issuer.observe()
    finally:
        obj.append = append
    count = scans.count("TEST manager current")
    setup[0][5][0] += timedelta(seconds=1000)
    result = issuer.recover()
    expected = 0 if where == "journal" and not committed else 1
    assert result["retained"] == expected and scans.count("TEST manager current") == count
    assert issuer.recover() == result


@pytest.mark.parametrize(
    "change",
    [
        "generic",
        "kernel",
        "manager",
        "reader",
        "readback",
        "boot",
        "permission",
        "ownership",
        "registration",
        "source",
        "claim",
        "issuer",
    ],
)
def test_no_default_positive_or_lost_currentness_can_issue(installed, change):
    setup, source, issuer, scans, remote, current, held, manager, _ = installed
    if change == "generic":
        issuer.authority.gpu_installation_reader_pin = SimpleNamespace(close=lambda: None)
    elif change == "kernel":
        issuer.authority.gpu_deadline_kernel_custody = None
    elif change == "manager":
        current.manager = SimpleNamespace()
    elif change == "reader":
        held.reader = SimpleNamespace()
    elif change == "readback":
        issuer.node.device.reader.inspect = lambda *_a, **_kw: {}
    elif change == "boot":
        manager.policy.original = replace(manager.policy.original, boot_id=str(uuid4()))
    elif change in {"permission", "ownership"}:
        setup[0][7][3][0] = replace(setup[0][7][3][0], **{change + "_current": False})
    elif change == "registration":
        source.remote.get_registration = lambda: {"current_registration": False}
    elif change == "source":
        source._value["registration_sha256"] = "f" * 64
    elif change == "claim":
        setup[3].gpu_claims.clear()
    else:
        issuer.authority.gpu_deadline_fact_issuer = None
    with pytest.raises(GPUDeadlineFactError, match="^RuntimeGPUDeadlineFactRejected$"):
        issuer.observe()
    assert source.box.status()["retained"] == 0 and issuer._rows() == []


def test_no_new_launch_window_required_for_owned_deadline_fact(installed):
    setup, _, issuer, *_ = installed
    setup[0][5][0] = issuer.target.start_before + timedelta(microseconds=1)
    assert setup[0][5][0] < issuer.target.binding.deadline
    assert issuer.observe()["retained"] == 1


def test_expired_deadline_is_not_a_positive_fallback_but_retained_raw_replays(installed):
    setup, _, issuer, scans, *_ = installed
    issuer.observe()
    original = deepcopy(issuer._rows())
    setup[0][5][0] = issuer.target.binding.deadline
    with pytest.raises(GPUDeadlineFactError):
        issuer.observe()
    assert issuer._rows() == original and issuer.recover()["retained"] == 1


@pytest.mark.parametrize(
    "field", ["source_id", "principal", "public_key", "authority_binding", "scope", "devices"]
)
def test_source_independence_and_original_binding_are_strict(installed, field):
    _, _, issuer, *_ = installed
    row = deepcopy(issuer.policy)
    r = row["registered"]["registration"]
    a = issuer.authority.journal.state()["gpu_allocation_open"]["registered"]["registration"]
    r[field] = (
        deepcopy(a[field])
        if field in {"source_id", "principal", "public_key"}
        else ("f" * 64 if field == "authority_binding" else {} if field == "scope" else [])
    )
    with pytest.raises((ValueError, TypeError, KeyError)):
        contract.source_policy(
            row,
            issuer.authority.journal.binding,
            issuer.authority.journal.state()["gpu_allocation_open"],
        )


@pytest.mark.parametrize(
    "change", ["kernel", "source", "allocation", "time", "deadline", "flags", "readback", "extra"]
)
def test_signed_contract_rejects_changed_proof_and_authority_escalation(installed, change):
    _, _, issuer, *_ = installed
    issuer.observe()
    row = deepcopy(issuer._rows()[0])
    state = issuer.authority.journal.state()
    if change == "kernel":
        row["kernel_sha256"] = "f" * 64
    elif change == "source":
        row["source"]["registered"]["registration"]["principal"] = state["gpu_allocation_open"][
            "registered"
        ]["registration"]["principal"]
    elif change == "allocation":
        row["fact"]["allocation"]["rank"] += 1
    elif change == "time":
        row["fact"]["observed_at"] = issuer.target.binding.deadline.isoformat()
    elif change == "deadline":
        row["fact"]["evidence"]["deadline_at"] = row["fact"]["observed_at"]
    elif change == "flags":
        row["fact"]["release_verified"] = True
    elif change == "readback":
        row["readback"]["production_OS_timer_metadata_current"] = False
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


def test_refresh_after_new_native_read_and_post_IO_revocation_do_not_reuse_boolean(installed):
    setup, source, issuer, scans, *_ = installed
    issuer.observe()
    before = len(scans)
    setup[0][5][0] += timedelta(seconds=1)
    assert issuer.observe()["retained"] == 2 and len(scans) > before
    current = source.remote.get_registration

    def revoke():
        result = current()
        setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
        return result

    source.remote.get_registration = revoke
    setup[0][5][0] += timedelta(seconds=1)
    with pytest.raises(GPUDeadlineFactError):
        issuer.observe()
    assert len(issuer._rows()) == 2


def test_explicit_mtls_deadline_operation_and_closed_request_fields(installed, certificates):
    setup, _, issuer, *_ = installed
    from test_runtime_control_transport import endpoint

    node = setup[1]
    request = {
        "operation": "release-deadline",
        "target_sha256": node.target_sha256,
        "custody_sha256": node.custody_sha256,
    }
    with endpoint(node, certificates) as (client, _, calls, _):
        result = client.dispatch(request)
        assert result["retained"] == 1 and result["native_invoked"] is False
        assert client.dispatch(request | {"operation": "release-deadline-recover"})["retained"] == 1
        assert calls[-1][-1] == "release-deadline-recover"
    from gpu_platform_agent.runtime_gpu_node import GPUNodeError

    with pytest.raises(GPUNodeError):
        node.dispatch(
            {
                "operation": "release-deadline",
                "target_sha256": issuer.target.sha256,
                "custody_sha256": node.custody_sha256,
                "raw": {},
            }
        )


def test_existing_real_API_and_fresh_PG_accept_raw_ACK_but_not_settlement(installed, h):
    from conftest import query
    from gpu_platform_agent.authority_relay import AuthorityRemote
    from test_release_authority import register
    from test_runtime_allocation_head_api import APITransport

    setup, source, issuer, *_ = installed
    before = {
        table: query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"]
        for table in ("ledger", "usage_intervals")
    }
    register(h, source.box.registered, token=source.remote.token)
    for name in ("get_registration", "list_sessions", "get_session", "get_receipt", "append_fact"):
        setattr(source.remote, name, getattr(AuthorityRemote, name).__get__(source.remote))
    source.remote.http = APITransport(h.client)
    assert issuer.observe()["retained"] == 1
    raw = deepcopy(issuer._rows()[0]["fact"])
    assert issuer.flush()["acknowledged"] == 1
    assert source.remote.get_receipt(raw["session_id"], 1)["decision"] == "Accepted"
    assert {
        table: query(h, f"SELECT count(*) AS n FROM control.{table}")[0]["n"] for table in before
    } == before
    with h.db.uow() as u:
        u.release_authority.revoke(source.box.registered["registration"]["source_id"], 1)
        u.commit()
    setup[0][5][0] += timedelta(seconds=1)
    with pytest.raises(GPUDeadlineFactError):
        issuer.observe()
    assert issuer._rows()[0]["fact"] == raw and len(issuer._rows()) == 1
    with pytest.raises(GPUDeadlineFactError):
        issuer.flush()


def test_native_read_permission_race_cannot_commit_positive(installed):
    setup, _, issuer, *_ = installed
    reader = issuer.node.device.reader
    inspect = reader.inspect

    def lose_permission(*args, **kwargs):
        result = inspect(*args, **kwargs)
        setup[0][7][3][0] = replace(setup[0][7][3][0], permission_current=False)
        return result

    reader.inspect = lose_permission
    with pytest.raises(GPUDeadlineFactError):
        issuer.observe()
    assert issuer._rows() == []


def test_same_creator_source_reopen_recovers_only_committed_raw(installed):
    _, source, issuer, scans, _, _, _, _, declared = installed
    append = source.box.append
    source.box.append = lambda *_: (_ for _ in ()).throw(OSError("TEST response loss"))
    try:
        with pytest.raises(GPUDeadlineFactError):
            issuer.observe()
    finally:
        source.box.append = append
    raw = deepcopy(issuer._rows()[0])
    source.close()
    reopened = RuntimeReleaseSource(declared, threadsafe=True)
    try:
        issuer.authority.gpu_deadline_fact_issuer = None
        new = OriginalGPUDeadlineFactIssuer(
            issuer.node,
            reopened,
            session_id=issuer.policy["session_id"],
            bootstrap_sha256=issuer.policy["bootstrap_sha256"],
        )
        before = scans.count("TEST manager current")
        assert new.recover()["retained"] == 1 and new._rows() == [raw]
        assert scans.count("TEST manager current") == before
    finally:
        reopened.close()
