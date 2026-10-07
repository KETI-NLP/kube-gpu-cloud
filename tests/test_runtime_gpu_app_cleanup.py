"""Real signed/S1 journals/harmless ELF; host/PID1/BPF positives are TEST."""

import copy
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps, prerequisite
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_evidence import digest
from test_runtime_gpu_owned_graph import (
    elf as elf,
)
from test_runtime_gpu_owned_graph import (
    gpu_setup as gpu_setup,
)
from test_runtime_gpu_owned_graph import (
    handler_setup as handler_setup,
)
from test_runtime_gpu_owned_graph import (
    head as head,
)
from test_runtime_gpu_owned_graph import (
    image_native as image_native,
)
from test_runtime_gpu_owned_graph import (
    inputs as inputs,
)
from test_runtime_gpu_owned_graph import (
    members as members,
)
from test_runtime_gpu_owned_graph import (
    native_os as native_os,
)
from test_runtime_gpu_owned_graph import (
    native_setup as native_setup,
)
from test_runtime_gpu_owned_graph import (
    prepared as prepared,
)
from test_runtime_gpu_owned_graph import (
    restore,
)
from test_runtime_gpu_owned_graph import (
    retained as retained,
)
from test_runtime_gpu_owned_graph import (
    setup as setup,
)
from test_runtime_gpu_owned_graph import (
    shared as shared,
)
from test_runtime_gpu_owned_graph import (
    target as target,
)


def test_all_original_apps_cleanup_no_effect_for_never_dispatched_borrower(shared):
    s = shared
    with restore(s) as g:
        before = {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()}
        result = cleanup_apps(g)
        assert result["original_app_cleanup_recorded"]
        assert result["original_members"] == 2
        assert result["inventory_sha256"] == digest(g.inventory)
        root = g.root_sha256
        borrower = next(sha for sha in g.nodes if sha != root)
        assert not result["member_receipts"][borrower]["required_operations"]
        assert g.nodes[borrower].handler.authority.journal.bundle() == before[borrower]
        assert [r["result"]["operation"] for r in result["member_results"]] == [
            "deadline-stop-timer",
            "device-deny",
            "deadline-stop-anchor",
        ]
        assert not any(
            result[k]
            for k in (
                "parent_stopped",
                "root_detached",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
        after = {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()}
        assert cleanup_apps(g)["member_results"] == []
        assert {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()} == after
    with restore(s) as g:  # Whole actor/context restart, no duplicate effects.
        result = cleanup_apps(g)
        assert result["original_app_cleanup_recorded"] and not result["member_results"]


@pytest.mark.parametrize("operation", ["create", "start", "terminate", "kill", "delete"])
def test_original_native_intent_requires_known_kill_and_delete(operation):
    state = dict(head="a" * 64, sequence=1, operations={operation: dict(exit_code=None)})
    result = prerequisite(state)
    assert result["pending_operations"] == ["kill", "delete"]
    assert result["unresolved_operations"] == [operation]
    assert not result["original_app_cleanup_recorded"]


@pytest.mark.parametrize("operation", ["create", "start", "terminate"])
def test_nonzero_original_native_result_is_not_no_effect_evidence(operation):
    state = dict(head="a" * 64, sequence=1, operations={operation: dict(exit_code=1)})
    assert prerequisite(state)["pending_operations"] == ["kill", "delete"]


@pytest.mark.parametrize("role", ["anchor", "timer", "helper"])
def test_unknown_unit_without_invocation_blocks_completion_not_assumed_missing(role):
    state = dict(
        head="a" * 64,
        sequence=1,
        operations={"deadline-" + role: dict(exit_code=None, invocations={})},
    )
    result = prerequisite(state)
    assert result["pending_operations"] == ["deadline-stop-" + role]
    assert not result["original_app_cleanup_recorded"]


@pytest.mark.parametrize("role", ["anchor", "timer", "helper"])
def test_known_unit_stop_must_be_same_original_invocation(role):
    state = dict(
        head="a" * 64,
        sequence=2,
        operations={
            "deadline-" + role: dict(exit_code=0, invocations={role: "1" * 32}),
            "deadline-stop-" + role: dict(exit_code=0, invocations={role: "2" * 32}),
        },
    )
    with pytest.raises(ValueError):
        prerequisite(state)


def test_creation_unknown_never_cleared_by_other_completed_cleanups():
    state = dict(
        head="a" * 64,
        sequence=3,
        operations={
            "create": dict(exit_code=None),
            "kill": dict(exit_code=0),
            "delete": dict(exit_code=0),
        },
    )
    result = prerequisite(state)
    assert not result["pending_operations"] and result["unresolved_operations"] == ["create"]
    assert not result["original_app_cleanup_recorded"]


def test_all_member_denial_before_first_cleanup_preserves_both_journals(shared, monkeypatch):
    s = shared
    with restore(s) as g:
        before = {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()}
        original = s["remote"].inspect
        borrower = next(sha for sha in g.nodes if sha != g.root_sha256)

        def inspect(ref, operation, phase):
            value = original(ref, operation, phase)
            if ref["target_sha256"] == borrower:
                value["permission_current"] = False
            return value

        monkeypatch.setattr(s["remote"], "inspect", inspect)
        with pytest.raises(GPUCurrentError):
            cleanup_apps(g)
        assert {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()} == before


def test_eight_concurrent_full_cleanup_calls_exact_receipt_replay(shared):
    with restore(shared) as g:
        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(lambda _: cleanup_apps(g), range(8)))
        assert all(r["original_app_cleanup_recorded"] for r in results)
        assert sum(len(r["member_results"]) for r in results) == 3
        assert all(r["member_receipts"] == results[0]["member_receipts"] for r in results)


def test_original_states_not_mutated_by_prerequisite():
    state = dict(head="a" * 64, sequence=1, operations={"device-allow": dict(exit_code=None)})
    before = copy.deepcopy(state)
    assert not prerequisite(state)["original_app_cleanup_recorded"]
    assert state == before


def test_original_native_dispatch_cleanup_kill_delete_and_unit_device_receipts(shared):
    from gpu_platform_evidence.runtime_dispatch import operation_id

    with restore(shared) as g:
        journal = g.root_node.handler.authority.journal
        # TEST original effect history, not a product create/admission grant.
        for op in ("create", "start"):
            journal.append(
                "Dispatch",
                operation_id(journal.binding, op),
                dict(operation=op, target_sha256=g.root_sha256),
            )
            journal.append(
                "Receipt", operation_id(journal.binding, op), dict(operation=op, exit_code=0)
            )
        result = cleanup_apps(g)
        assert result["original_app_cleanup_recorded"]
        assert [r["result"]["operation"] for r in result["member_results"]] == [
            "deadline-stop-timer",
            "device-deny",
            "kill",
            "delete",
            "deadline-stop-anchor",
        ]
        assert cleanup_apps(g)["member_results"] == []
