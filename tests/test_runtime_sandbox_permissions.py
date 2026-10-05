"""Actual central API/auth/fresh PG and signed journal; native/Pod/OS are fixtures.

No CPU/pause/runc/GPU execution or live deadline installation is asserted.
"""

import io
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionError,
    reference,
)
from gpu_platform_agent.runtime_sandbox_execution import (
    CurrentSandboxRuntime,
    SandboxExecutionTarget,
)
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import runtime_permissions as contract
from runtime_member_fixture import member_fixture
from test_administration import OPERATOR, membership, principal
from test_runtime_allocation_head_api import APITransport
from test_runtime_permission_api import PATH, counts, post
from test_runtime_sandbox_member import (
    placement_case as placement_case,
)
from test_runtime_sandbox_member import (
    registry_case as registry_case,
)
from test_runtime_sandbox_member import (
    remote,
)
from test_runtime_sandbox_member import (
    sandbox as sandbox,
)


def request(target, operation="create", phase="NewAdmission"):
    return {
        "profile": contract.SANDBOX_PROFILE,
        "nonce": str(uuid4()),
        "reference": reference(target, "c" * 64),
        "operation": operation,
        "phase": phase,
    }


@pytest.fixture
def cpu(sandbox):
    member, now = sandbox
    target = SandboxExecutionTarget(member, "a" * 64, "e" * 64, "b" * 64, "d" * 64)
    return target, now


@pytest.fixture
def setup(h, cpu, tmp_path):
    target, now = cpu
    transport = APITransport(h.client)
    central = remote(h, now, transport)
    prepared = central.prepare_member(target.member, current=lambda: None)
    graph, receipt, _, _ = member_fixture(target.member, prepared)
    target = replace(target, receipt_sha256=digest(receipt))
    mutex = threading.RLock()  # TEST original custody, not an OS/fence authority.

    @contextmanager
    def lease(_target):
        with mutex:
            yield

    original = OriginalSandboxMemberPreparation(
        target.member, central, graph.upstream, creation_lease=lease, current=lambda: None
    )
    original.accept(receipt)
    state = [CurrentSandboxRuntime(target.sha256, target.scope, True, True, True, True, False)]
    key = generate()[0]
    authority = RuntimeDispatchAuthority(
        tmp_path / "journal",
        target,
        "c" * 64,
        key,
        current_reader=lambda *_: state[0],
        sandbox_preparation=original,
        create=True,
    )
    calls = []

    class Native:
        def invoke_checked(self, _target, operation, *, before_effect):
            before_effect()
            calls.append(operation)
            return 0

    s = SimpleNamespace(
        target=target,
        now=now,
        remote=central,
        transport=transport,
        original=original,
        state=state,
        key=key,
        authority=authority,
        calls=calls,
        native=Native(),
        permissions=None,
    )
    s.permissions = CentralRuntimePermissions(authority, target, central, "f" * 64)
    try:
        yield s
    finally:
        s.authority.close()


def invoke(s, operation="create"):
    return guard.invoke(
        s.target, operation, authority=s.authority, native=s.native, clock=lambda: s.now
    )


def reopen(s):
    s.authority.close()
    s.authority = RuntimeDispatchAuthority(
        s.authority.journal.directory,
        s.target,
        "c" * 64,
        s.key,
        current_reader=lambda *_: s.state[0],
        sandbox_preparation=s.original,
    )
    s.permissions = CentralRuntimePermissions(s.authority, s.target, s.remote, "f" * 64)


@pytest.mark.parametrize("rank", [0, 1])
def test_CPU_final_reference_central_read_no_allocation_or_accounting(h, cpu, rank):
    target, _ = cpu
    target = replace(target, member=replace(target.member, rank=rank))
    value = request(target)
    assert not value["reference"].keys() & {
        "allocation_id",
        "allocation_sha256",
        "program_intent_sha256",
    }
    before = counts(h)
    result = post(h, value)
    assert result.status_code == 200, result.text
    contract.response(result.json(), value)
    assert result.headers["cache-control"] == "no-store"
    assert result.headers["pragma"] == "no-cache"
    assert all(result.json()[k] is False for k in contract.CEILING)
    assert before == counts(h)


@pytest.mark.parametrize(
    "field",
    [
        "member_sha256",
        "receipt_sha256",
        "container_id",
        "spec_sha256",
        "policy_sha256",
        "target_sha256",
        "binding_sha256",
        "pod_uid",
        "boot_id",
        "node_uid",
    ],
)
def test_CPU_changed_execution_or_member_cannot_alias_original_hash(h, cpu, field):
    value = request(cpu[0])
    value["reference"][field] = (
        str(uuid4()) if field.endswith("uid") or field == "boot_id" else "f" * 64
    )
    assert post(h, value).status_code in {409, 422}


@pytest.mark.parametrize(
    "field",
    [
        "allocation_id",
        "allocation_sha256",
        "allocation_binding_profile",
        "program_intent_sha256",
        "program_options_sha256",
        "independent_deadline_verified",
    ],
)
def test_GPU_or_positive_provider_fields_rejected_by_closed_CPU_contract(h, cpu, field):
    value = request(cpu[0])
    value["reference"][field] = "a" * 64
    assert post(h, value).status_code == 422


@pytest.mark.parametrize("operation", ["device-allow", "device-deny"])
def test_CPU_cannot_use_GPU_device_operations(h, cpu, operation):
    assert post(h, request(cpu[0], operation)).status_code == 422


@pytest.mark.parametrize(
    "operation",
    [
        "deadline-anchor",
        "deadline-timer",
        "deadline-helper",
        "deadline-stop-anchor",
        "deadline-stop-timer",
        "deadline-stop-helper",
    ],
)
def test_CPU_closed_OS_policy_snapshot_is_read_only_not_unit_or_native_authority(h, cpu, operation):
    before = counts(h)
    value = request(
        cpu[0], operation, phase="NewAdmission" if operation in contract.ADMISSION else "Owned"
    )
    result = post(h, value)
    assert result.status_code == 200
    contract.response(result.json(), value)
    assert all(result.json()[name] is False for name in contract.CEILING)
    assert counts(h) == before


def test_CPU_GPU_profile_mix_and_preparation_reference_rejected(h, cpu):
    value = request(cpu[0])
    value["profile"] = contract.PROFILE
    assert post(h, value).status_code == 422
    value = request(cpu[0])
    del value["reference"]["receipt_sha256"]
    assert post(h, value).status_code == 422


@pytest.mark.parametrize("credential", ["user", "member", "unknown", "source"])
def test_CPU_operator_only_no_ingest_or_user_credential(h, cpu, credential):
    token = {
        "user": h.token,
        "member": h.bob,
        "unknown": "unknown-fixture",
        "source": "allocation-ingest-fixture",
    }[credential]
    assert post(h, request(cpu[0]), token).status_code in {401, 403}


def test_CPU_same_guard_new_revocation_known_owned_and_same_journal_reopen(h, setup):
    s = setup
    before = counts(h)
    result = invoke(s)
    assert result["native_invoked"] and not result["physical_release_verified"]
    assert before == counts(h)
    old = s.authority.journal.bundle()
    assert membership(h).status_code == 200
    s.original.lost = True  # Owned does not retry the vanished NewAdmission graph.
    s.state[0] = replace(
        s.state[0], source_current=False, independent_deadline_current=False, launch_fenced=True
    )
    reopen(s)
    assert s.authority.journal.bundle() == old
    assert not invoke(s)["native_invoked"]
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "start")
    for operation in ("terminate", "kill", "delete", "state"):
        assert invoke(s, operation)["native_invoked"]
    assert s.calls == ["create", "terminate", "kill", "delete", "state"]
    assert all(
        s.authority.journal.state()[k] is False
        for k in ("accounting_eligible", "release_verified", "execution_enabled")
    )


@pytest.mark.parametrize(
    "bit",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_CPU_central_snapshot_masks_never_grants_native_rights(setup, bit):
    s = setup
    s.state[0] = replace(s.state[0], **{bit: bit == "launch_fenced"})
    value = s.permissions(s.target, "create")
    assert value == s.state[0]
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s)
    assert s.calls == [] and s.authority.journal.state()["sequence"] == 0


def test_CPU_pending_intent_revocation_never_downgrades_to_owned(h, setup, monkeypatch):
    s = setup
    append = s.authority.journal.append

    def revoke(kind, *args, **kwargs):
        result = append(kind, *args, **kwargs)
        if kind == "Dispatch":
            assert membership(h).status_code == 200
        return result

    monkeypatch.setattr(s.authority.journal, "append", revoke)
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s)
    assert s.calls == []
    assert s.authority.journal.state()["operations"]["create"]["exit_code"] is None
    with pytest.raises(RuntimePermissionError):
        s.permissions(s.target, "create")
    reopen(s)
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s)
    assert invoke(s, "kill")["native_invoked"]


@pytest.mark.parametrize("loss", ["nonce", "ceiling", "future", "past", "network"])
def test_CPU_stale_substituted_or_unavailable_reply_no_history_or_effect(h, setup, loss):
    s = setup

    class Changed(APITransport):
        def open(self, request, timeout):
            if loss == "network":
                raise OSError("sensitive fixture credential")
            value = json.loads(super().open(request, timeout).read())
            if loss == "nonce":
                value["request_sha256"] = "0" * 64
            elif loss == "ceiling":
                value["independent_deadline_verified"] = True
            else:
                value["observed_at"] = (
                    "2030-01-01T00:00:00+00:00" if loss == "future" else "2000-01-01T00:00:00+00:00"
                )
            return io.BytesIO(json.dumps(value).encode())

    s.remote.transport.http = Changed(h.client)
    with pytest.raises(RuntimePermissionError, match="^RuntimePermissionUnavailable$"):
        s.permissions(s.target, "create")
    assert s.calls == [] and s.authority.journal.state()["sequence"] == 0


def test_CPU_native_read_is_after_central_IO_and_receipt_loss_is_unresolved(h, setup):
    s = setup
    original = s.remote.inspect

    def changed(*args):
        result = original(*args)
        s.state[0] = replace(s.state[0], independent_deadline_current=False)
        return result

    s.remote.inspect = changed
    assert not s.permissions(s.target, "create").independent_deadline_current
    s.remote.inspect = original
    s.state[0] = replace(s.state[0], independent_deadline_current=True)

    class Revoke:
        def invoke_checked(self, _target, operation, *, before_effect):
            before_effect()
            s.calls.append(operation)
            assert membership(h).status_code == 200
            return 0

    s.native = Revoke()
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s)
    assert s.calls == ["create"]
    assert s.authority.journal.state()["operations"]["create"]["exit_code"] is None
    reopen(s)
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s)
    assert s.calls == ["create"]


def test_CPU_32_competitors_one_existing_journal_effect(setup):
    s = setup
    with ThreadPoolExecutor(max_workers=32) as executor:
        values = list(executor.map(lambda _: invoke(s), range(32)))
    assert sum(v["native_invoked"] for v in values) == 1
    assert s.calls == ["create"] and s.authority.journal.state()["sequence"] == 2


def test_CPU_current_operator_revocation_blocks_owned_too(h, setup):
    assert principal(h, disabled=False, admin=True, key="second-admin").status_code == 200
    assert (
        principal(h, target=OPERATOR, disabled=True, admin=True, token=h.token).status_code == 200
    )
    with pytest.raises(guard.RuntimeGuardError):
        invoke(setup, "kill")
    assert setup.calls == []


@pytest.mark.parametrize("pin", ["peer", "target", "custody"])
def test_CPU_controller_identity_bound_to_same_target_and_custody(setup, pin):
    s = setup
    args = ["f" * 64, s.target.sha256, "c" * 64, "kill"]
    args[{"peer": 0, "target": 1, "custody": 2}[pin]] = "0" * 64
    with pytest.raises(RuntimePermissionError):
        s.permissions.authorize(*args)
    assert s.authority.journal.state()["sequence"] == 0


def test_CPU_remote_fresh_nonce_same_path_and_does_not_mutate_reference(h, cpu):
    target, now = cpu
    transport = APITransport(h.client)
    central = remote(h, now, transport)
    ref = reference(target, "c" * 64)
    old = deepcopy(ref)
    first = central.inspect(ref, "create", "NewAdmission")
    second = central.inspect(ref, "create", "NewAdmission")
    assert first["request_sha256"] != second["request_sha256"]
    assert len(transport.calls) == 2 and ref == old
    assert PATH == "/internal/v1/runtime-permissions:check"


@pytest.mark.parametrize("loss", ["unauthenticated", "malformed", "user"])
def test_CPU_error_responses_are_also_noncacheable(h, cpu, loss):
    value = request(cpu[0])
    if loss == "malformed":
        value["reference"]["allocation_id"] = str(uuid4())
        result = post(h, value)
        expected = 422
    elif loss == "user":
        result = post(h, value, h.token)
        expected = 403
    else:
        result = h.client.post(PATH, json=value)
        expected = 401
    assert result.status_code == expected
    assert result.headers["cache-control"] == "no-store"
    assert result.headers["pragma"] == "no-cache"


@pytest.mark.parametrize("loss", ["regressed", "slow", "naive"])
def test_CPU_remote_clock_change_cannot_preserve_snapshot(h, cpu, loss):
    target, now = cpu
    after = now - timedelta(seconds=1) if loss == "regressed" else now + timedelta(seconds=11)
    moments = iter([now.replace(tzinfo=None)] * 2 if loss == "naive" else [now, after])
    central = remote(h, now)
    central.clock = lambda: next(moments)
    with pytest.raises(RuntimePermissionError):
        central.inspect(reference(target, "c" * 64), "create", "NewAdmission")


@pytest.mark.parametrize("kind", ["GPU", "wrong-target"])
def test_CPU_cannot_accept_GPU_provider_or_native_target_alias(setup, kind):
    s = setup
    if kind == "GPU":
        s.state[0] = guard.CurrentRuntime(
            s.target.sha256, s.target.scope, True, True, True, True, True, False
        )
    else:
        s.state[0] = replace(s.state[0], target_sha256="0" * 64)
    with pytest.raises(RuntimePermissionError):
        s.permissions(s.target, "create")
    assert s.calls == [] and s.authority.journal.state()["sequence"] == 0


@pytest.mark.parametrize("loss", ["revoked", "researcher"])
def test_CPU_operator_project_scope_rechecked_even_for_owned(h, cpu, loss):
    assert (
        membership(h, target=OPERATOR, active=loss != "revoked", role="researcher").status_code
        == 200
    )
    assert post(h, request(cpu[0], "kill", "Owned")).status_code in {403, 404}


@pytest.mark.parametrize("loss", ["membership", "principal"])
def test_CPU_restored_user_does_not_revive_old_admission_but_owned_remains(h, cpu, loss):
    change = membership if loss == "membership" else principal
    assert change(h).status_code == 200
    assert post(h, request(cpu[0])).status_code in {403, 404, 409}
    restored = {"active": True} if loss == "membership" else {"disabled": False}
    assert change(h, revision=2, key="restore-cpu-user", **restored).status_code == 200
    assert post(h, request(cpu[0])).status_code in {403, 409}
    before = counts(h)
    assert post(h, request(cpu[0], "kill", "Owned")).status_code == 200
    assert counts(h) == before
