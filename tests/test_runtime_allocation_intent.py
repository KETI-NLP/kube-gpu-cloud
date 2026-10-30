"""Local original custody before allocation; all native/GPU authority is fixture.

Real private files, signed raw/outbox/journal and sealed ELF are exercised.
No installed kubelet/containerd, GPU, physical release or settlement claim.
"""

import hashlib
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_provision as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_device_install as device_install
from gpu_platform_agent import runtime_provision as provision
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_allocation_head import (
    AllocationHeadError,
    RuntimeAllocationHeadReader,
)
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote, reference
from gpu_platform_agent.scoped_runtime_guard import RuntimeGuardError
from gpu_platform_evidence import canonical, digest, runtime_permissions
from gpu_platform_evidence import runtime_allocation as contract
from test_runtime_allocation_head import HeadRemote
from test_workload_compiler import NOW

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head
handler_setup = fixtures.handler_setup
gpu_setup = fixtures.gpu_setup
image_native = fixtures.image_native
inputs = fixtures.inputs


class PermissionFixture:
    """Explicit policy FIXTURE through the real nonce/response wire validator."""

    def __init__(self, clock):
        self.clock, self.calls, self.hook = clock, [], lambda *_: None
        self.operating_calls, self.operating_pins = [], {}
        self.operating_hook = lambda *_: None

    def open(self, request, timeout):
        if request.full_url == "http://127.0.0.1/internal/v1/runtime-operating-review:retain":
            # Explicit TEST-only central pin transport, not native authority or
            # a settlement positive. Actual PG/API/current-head tests are separate.
            from gpu_platform_evidence import runtime_operating_review as operating

            value = json.loads(request.data)
            self.operating_hook(value)
            state = operating.replay(value)
            assert value["mode"] == "pin"  # Never fabricate return-review success.
            identity = value["reference"]["target_sha256"]
            body = {k: value[k] for k in ("reference", "journal")}
            old = self.operating_pins.get(identity)
            assert old == body or (old is None and value["phase"] == "NewAdmission")
            self.operating_pins[identity] = body
            self.operating_calls.append(value)
            result = dict(
                profile=operating.PROFILE,
                request_sha256=digest(value),
                target_sha256=identity,
                custody_sha256=value["reference"]["custody_sha256"],
                observed_at=self.clock().isoformat(),
                mode="pin",
                journal_sha256=digest(value["journal"]),
                head_hash=state["head"],
                sequence=state["sequence"],
                original_history_retained=True,
                permission_current=True,
                ownership_current=True,
                **runtime_permissions.CEILING,
            )
            operating.response(result, value)
            return io.BytesIO(canonical(result))
        assert request.full_url == "http://127.0.0.1/internal/v1/runtime-permissions:check"
        query = json.loads(request.data)
        runtime_permissions.request(query)
        self.calls.append(query)
        self.hook(query)
        ref = query["reference"]
        return io.BytesIO(
            canonical(
                {
                    "profile": runtime_permissions.PROFILE,
                    "request_sha256": digest(query),
                    "target_sha256": ref["target_sha256"],
                    "custody_sha256": ref["custody_sha256"],
                    "observed_at": self.clock().isoformat(),
                    "permission_current": True,
                    "ownership_current": True,
                    **runtime_permissions.CEILING,
                }
            )
        )


@pytest.fixture
def prepared(inputs, tmp_path, native_os, monkeypatch):
    original, kwargs, old, current, counter = inputs
    allocation = contract.snapshot_intent(kwargs["allocation"])
    target = replace(
        original,
        allocation_binding_profile=contract.INTENT,
        allocation_sha256=contract.intent_sha256(allocation),
    )
    bundle = provision.prepare_bundle(target, **(kwargs | {"allocation": allocation}))
    box = AllocationOutbox(
        tmp_path / "planned-source",
        old.head_reader.box.registered,
        old.head_reader.box.private_key,
        threadsafe=True,
    )
    remote, sid, clock = HeadRemote(box.registered), str(uuid4()), [NOW]
    reader = RuntimeAllocationHeadReader(
        box,
        remote,
        bundle.target,
        registration_sha256=digest(box.registered),
        session_id=sid,
        max_age=timedelta(seconds=30),
        clock=lambda: clock[0],
        pending=True,
    )
    old.installer.reader.plan = bundle.plan
    # The identity profile intentionally changes the unit name. Supply NEW
    # explicit OS/device TEST readbacks, not the old snapshot-bound fixture.
    _, _, values, _, root, timer, helper = native_os
    names = {bundle.plan.service: root, bundle.plan.timer: timer, bundle.plan.stop_service: helper}
    old.installer.reader._path = names.__getitem__
    values[(root, "Unit", "Id")]["data"] = bundle.plan.service
    values[(timer, "Unit", "Id")]["data"] = bundle.plan.timer
    values[(helper, "Unit", "Id")]["data"] = bundle.plan.stop_service
    values[(root, "Service", "ControlGroup")]["data"] = "/system.slice/" + bundle.plan.service
    values[(timer, "Timer", "Unit")]["data"] = bundle.plan.stop_service
    values[(helper, "Service", "ExecStart")]["data"][0][1] = bundle.plan.stop_command
    group = tmp_path / "planned-cgroup-fixture"
    group.mkdir(mode=0o700)

    @contextmanager
    def opened_group(path, *, directory):
        assert path == "/sys/fs/cgroup/system.slice/" + bundle.plan.service and directory
        fd = os.open(group, os.O_RDONLY | os.O_DIRECTORY)
        try:
            yield fd
        finally:
            os.close(fd)

    monkeypatch.setattr(device_install, "opened", opened_group)
    current[0] = replace(
        current[0],
        target_sha256=bundle.target.sha256,
        allocation_current=False,
        source_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    # A single cooperating lease only for this TEST, never a deployed provider.
    lock = fixtures.threading.RLock()
    permission_fixture = PermissionFixture(lambda: clock[0])
    factory = dict(
        creation_lease=lambda _: lock,
        binary=old.native.binary,
        binary_sha256=old.native.binary_sha256,
        runtime_root=old.native.root,
        root_pin=old.native.root_pin,
        journal_directory=tmp_path / "planned-journal",
        key_file=str(tmp_path / "image-key"),
        current_reader=lambda *_: current[0],
        head_reader=reader,
        os_reader=old.installer.reader,
        clock=lambda: clock[0],
        permission_remote=RuntimePermissionRemote(
            AuthorityRemote(
                "allocation",
                "http://127.0.0.1",
                "local-initial-permission-fixture-token",
                opener=permission_fixture,
            ),
            clock=lambda: clock[0],
        ),
        peer_sha256="c" * 64,
    )
    try:
        yield bundle, factory, box, remote, sid, clock, allocation, inputs
    finally:
        box.close()


def opened(prepared, *, seq=1, previous=None, start=None, **changes):
    _, _, box, remote, sid, clock, intent, _ = prepared
    value = {
        "schema": "allocation-authority-snapshot-v1",
        "session_id": sid,
        "sequence": seq,
        "previous_hash": previous or "0" * 64,
        "observed_at": clock[0].isoformat(),
        "allocation": intent
        | {
            "started_at": (start or clock[0]).isoformat(),
            "ended_at": None,
        }
        | changes,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    box.append(value)
    box.flush(remote)
    return value


def test_original_custody_can_precede_open_without_inventing_time_or_launch(prepared):
    bundle, factory, box, remote, _, clock, intent, inputs = prepared
    node, receipt = provision.create_node(bundle, **factory)
    try:
        h = node.handler
        before = bundle.target.sha256, h.custody_sha256, h.plan_sha256
        assert "started_at" not in intent and box.status()["retained"] == 0
        assert h.authority.journal.state()["sequence"] == 0 and remote.calls == []
        assert Path(bundle.directory, "initial-custody.json").exists()
        with pytest.raises(AllocationHeadError):
            h.head_reader.inspect(bundle.target)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert h.authority.journal.state()["sequence"] == 0
        clock[0] += timedelta(seconds=1)
        value = opened(prepared)
        assert h.head_reader.inspect(bundle.target).snapshot_sha256 == digest(value)
        assert (bundle.target.sha256, h.custody_sha256, h.plan_sha256) == before
        # A source ACK/current head cannot grant missing native allocation or
        # independent deadline, and the original pending journal is unchanged.
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert h.authority.journal.state()["sequence"] == 0
        fixtures.install(node, inputs)
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        inputs[3][0] = replace(
            inputs[3][0],
            allocation_current=True,
            independent_deadline_current=True,
            launch_fenced=False,
        )  # Explicit TEST fixture only.
        assert h.invoke("create")["native_invoked"]
        assert not h.invoke("create")["native_invoked"]
        original = h.authority.journal.bundle()
        h.authority.close()
        with bootstrap.restore(
            str(factory["journal_directory"]),
            receipt,
            current_reader=factory["current_reader"],
            head_reader=factory["head_reader"],
            os_reader=factory["os_reader"],
            clock=factory["clock"],
        ) as restored:
            assert restored.native.target.record() == bundle.target.record()
            assert not restored.invoke("create")["native_invoked"]
            assert restored.authority.journal.bundle() == original
    finally:
        node.handler.authority.close()


def test_pending_bootstrap_restart_still_has_no_native_grant(prepared):
    bundle, factory, box, _, _, _, _, _ = prepared
    node, receipt = provision.create_node(bundle, **factory)
    original = node.handler.authority.journal.bundle()
    node.handler.authority.close()
    with bootstrap.restore(
        str(factory["journal_directory"]),
        receipt,
        current_reader=factory["current_reader"],
        head_reader=factory["head_reader"],
        os_reader=factory["os_reader"],
        clock=factory["clock"],
    ) as h:
        with pytest.raises(RuntimeHandlerError):
            h.invoke("create")
        assert h.authority.journal.bundle() == original and box.status()["retained"] == 0


def test_32_initial_competitors_have_one_original_custody_and_no_native_effect(prepared):
    bundle, factory, box, *_ = prepared

    def supply(_):
        try:
            return provision.create_node(bundle, **factory)
        except provision.ProvisionError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = [item for item in pool.map(supply, range(32)) if item is not None]
    assert len(results) == 1
    node, _ = results[0]
    try:
        assert node.handler.authority.journal.state()["sequence"] == 0
        assert box.status()["retained"] == 0
    finally:
        node.handler.authority.close()


def test_new_profile_concurrent_launch_and_lost_start_result_keep_original_unknown(
    prepared, monkeypatch
):
    bundle, factory, _, _, _, _, _, inputs = prepared
    node, receipt = provision.create_node(bundle, **factory)
    h = node.handler
    try:
        opened(prepared)
        fixtures.install(node, inputs)
        inputs[3][0] = replace(
            inputs[3][0],
            allocation_current=True,
            independent_deadline_current=True,
            launch_fenced=False,
        )  # Explicit native TEST authority, not registration/ACK-derived.
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: h.invoke("create"), range(32)))
        assert sum(result["native_invoked"] for result in results) == 1
        append = h.authority.journal.append

        def lose(kind, *args):
            if kind == "Receipt" and args[-1].get("operation") == "start":
                raise OSError("fixture native result loss")
            return append(kind, *args)

        with monkeypatch.context() as patch:
            patch.setattr(h.authority.journal, "append", lose)
            with pytest.raises(RuntimeHandlerError):
                h.invoke("start")
        original = h.authority.journal.bundle()
        h.authority.close()
        with bootstrap.restore(
            str(factory["journal_directory"]),
            receipt,
            current_reader=factory["current_reader"],
            head_reader=factory["head_reader"],
            os_reader=factory["os_reader"],
            clock=factory["clock"],
        ) as restored:
            assert not restored.invoke("create")["native_invoked"]
            with pytest.raises(RuntimeHandlerError):
                restored.invoke("start")
            assert restored.authority.journal.bundle() == original
            assert restored.authority.journal.state()["operations"]["start"]["exit_code"] is None
    finally:
        h.authority.close()


@pytest.mark.parametrize("profile", [contract.SNAPSHOT, contract.INTENT])
def test_pending_option_is_not_a_legacy_or_lost_ACK_escape(prepared, profile):
    bundle, factory, box, remote, sid, clock, *_ = prepared
    target = replace(bundle.target, allocation_binding_profile=profile)
    if profile == contract.INTENT:
        value = opened(prepared)
        clock[0] += timedelta(seconds=1)
        box.append(
            value
            | {"sequence": 2, "previous_hash": digest(value), "observed_at": clock[0].isoformat()}
        )
    with pytest.raises(AllocationHeadError):
        RuntimeAllocationHeadReader(
            box,
            remote,
            target,
            registration_sha256=digest(box.registered),
            session_id=sid,
            max_age=timedelta(seconds=30),
            pending=True,
        )


@pytest.mark.parametrize("loss", ["permission_current", "ownership_current"])
def test_intent_preparation_does_not_bypass_current_policy(prepared, loss):
    bundle, factory, _, _, _, _, _, inputs = prepared
    inputs[3][0] = replace(inputs[3][0], **{loss: False})
    with pytest.raises(provision.ProvisionError):
        provision.create_node(bundle, **factory)
    assert not factory["journal_directory"].exists()


def test_partial_original_claim_cannot_be_rebased_to_a_new_journal(prepared, tmp_path, monkeypatch):
    bundle, factory, *_ = prepared

    def failed(*_args, **_kwargs):
        raise OSError("fixture loss after original journal creation")

    with monkeypatch.context() as patch:
        patch.setattr(bootstrap, "retain", failed)
        with pytest.raises(provision.ProvisionError):
            provision.create_node(bundle, **factory)
    assert factory["journal_directory"].exists()
    claim = Path(bundle.directory, "initial-custody.json").read_bytes()
    with pytest.raises(provision.ProvisionError):
        provision.create_node(
            bundle, **(factory | {"journal_directory": tmp_path / "wrong-journal"})
        )
    assert Path(bundle.directory, "initial-custody.json").read_bytes() == claim
    assert not (tmp_path / "wrong-journal").exists()


@pytest.mark.parametrize("change", ["started_at", "cpu", "ended_at"])
def test_fresh_signed_head_cannot_change_original_open_even_after_restart(prepared, change):
    bundle, factory, box, remote, sid, clock, _, _ = prepared
    first = opened(prepared)
    clock[0] += timedelta(seconds=1)
    changes = {
        "started_at": {"start": clock[0]},
        "cpu": {"cpu": first["allocation"]["cpu"] + 1},
        "ended_at": {"ended_at": clock[0].isoformat()},
    }[change]
    opened(prepared, seq=2, previous=digest(first), **changes)
    with pytest.raises(AllocationHeadError):
        factory["head_reader"].inspect(bundle.target)
    with pytest.raises(AllocationHeadError):
        RuntimeAllocationHeadReader(
            box,
            remote,
            bundle.target,
            registration_sha256=digest(box.registered),
            session_id=sid,
            max_age=timedelta(seconds=30),
            clock=lambda: clock[0],
            pending=True,
        )


def test_original_open_heartbeat_keeps_real_time_and_identity(prepared):
    bundle, factory, _, _, _, clock, _, _ = prepared
    first = opened(prepared)
    clock[0] += timedelta(seconds=1)
    second = opened(prepared, seq=2, previous=digest(first), start=NOW)
    assert factory["head_reader"].inspect(bundle.target).snapshot_sha256 == digest(second)
    assert second["allocation"]["started_at"] == first["allocation"]["started_at"]


def test_legacy_target_hash_record_and_permission_bytes_are_unchanged(inputs):
    target = inputs[0]
    expected = {
        name: target.binding.model_dump(mode="json")
        if name == "binding"
        else target.start_before.isoformat()
        if name == "start_before"
        else getattr(target, name)
        for name in target.__dataclass_fields__
        if name != "allocation_binding_profile"
    }
    assert target.record() == expected and target.sha256 == digest(expected)
    ref = reference(target, "a" * 64)
    assert "allocation_binding_profile" not in ref
    runtime_permissions.reference(ref)


@pytest.mark.parametrize("profile", [None, True, "", "snapshot-v2", "intent-v1"])
def test_unknown_profile_is_not_a_downgrade(inputs, profile):
    with pytest.raises(RuntimeGuardError):
        replace(inputs[0], allocation_binding_profile=profile)


@pytest.mark.parametrize("field", contract.FIELDS.split())
def test_every_identity_field_is_bound_before_effect(prepared, field):
    bundle, _, _, _, _, _, allocation, _ = prepared
    changed = deepcopy(allocation)
    if field == "rank":
        changed[field] = 1 - changed[field]
    elif field in {"generation", "cpu", "memory"}:
        changed[field] += 1
    elif field == "gpu":
        changed[field] = True
    elif field == "device_uuids":
        changed[field] = ["GPU-" + str(uuid4())]
    elif field == "container_id":
        changed[field] = "f" * 64
    else:
        changed[field] = str(uuid4())
    try:
        assert not bundle.target.matches_allocation(changed)
    except ValueError:
        pass  # Invalid inputs are rejected, never silently omitted from digest.


@pytest.mark.parametrize(
    "extra", ["started_at", "ended_at", "allocation_current", "execution_enabled"]
)
def test_intent_has_no_timestamp_or_authority_flags(prepared, extra):
    value = prepared[6] | {extra: None}
    with pytest.raises(ValueError):
        contract.intent_sha256(value)


def test_intent_hash_is_separate_from_signed_raw_hash_and_bound_in_permission(prepared):
    bundle, *_ = prepared
    target = bundle.target
    value = opened(prepared)
    assert target.allocation_sha256 != digest(value["allocation"])
    assert target.matches_allocation(value["allocation"])
    query = reference(target, "a" * 64)
    assert query["allocation_binding_profile"] == contract.INTENT
    runtime_permissions.reference(query)
    for profile in (contract.SNAPSHOT, "unknown", None):
        with pytest.raises(ValueError):
            runtime_permissions.reference(query | {"allocation_binding_profile": profile})
    assert hashlib.sha256(canonical(value)).hexdigest() == digest(value)


@pytest.mark.parametrize(
    "field,value",
    [(field, True) for field in ("rank", "generation", "gpu", "cpu", "memory")]
    + [
        ("generation", 0),
        ("cpu", 0),
        ("memory", 2**63),
        ("rank", 2),
        ("device_uuids", []),
        ("device_uuids", ["MIG-fixture"]),
        ("device_uuids", [1]),
        ("gpu", 2),
        ("container_id", "not-a-runtime-id"),
    ],
)
def test_closed_intent_rejects_invalid_resource_and_device_values(field, value):
    uid = "00000000-0000-0000-0000-000000000001"
    planned = dict.fromkeys(
        ("allocation_id", "group_id", "attempt_id", "node_uid", "boot_id", "pod_uid"), uid
    ) | {
        "rank": 0,
        "generation": 1,
        "container_id": "a" * 64,
        "device_uuids": ["GPU-" + uid],
        "gpu": 1,
        "cpu": 250,
        "memory": 268435456,
    }
    contract.intent(planned)
    with pytest.raises(ValueError):
        contract.intent(planned | {field: value})
