"""Real private raw/journal/outbox/restart; issuer/OS/GPU authority is fixture."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_allocation_intent as fixtures
import test_user_serving_metering as metering_fixture
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.runtime_allocation_publish import (
    AllocationPublishError,
    RuntimeAllocationPublisher,
)
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_evidence import digest, generate, runtime_dispatch
from gpu_platform_evidence.node_observation import public_key

target = fixtures.target
metered_user = metering_fixture.metered_user
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs
prepared = fixtures.prepared


def value(prepared, *, previous=None):
    _, _, _, _, sid, clock, intent, _ = prepared
    return {
        "schema": "allocation-authority-snapshot-v1",
        "session_id": sid,
        "sequence": 1 if previous is None else previous["sequence"] + 1,
        "previous_hash": "0" * 64 if previous is None else digest(previous),
        "observed_at": clock[0].isoformat(),
        "allocation": (intent | {"started_at": clock[0].isoformat(), "ended_at": None})
        if previous is None
        else deepcopy(previous["allocation"]),
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }


@pytest.fixture
def published(prepared):
    bundle, factory, *_ = prepared
    node, receipt = provision.create_node(bundle, **factory)
    # Explicit TEST issuer/current-allocation evidence. It leaves source,
    # independent deadline and fence unset and grants no native launch.
    current = prepared[7][3]
    current[0] = replace(current[0], allocation_current=True)
    publisher = RuntimeAllocationPublisher(node.handler.authority, bundle.target)
    try:
        yield prepared, node, publisher, receipt
    finally:
        node.handler.authority.close()


def test_provider_raw_is_journaled_before_outbox_and_does_not_grant_launch(published):
    prepared, node, publisher, _ = published
    raw = value(prepared)
    result = node.retain_allocation(raw)
    journal = node.handler.authority.journal
    assert result["journaled"] == result["retained"] == 1 and result["acknowledged"] == 0
    body = journal.bundle()["records"][0]["body"]
    assert body["kind"] == "AllocationSnapshot" and body["payload"]["snapshot"] == raw
    assert body["operation_id"] == runtime_dispatch.allocation_record_id(journal.binding, raw)
    assert all(
        result[k] is False
        for k in [
            "execution_enabled",
            "accounting_eligible",
            "release_verified",
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        ]
    )
    assert node.flush_allocation()["acknowledged"] == 1
    node.handler.head_reader.inspect(prepared[0].target)
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")
    assert journal.state()["operations"] == {}  # No inferred device/native effect.
    assert publisher.retain(raw)["journaled"] == 1


@pytest.mark.parametrize(
    "phase,committed",
    [
        ("journal", False),
        ("journal", True),
        ("outbox", False),
        ("outbox", True),
    ],
)
def test_commit_response_loss_recovers_exact_raw_after_original_bootstrap_restore(
    published, monkeypatch, phase, committed
):
    prepared, node, publisher, receipt = published
    raw = value(prepared)
    obj = node.handler.authority.journal if phase == "journal" else publisher.box
    old = obj.append

    def failed(*args, **kwargs):
        if committed:
            old(*args, **kwargs)
        raise OSError("private credential must not escape")

    monkeypatch.setattr(obj, "append", failed)
    with pytest.raises(AllocationPublishError) as error:
        publisher.retain(raw)
    assert (
        str(error.value) == "RuntimeAllocationPublicationRejected" and error.value.__cause__ is None
    )
    monkeypatch.setattr(obj, "append", old)
    before = node.handler.authority.journal.bundle()
    node.handler.authority.close()
    factory = prepared[1]
    with bootstrap.restore(
        str(factory["journal_directory"]),
        receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
    ) as restored:
        other = RuntimeAllocationPublisher(restored.authority, restored.native.target)
        if phase == "journal" and not committed:
            assert other.recover()["retained"] == 0
            other.retain(raw)
        else:
            assert other.recover()["retained"] == 1
            assert restored.authority.journal.bundle() == before
        assert other.flush()["acknowledged"] == 1
        assert other.retain(raw)["journaled"] == 1
        assert (
            other.box.c.execute("SELECT raw FROM snapshots")
            .fetchone()[0]
            .find(raw["allocation"]["started_at"])
            >= 0
        )
        assert restored.authority.journal.state()["operations"] == {}


def test_central_accept_response_loss_lookup_not_second_post(published):
    prepared, node, publisher, _ = published
    raw = value(prepared)
    publisher.retain(raw)
    publisher.remote.lose = True
    with pytest.raises(AllocationPublishError):
        publisher.flush()
    assert publisher.box.status()["acknowledged"] == 0
    original = deepcopy(publisher.remote.receipts)
    assert publisher.flush()["acknowledged"] == 1
    assert publisher.remote.receipts == original
    assert node.handler.authority.journal.state()["sequence"] == 1


def test_prior_acked_head_does_not_hide_new_journal_raw_missing_from_outbox(published, monkeypatch):
    prepared, node, publisher, _ = published
    first = value(prepared)
    publisher.retain(first)
    publisher.flush()
    prepared[5][0] += timedelta(seconds=1)
    old = publisher.box.append

    def lost(_value):
        raise OSError("outbox commit unavailable")

    monkeypatch.setattr(publisher.box, "append", lost)
    second = value(prepared, previous=first)
    with pytest.raises(AllocationPublishError):
        publisher.retain(second)
    assert node.handler.head_reader.inspect(prepared[0].target).sequence == 1
    with node.handler.authority.lease(prepared[0].target, "create") as lease:
        from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchError

        with pytest.raises(RuntimeDispatchError):
            lease.current_launch()
    assert node.handler.authority.journal.state()["operations"] == {}
    monkeypatch.setattr(publisher.box, "append", old)
    publisher.flush()
    with node.handler.authority.lease(prepared[0].target, "create") as lease:
        current = lease.current_launch()
        assert current.source_current and not current.independent_deadline_current
        assert current.launch_fenced  # ACK still cannot produce a fence/deadline.


def test_journaled_raw_without_original_reader_cannot_use_provider_source_boolean(published):
    prepared, node, publisher, _ = published
    publisher.retain(value(prepared))
    publisher.flush()
    current = prepared[7][3]
    current[0] = replace(current[0], source_current=True)
    node.handler.authority.allocation_head_reader = None
    from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchError

    with node.handler.authority.lease(prepared[0].target, "start") as lease:
        with pytest.raises(RuntimeDispatchError):
            lease.current_launch()


def test_32_competitors_one_raw_journal_outbox_and_ack(published):
    prepared, node, publisher, _ = published
    raw = value(prepared)
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: publisher.retain(raw), range(32)))
    assert all(r["journaled"] == r["retained"] == 1 for r in results)
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda _: publisher.flush(), range(32)))
    assert sum(r["delivered"] for r in results) == 1
    assert node.handler.authority.journal.state()["sequence"] == 1


@pytest.mark.parametrize(
    "field,new",
    [
        ("permission_current", False),
        ("allocation_current", False),
        ("ownership_current", False),
        ("scope", None),
    ],
)
def test_new_raw_rechecks_current_permission_ownership_and_boot(published, field, new):
    prepared, node, publisher, _ = published
    current = prepared[7][3]
    if field == "scope":
        from uuid import uuid4

        new = replace(current[0].scope, boot_id=str(uuid4()))
    current[0] = replace(current[0], **{field: new})
    with pytest.raises(AllocationPublishError):
        publisher.retain(value(prepared))
    assert (
        node.handler.authority.journal.state()["sequence"]
        == publisher.box.status()["retained"]
        == 0
    )


def test_recovery_preserves_raw_after_expiry_and_permission_loss_without_new_observation(published):
    prepared, node, publisher, _ = published
    raw = value(prepared)
    publisher.retain(raw)
    prepared[5][0] += timedelta(hours=1)
    current = prepared[7][3]
    current[0] = replace(current[0], permission_current=False)
    assert publisher.retain(raw)["journaled"] == 1
    assert publisher.flush()["acknowledged"] == 1
    with pytest.raises(AllocationPublishError):
        publisher.retain(value(prepared, previous=raw))
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")


def test_heartbeat_keeps_original_open_time_and_journal_observation_is_not_open(published):
    prepared, node, publisher, _ = published
    first = value(prepared)
    publisher.retain(first)
    prepared[5][0] += timedelta(seconds=2)
    second = value(prepared, previous=first)
    publisher.retain(second)
    assert publisher.flush()["retained"] == 2
    assert second["allocation"] == first["allocation"]
    assert second["observed_at"] != first["observed_at"]
    node.handler.head_reader.inspect(prepared[0].target)


def test_held_allocation_heartbeat_after_start_window_and_deadline_is_not_timeout_release(
    published,
):
    prepared, node, publisher, _ = published
    first = value(prepared)
    publisher.retain(first)
    prepared[5][0] = prepared[0].target.binding.deadline + timedelta(seconds=1)
    seen = []
    permissions = node.handler.authority.current_reader
    original = permissions.original_reader

    def current(target, operation):
        seen.append(operation)
        assert operation == "state"  # Existing central Owned operation only.
        return original(target, operation)

    permissions.original_reader = current
    second = value(prepared, previous=first)
    assert publisher.retain(second)["journaled"] == 2
    assert publisher.flush()["acknowledged"] == 2
    assert second["allocation"]["started_at"] == first["allocation"]["started_at"]
    assert second["allocation"]["ended_at"] is None and seen == ["state"]
    with pytest.raises(RuntimeHandlerError):
        node.handler.invoke("create")


@pytest.mark.parametrize(
    "change",
    [
        "open",
        "end",
        "cpu",
        "device",
        "pod",
        "session",
        "gap",
        "previous",
        "observed_future",
        "observed_regress",
        "eligible",
        "extra",
    ],
)
def test_changed_raw_does_not_rewrite_original_history(published, change):
    prepared, node, publisher, _ = published
    first = value(prepared)
    publisher.retain(first)
    prepared[5][0] += timedelta(seconds=2)
    second = value(prepared, previous=first)
    if change in {"open", "end"}:
        second["allocation"]["started_at" if change == "open" else "ended_at"] = second[
            "observed_at"
        ]
    elif change == "cpu":
        second["allocation"]["cpu"] += 1
    elif change == "device":
        second["allocation"]["device_uuids"] = []
        second["allocation"]["gpu"] = 0
    elif change in {"pod", "session"}:
        from uuid import uuid4

        if change == "pod":
            second["allocation"]["pod_uid"] = str(uuid4())
        else:
            second["session_id"] = str(uuid4())
    elif change == "gap":
        second["sequence"] += 1
    elif change == "previous":
        second["previous_hash"] = "f" * 64
    elif change in {"observed_future", "observed_regress"}:
        second["observed_at"] = (
            prepared[5][0] + timedelta(seconds=10)
            if change == "observed_future"
            else prepared[5][0] - timedelta(seconds=3)
        ).isoformat()
    elif change == "eligible":
        second["accounting_eligible"] = True
    else:
        second["actual_authority"] = True
    before = node.handler.authority.journal.bundle()
    with pytest.raises(AllocationPublishError):
        publisher.retain(second)
    assert node.handler.authority.journal.bundle() == before
    assert publisher.box.status()["retained"] == 1


def test_unjournaled_outbox_tail_is_not_adopted(published):
    prepared, node, publisher, _ = published
    publisher.box.append(value(prepared))
    with pytest.raises(AllocationPublishError):
        publisher.recover()
    with pytest.raises(AllocationPublishError):
        RuntimeAllocationPublisher(node.handler.authority, prepared[0].target)
    assert node.handler.authority.journal.state()["sequence"] == 0


@pytest.mark.parametrize("change", ["key", "registration", "reader", "remote", "session", "pid"])
def test_original_source_custody_drift_rejected(published, change):
    prepared, node, publisher, _ = published
    raw = value(prepared)
    if change == "key":
        publisher.box.private_key = generate()[0]
    elif change == "registration":
        publisher.box.registered["registration"]["revision"] += 1
    elif change == "reader":
        node.handler.authority.allocation_head_reader = None
    elif change == "remote":
        publisher.reader.remote = object()
    elif change == "session":
        from uuid import uuid4

        publisher.reader.session_id = str(uuid4())
    else:
        publisher.owner_pid += 1
    with pytest.raises(AllocationPublishError):
        publisher.retain(raw)
    assert node.handler.authority.journal.state()["sequence"] == 0


def test_signed_native_replay_rejects_changed_original_allocation(published):
    prepared, node, publisher, _ = published
    first = value(prepared)
    publisher.retain(first)
    prepared[5][0] += timedelta(seconds=1)
    second = value(prepared, previous=first)
    second["allocation"]["started_at"] = second["observed_at"]
    journal = node.handler.authority.journal
    with pytest.raises(ValueError):
        journal.append(
            "AllocationSnapshot",
            runtime_dispatch.allocation_record_id(journal.binding, second),
            {
                "target_sha256": prepared[0].target.sha256,
                "registered": publisher.box.registered,
                "snapshot": second,
            },
        )
    assert journal.state()["sequence"] == 1


def test_legacy_journal_replay_shape_is_unchanged():
    from uuid import uuid4

    key = generate()[0]
    scope = {
        "profile": runtime_dispatch.PROFILE,
        "target_sha256": "a" * 64,
        "custody_sha256": "b" * 64,
        "cluster_uid": str(uuid4()),
        "node_uid": str(uuid4()),
        "boot_id": str(uuid4()),
    }
    result = runtime_dispatch.replay(
        runtime_dispatch.envelope(scope, key, []), scope, public_key(key)
    )
    assert set(result) == {
        "profile",
        "head",
        "sequence",
        "observed_ns",
        "operations",
        "accounting_eligible",
        "release_verified",
        "execution_enabled",
    }


@pytest.mark.parametrize("mode", ["expiry", "regression", "input"])
def test_privileged_current_io_cannot_carry_stale_clock_or_mutable_raw(published, mode):
    prepared, node, publisher, _ = published
    raw = value(prepared)
    original = deepcopy(raw)
    permissions = node.handler.authority.current_reader
    reader = permissions.original_reader

    def current(*args):
        if mode == "expiry":
            prepared[5][0] += timedelta(hours=1)
        elif mode == "regression":
            prepared[5][0] -= timedelta(seconds=1)
        else:
            raw["allocation"]["cpu"] += 1
        return reader(*args)

    permissions.original_reader = current
    if mode == "input":
        assert publisher.retain(raw)["journaled"] == 1
        assert (
            node.handler.authority.journal.state()["allocation_snapshots"][0]["snapshot"]
            == original
        )
    else:
        with pytest.raises(AllocationPublishError):
            publisher.retain(raw)
        assert node.handler.authority.journal.state()["sequence"] == 0


def test_existing_central_source_receipt_current_head_revocation_and_no_accounting(
    h, metered_user, target, tmp_path
):
    import hashlib
    from uuid import uuid4

    from gpu_platform.adapters.postgres.allocation_authority import (
        PostgresAllocationAuthorityRemote,
    )
    from gpu_platform_agent.allocation_outbox import AllocationOutbox
    from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
    from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
    from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
    from gpu_platform_evidence.runtime_allocation import INTENT, intent_sha256, snapshot_intent
    from test_allocation_authority_provider import snapshot, source_registration
    from test_quota_accounting import query
    from test_workload_compiler import NOW

    # Use the existing central group's actual IDs, not the unrelated GPU
    # program fixture's group. GPU/native current authority remains TEST-only.
    key, registered = source_registration(target.scope.node_uid, target.boot_id)
    registered["registration"]["scope"]["cluster_uid"] = target.scope.cluster_uid
    raw = snapshot(metered_user, registered)
    raw["observed_at"] = raw["allocation"]["started_at"] = NOW.isoformat()
    target = replace(
        target,
        rank=raw["allocation"]["rank"],
        allocation_id=raw["allocation"]["allocation_id"],
        generation=raw["allocation"]["generation"],
        group_id=raw["allocation"]["group_id"],
        binding=target.binding.model_copy(
            update={"attempt_id": metered_user["group"]["attempt_id"]}
        ),
        pod_uid=raw["allocation"]["pod_uid"],
        container_id=raw["allocation"]["container_id"],
        allocation_binding_profile=INTENT,
        allocation_sha256=intent_sha256(snapshot_intent(raw["allocation"])),
    )
    token_hash = hashlib.sha256(uuid4().bytes).hexdigest()
    with h.db.uow() as unit:
        unit.allocation_authority.register(registered, token_hash, 0)
        unit.commit()
    remote = PostgresAllocationAuthorityRemote(h.db.uow, token_hash)
    box = AllocationOutbox(tmp_path / "central-outbox", registered, key)
    try:
        reader = RuntimeAllocationHeadReader(
            box,
            remote,
            target,
            registration_sha256=digest(registered),
            session_id=raw["session_id"],
            max_age=timedelta(seconds=30),
            clock=lambda: NOW,
            pending=True,
        )
        with RuntimeDispatchAuthority(
            tmp_path / "central-journal",
            target,
            "c" * 64,
            generate()[0],
            current_reader=lambda *_: CurrentRuntime(
                target.sha256, target.scope, True, True, True, False, False, True
            ),
            allocation_head_reader=reader,
            create=True,
        ) as authority:
            publisher = RuntimeAllocationPublisher(authority, target)
            publisher.retain(raw)
            assert publisher.flush()["acknowledged"] == 1
            reader.inspect(target)
            assert len(query(h, "SELECT * FROM control.allocation_authority_snapshots")) == 1
            assert query(h, "SELECT * FROM control.serving_usage_reports") == []
            with h.db.uow() as unit:
                unit.allocation_authority.revoke(registered["registration"]["source_id"], 1)
                unit.commit()
            with pytest.raises(AllocationPublishError):
                publisher.flush()
            assert publisher.box.status()["acknowledged"] == 1
            assert authority.journal.state()["sequence"] == 1
            assert query(h, "SELECT * FROM control.serving_usage_reports") == []
    finally:
        box.close()
