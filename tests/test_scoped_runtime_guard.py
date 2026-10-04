"""Local native-provider spies and fixture journal; not an allocation authority."""

import copy
import json
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta

import pytest
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from test_user_lws_compiler import example
from test_workload_compiler import NOW, ref


@pytest.fixture
def target():
    group, _, _, binding = example()
    group["binding"]["user_runtime"] = binding
    group["start_before"] = NOW + timedelta(seconds=30)
    return guard.RuntimeTarget.from_group(
        group,
        allocation_id=ref("allocation")["uid"],
        generation=1,
        rank=0,
        boot_id=ref("boot")["uid"],
        pod_uid=ref("pod")["uid"],
        container_id="1" * 64,
        spec_sha256="2" * 64,
        allocation_sha256="a" * 64,
    )


class Authority:
    """TEST-ONLY journal. There is deliberately no production live provider."""

    def __init__(self, target, path):
        self.path, self.lock = path, threading.RLock()
        self.state = guard.CurrentRuntime(
            target.sha256, target.scope, True, True, True, True, True, False
        )
        self.fail = None
        self.on_intent = lambda: None
        self.on_lookup = lambda: None
        with sqlite3.connect(path) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS fixture_intents(target TEXT, operation TEXT, code INT, PRIMARY KEY(target,operation))"
            )

    @contextmanager
    def lease(self, target, operation):
        with self.lock, sqlite3.connect(self.path) as connection:
            outer = self

            class Lease:
                def current(self):
                    if outer.fail == "current":
                        raise ValueError("RuntimeGuard-private-credential-must-not-leak")
                    return outer.state

                def lookup(self):
                    row = connection.execute(
                        "SELECT code FROM fixture_intents WHERE target=? AND operation=?",
                        (target.sha256, operation),
                    ).fetchone()
                    outer.on_lookup()
                    return (
                        None
                        if row is None
                        else guard.PriorOutcome("Unresolved" if row[0] is None else "Known", row[0])
                    )

                def intent(self):
                    if outer.fail == "intent":
                        raise OSError("fixture-private-journal-path")
                    connection.execute(
                        "INSERT INTO fixture_intents VALUES (?,?,NULL)", (target.sha256, operation)
                    )
                    connection.commit()
                    outer.on_intent()

                def finish(self, code):
                    if outer.fail == "finish":
                        raise OSError("fixture-private-journal-path")
                    connection.execute(
                        "UPDATE fixture_intents SET code=? WHERE target=? AND operation=?",
                        (code, target.sha256, operation),
                    )
                    connection.commit()
                    if outer.fail == "finish-response":
                        raise OSError("private response lost after committed result")

            yield Lease()


class Native:
    def __init__(self):
        self.calls = []
        self.code = 0
        self.failure = None

    def invoke(self, target, operation):
        self.calls.append((target.sha256, operation))
        if self.failure:
            raise self.failure
        return self.code


@pytest.fixture
def ports(target, tmp_path):
    return Authority(target, tmp_path / "fixture.sqlite"), Native()


def run(target, ports, operation="create", clock=lambda: NOW):
    return guard.invoke(target, operation, authority=ports[0], native=ports[1], clock=clock)


@pytest.mark.parametrize("operation", sorted(guard.LAUNCH | guard.RECOVERY | guard.OBSERVE))
def test_accepted_dispatch_retains_no_release_or_accounting_capability(target, ports, operation):
    output = run(target, ports, operation)
    assert ports[1].calls == [(target.sha256, operation)]
    assert output["native_invoked"] is True and output["native_exit_code"] == 0
    assert all(
        output[k] is False
        for k in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert "model-token" not in json.dumps(output)


@pytest.mark.parametrize(
    "operation",
    [
        "run",
        "exec",
        "restore",
        "resume",
        "update",
        "checkpoint",
        "CREATE",
        "create --no-pivot",
        "delete --force",
        "",
        None,
    ],
)
def test_unsupported_launch_paths_rejected_before_provider_or_native(target, ports, operation):
    ports[0].fail = "current"
    with pytest.raises(ValueError, match="^RuntimeGuardOperationUnsupported$"):
        run(target, ports, operation)
    assert not ports[1].calls


def test_no_default_live_execution_backend(target):
    with pytest.raises(ValueError, match="^RuntimeGuardProviderUnavailable$"):
        guard.invoke(target, "start")


@pytest.mark.parametrize(
    "field,code",
    [
        ("permission_current", "PermissionDenied"),
        ("ownership_current", "OwnershipChanged"),
        ("allocation_current", "AllocationNotCurrent"),
        ("source_current", "SourceNotCurrent"),
        ("independent_deadline_current", "DeadlineNotCurrent"),
        ("launch_fenced", "LaunchFenced"),
    ],
)
@pytest.mark.parametrize("operation", ["create", "start"])
def test_current_launch_requirements_apply_to_create_and_start(
    target, ports, field, code, operation
):
    ports[0].state = replace(ports[0].state, **{field: field == "launch_fenced"})
    with pytest.raises(ValueError, match="^RuntimeGuard" + code + "$"):
        run(target, ports, operation)
    assert not ports[1].calls


@pytest.mark.parametrize("operation", ["create", "start"])
@pytest.mark.parametrize(
    "now", [NOW - timedelta(seconds=1), NOW + timedelta(seconds=60), NOW + timedelta(seconds=601)]
)
def test_absolute_original_binding_lifetime_not_refreshed(target, ports, operation, now):
    with pytest.raises(ValueError, match="^RuntimeGuardLaunchExpiredOrFuture$"):
        run(target, ports, operation, clock=lambda: now)
    assert not ports[1].calls


def test_expiry_between_durable_intent_and_native_leaves_unresolved_not_launched(target, ports):
    # Initial observation, post-read pre-intent clock, then post-intent expiry.
    times = iter([NOW, NOW, NOW + timedelta(seconds=61), NOW + timedelta(seconds=61)])
    with pytest.raises(ValueError, match="^RuntimeGuardLaunchExpiredOrFuture$"):
        run(target, ports, clock=lambda: next(times))
    assert not ports[1].calls
    with pytest.raises(ValueError, match="^RuntimeGuardReconciliationRequired$"):
        run(target, ports)


def test_current_fence_rechecked_after_intent(target, ports):
    ports[0].on_intent = lambda: setattr(
        ports[0], "state", replace(ports[0].state, launch_fenced=True)
    )
    with pytest.raises(ValueError, match="^RuntimeGuardLaunchFenced$"):
        run(target, ports, "start")
    assert not ports[1].calls


@pytest.mark.parametrize("operation", sorted(guard.RECOVERY))
def test_owned_recovery_ignores_launch_expiry_fence_missing_source_and_old_boot(
    target, ports, operation
):
    ports[0].state = replace(
        ports[0].state,
        scope=replace(target.scope, boot_id=ref("new-boot")["uid"]),
        allocation_current=False,
        source_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    assert (
        run(target, ports, operation, clock=lambda: NOW + timedelta(days=1))["native_invoked"]
        is True
    )


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_recovery_never_bypasses_current_permission_or_exact_owned_target(target, ports, field):
    ports[0].state = replace(ports[0].state, **{field: False})
    with pytest.raises(ValueError):
        run(target, ports, "delete")
    assert not ports[1].calls


@pytest.mark.parametrize("field", ["cluster_uid", "node_uid", "boot_id"])
def test_launch_rejects_current_scope_drift(target, ports, field):
    ports[0].state = replace(
        ports[0].state, scope=replace(target.scope, **{field: ref("changed")["uid"]})
    )
    with pytest.raises(ValueError):
        run(target, ports, "start")
    assert not ports[1].calls


def test_target_generation_pod_spec_deadline_and_scope_fingerprint_cannot_drift(target, ports):
    for changed in (
        replace(target, generation=2),
        replace(target, pod_uid=ref("replacement")["uid"]),
        replace(target, spec_sha256="3" * 64),
        replace(target, allocation_sha256="3" * 64),
        replace(target, container_id="3" * 64),
        replace(target, rank=1),
        replace(
            target,
            binding=target.binding.model_copy(
                update={"deadline": target.binding.deadline + timedelta(seconds=1)}
            ),
        ),
    ):
        with pytest.raises(ValueError, match="^RuntimeGuardTargetChanged$"):
            run(changed, ports)
    assert not ports[1].calls


@pytest.mark.parametrize("stage", ["current", "intent", "finish", "native"])
def test_failure_redacts_private_detail_and_never_retries(target, ports, stage):
    if stage == "native":
        ports[1].failure = TimeoutError("RuntimeGuard-private-token")
    else:
        ports[0].fail = stage
    with pytest.raises(ValueError) as caught:
        run(target, ports)
    assert "private" not in str(caught.value)
    expected_calls = 1 if stage in {"native", "finish"} else 0
    assert len(ports[1].calls) == expected_calls
    ports[0].fail, ports[1].failure = None, None
    if expected_calls:
        restarted = Authority(target, ports[0].path)
        with pytest.raises(ValueError, match="^RuntimeGuardReconciliationRequired$"):
            run(target, (restarted, ports[1]))
        assert len(ports[1].calls) == 1


def test_completed_result_replays_without_native_after_expiry_and_restart(target, ports):
    ports[1].code = 17
    assert run(target, ports)["native_exit_code"] == 17
    restarted = Authority(target, ports[0].path)
    restarted.state = replace(restarted.state, launch_fenced=True, source_current=False)
    output = run(target, (restarted, ports[1]), clock=lambda: NOW + timedelta(days=1))
    assert output["native_invoked"] is False and output["native_exit_code"] == 17
    assert len(ports[1].calls) == 1


def test_committed_result_response_loss_restarts_without_duplicate_native(target, ports):
    ports[0].fail = "finish-response"
    with pytest.raises(ValueError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(target, ports)
    restarted = Authority(target, ports[0].path)
    assert run(target, (restarted, ports[1]))["native_invoked"] is False
    assert len(ports[1].calls) == 1


def test_created_container_cannot_start_after_source_disconnect(target, ports):
    assert run(target, ports, "create")["native_invoked"] is True
    ports[0].state = replace(ports[0].state, source_current=False)
    with pytest.raises(ValueError, match="^RuntimeGuardSourceNotCurrent$"):
        run(target, ports, "start")
    assert ports[1].calls == [(target.sha256, "create")]


def test_read_only_state_is_fresh_and_needs_no_writable_journal_capacity(target, ports):
    ports[0].fail = "intent"
    assert run(target, ports, "state")["native_exit_code"] == 0
    ports[1].code = 1
    assert (
        run(target, ports, "state", clock=lambda: NOW + timedelta(days=1))["native_exit_code"] == 1
    )
    assert len(ports[1].calls) == 2
    with sqlite3.connect(ports[0].path) as connection:
        assert connection.execute("SELECT count(*) FROM fixture_intents").fetchone()[0] == 0


def test_known_replay_rechecks_permission_after_lookup(target, ports):
    run(target, ports)
    ports[0].on_lookup = lambda: setattr(
        ports[0], "state", replace(ports[0].state, permission_current=False)
    )
    with pytest.raises(ValueError, match="^RuntimeGuardPermissionDenied$"):
        run(target, ports)
    assert len(ports[1].calls) == 1


def test_32_competitors_share_provider_custody_and_dispatch_only_once(target, ports):
    barrier = threading.Barrier(32)

    def competing(_):
        barrier.wait(timeout=15)
        return run(target, ports)

    with ThreadPoolExecutor(max_workers=32) as pool:
        outputs = list(pool.map(competing, range(32)))
    assert sum(row["native_invoked"] for row in outputs) == 1
    assert len(ports[1].calls) == 1


def test_clock_regression_after_intent_is_closed(target, ports):
    times = iter([NOW + timedelta(seconds=1), NOW + timedelta(seconds=1), NOW])
    with pytest.raises(ValueError, match="^RuntimeGuardClockRegressed$"):
        run(target, ports, clock=lambda: next(times))
    assert not ports[1].calls


@pytest.mark.parametrize("operation", ["create", "start"])
def test_original_start_before_blocks_launch_even_while_binding_unexpired(target, ports, operation):
    with pytest.raises(ValueError, match="^RuntimeGuardLaunchExpiredOrFuture$"):
        run(target, ports, operation, clock=lambda: target.start_before)
    assert not ports[1].calls


@pytest.mark.parametrize("code", [None, True, -1, 256, "0"])
def test_bad_native_result_is_unresolved_not_success(target, ports, code):
    ports[1].code = code
    with pytest.raises(ValueError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(target, ports)
    with pytest.raises(ValueError, match="^RuntimeGuardReconciliationRequired$"):
        run(target, ports)


def test_group_binding_deadline_and_attempt_are_not_guessed(target):
    group, _, _, binding = example()
    group["binding"]["user_runtime"] = binding
    group["start_before"] = target.start_before
    identity = {
        name: getattr(target, name)
        for name in target.__dataclass_fields__
        if name not in {"binding", "group_id", "start_before"}
    }
    for field in ("attempt_id", "deadline"):
        changed = copy.deepcopy(group)
        changed[field] = (
            ref("wrong")["uid"] if field == "attempt_id" else group[field] + timedelta(seconds=1)
        )
        with pytest.raises(ValueError, match="^RuntimeGuardGroupBindingChanged$"):
            guard.RuntimeTarget.from_group(changed, **identity)


@pytest.mark.parametrize(
    "field",
    ["cluster_uid", "namespace", "namespace_uid", "scope_id", "queue", "queue_uid", "ranks"],
)
def test_factory_matches_entire_existing_serving_scope(target, field):
    group, _, _, binding = example()
    group["binding"]["user_runtime"] = binding
    group["start_before"] = target.start_before
    group["binding"][field] = [] if field == "ranks" else "different"
    identity = {
        name: getattr(target, name)
        for name in target.__dataclass_fields__
        if name not in {"binding", "group_id", "start_before"}
    }
    with pytest.raises(ValueError, match="^RuntimeGuardGroupBindingChanged$"):
        guard.RuntimeTarget.from_group(group, **identity)


def test_bad_provider_lookup_and_naive_clock_cannot_invoke(target, ports):
    with pytest.raises(ValueError, match="^RuntimeGuardClockInvalid$"):
        run(target, ports, clock=lambda: NOW.replace(tzinfo=None))
    assert not ports[1].calls


@pytest.mark.parametrize(
    "field,value",
    [
        ("generation", True),
        ("generation", 0),
        ("rank", True),
        ("rank", 2),
        ("pod_uid", "private"),
        ("container_id", "private"),
        ("spec_sha256", "private"),
    ],
)
def test_target_shape_is_validated(target, field, value):
    with pytest.raises(ValueError):
        replace(target, **{field: value})


def test_immutable_inputs_and_strict_current_state(target, ports):
    assert isinstance(target.binding, WorkloadBinding)
    assert isinstance(target.scope, NodeScope)
    with pytest.raises(FrozenInstanceError):
        target.generation = 2
    with pytest.raises(ValueError):
        replace(ports[0].state, permission_current=1)
    assert (
        str(guard.RuntimeGuardError("RuntimeGuard-private-token")) == "RuntimeGuardProviderFailed"
    )


def test_unvalidated_model_copy_cannot_extend_binding_past_original_deadline(target, ports):
    bad = replace(
        target,
        binding=target.binding.model_copy(
            update={"expires_at": target.binding.deadline + timedelta(days=1)}
        ),
    )
    with pytest.raises(ValueError, match="^RuntimeGuardBindingInvalid$"):
        run(bad, ports)
    assert not ports[1].calls


def test_caller_nested_metadata_is_detached_before_native_io(target, tmp_path):
    original = replace(
        target,
        binding=target.binding.model_copy(
            update={"checkpoint_restore": {"nested": {"value": "original"}}}
        ),
    )
    authority = Authority(original, tmp_path / "nested.sqlite")
    expected = original.sha256

    class MutatingCaller:
        def invoke(self, received, operation):
            original.binding.checkpoint_restore["nested"]["value"] = "modified"
            assert received.sha256 == expected
            assert received.binding.checkpoint_restore["nested"]["value"] == "original"
            return 0

    assert (
        guard.invoke(
            original, "create", authority=authority, native=MutatingCaller(), clock=lambda: NOW
        )["target_sha256"]
        == expected
    )
