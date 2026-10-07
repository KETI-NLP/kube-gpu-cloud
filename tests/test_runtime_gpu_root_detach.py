"""Real signed member/S1 CAS; emulated kernel/bpffs/PID1, NOT GPU authority."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict

import pytest
from gpu_platform_agent import runtime_gpu_root_detach as detach
from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_agent.runtime_gpu_owned_graph import restore_owned_graph
from gpu_platform_agent.runtime_gpu_parent_stop import OriginalGPUParentStop
from gpu_platform_evidence import canonical, digest
from test_runtime_gpu_host_references import graph as reference_graph
from test_runtime_gpu_host_references import ref as member_ref
from test_runtime_gpu_parent_stop import (
    elf as elf,
)
from test_runtime_gpu_parent_stop import (
    gpu_setup as gpu_setup,
)
from test_runtime_gpu_parent_stop import (
    handler_setup as handler_setup,
)
from test_runtime_gpu_parent_stop import (
    head as head,
)
from test_runtime_gpu_parent_stop import (
    image_native as image_native,
)
from test_runtime_gpu_parent_stop import (
    inputs as inputs,
)
from test_runtime_gpu_parent_stop import (
    members as members,
)
from test_runtime_gpu_parent_stop import (
    native_os as native_os,
)
from test_runtime_gpu_parent_stop import (
    native_setup as native_setup,
)
from test_runtime_gpu_parent_stop import (
    prepared as prepared,
)
from test_runtime_gpu_parent_stop import (
    ready as ready,
)
from test_runtime_gpu_parent_stop import (
    retained as retained,
)
from test_runtime_gpu_parent_stop import (
    setup as setup,
)
from test_runtime_gpu_parent_stop import (
    shared as shared,
)
from test_runtime_gpu_parent_stop import (
    target as target,
)

journal_graph = reference_graph


@pytest.fixture
def protocol(journal_graph):
    """TEST metadata only: real existing SQLite, no signed GPU/authority claim."""
    j, plan = journal_graph
    refs = [member_ref(journal_graph, n) for n in (1, 2)]
    for ref in refs:
        j.host_gpu_reference(plan.record(), ref)
    inv = j.host_read()["operations"]["gpu_references"]["response"]
    j.host_gpu_reference(plan.record(), expected_inventory_sha256=digest(inv))
    inv = j.host_read()["operations"]["gpu_references"]["response"]
    actor = json.loads(canonical(asdict(plan.controller)))
    proof = dict(
        inventory_sha256=digest(inv),
        member_heads={r["binding"]["target_sha256"]: dict(head="a" * 64, sequence=1) for r in refs},
    )
    for role, unit in (("creator", plan.creator_unit), ("parent", plan.parent_unit)):
        method = j.host_creator_stop_event if role == "creator" else j.host_parent_stop_event
        args = (plan.record(), actor) if role == "creator" else (plan.record(), actor, proof)
        prefix = "Host" + role.title() + "Stop"
        job = "/org/freedesktop/systemd1/job/42"
        method(*args, prefix + "Intent")
        method(*args, prefix + "Job", dict(job=job))
        method(*args, prefix + "Result", dict(id=42, job=job, unit=unit, result="done"))
    parent = j.host_read()["operations"]["parent_stop"]
    root = dict(
        parent_stop_sha256=digest(parent),
        member_proof=proof,
        boundary_sha256="b" * 64,
        link=dict(link_id=123, program_id=456, cgroup_id=1, attach_type=6),
        file_pin=dict(
            device=17, inode=99, owner=0, mode=0o100600, links=1, size=0, mtime_ns=1, ctime_ns=2
        ),
    )
    answer = dict(
        native_invoked=True,
        original_link_detach_syscall_observed=True,
        physical_release_verified=False,
        settlement_authorized=False,
    )
    return j, plan, actor, root, answer


@pytest.mark.parametrize(
    "change",
    [
        "parent-digest",
        "member-head",
        "missing-member",
        "boundary-hash",
        "link-bool",
        "root-inode",
        "pin-inode",
        "pin-owner",
        "pin-mode",
        "extra-proof",
    ],
)
def test_S1_detach_intent_contract_rolls_back_invalid_prerequisites(protocol, change):
    j, plan, actor, original, _ = protocol
    proof = copy.deepcopy(original)
    if change == "parent-digest":
        proof["parent_stop_sha256"] = "c" * 64
    elif change in {"member-head", "missing-member"}:
        heads = proof["member_proof"]["member_heads"]
        sha = next(iter(heads))
        if change == "member-head":
            heads[sha]["head"] = "c" * 64
        else:
            heads.pop(sha)
    elif change == "boundary-hash":
        proof["boundary_sha256"] = "not-a-hash"
    elif change == "link-bool":
        proof["link"]["program_id"] = True
    elif change == "root-inode":
        proof["link"]["cgroup_id"] = 2
    elif change.startswith("pin-"):
        field = change.removeprefix("pin-")
        proof["file_pin"][field] = dict(inode=0, owner=1000, mode=0o100644)[field]
    else:
        proof["authority"] = True
    before = j.host_read()
    with pytest.raises(ValueError):
        j.host_root_detach_event(plan.record(), actor, proof, "HostRootDetachIntent")
    assert j.host_read() == before


@pytest.mark.parametrize(
    "change", ["integer", "physical", "settlement", "extra", "not-invoked", "not-observed"]
)
def test_S1_detach_receipt_never_accepts_other_rights_or_integer_bool(protocol, change):
    j, plan, actor, proof, original = protocol
    j.host_root_detach_event(plan.record(), actor, proof, "HostRootDetachIntent")
    answer = copy.deepcopy(original)
    if change == "integer":
        answer["native_invoked"] = 1
    elif change == "physical":
        answer["physical_release_verified"] = True
    elif change == "settlement":
        answer["settlement_authorized"] = True
    elif change == "extra":
        answer["allocation_authority_verified"] = True
    elif change == "not-invoked":
        answer["native_invoked"] = False
    else:
        answer["original_link_detach_syscall_observed"] = False
    before = j.host_read()
    with pytest.raises(ValueError):
        j.host_root_detach_event(plan.record(), actor, proof, "HostRootDetachResult", answer)
    assert j.host_read() == before and before["unknown_request_outcome"]


def test_S1_unknown_restart_and_known_metadata_replay_share_original_history(protocol):
    from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal

    j, plan, actor, proof, answer = protocol
    j.host_root_detach_event(plan.record(), actor, proof, "HostRootDetachIntent")
    with closing(S1InstallJournal(**j.read_view_args, read_only=True)) as view:
        assert view.host_read()["operations"]["root_detach"]["response"] is None
        with pytest.raises(GPUCurrentError):
            detach.recorded_root_detach(view, plan)
    assert (
        j.host_root_detach_event(plan.record(), actor, proof, "HostRootDetachIntent")
        == "UnknownRequestOutcome"
    )
    j.host_root_detach_event(plan.record(), actor, proof, "HostRootDetachResult", answer)
    with closing(S1InstallJournal(**j.read_view_args, read_only=True)) as view:
        result = detach.recorded_root_detach(view, plan)
        assert result["original_root_detach_recorded"] and not result["native_invoked"]
        assert not result["physical_release_verified"] and not result["settlement_authorized"]


def restore(s, *, port=True):
    return restore_owned_graph(
        s["s"]["s1"],
        s["s"]["host_plan"],
        actor=s["actor"],
        permission_remotes={
            ref["binding"]["target_sha256"]: s["remote"] for ref in s["member_refs"]
        },
        clock=s["s"]["factory"]["clock"],
        link_pin_port=s["pin_fixture"]["port"] if port else None,
    )


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_pinned_whole_graph_cleanup_parent_gone_exact_once_detach_and_known_restart(ready):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        parent = OriginalGPUParentStop(g, s["parent_manager"])
        try:
            assert parent.stop()["parent_stop_job_done"]
            assert not s["parent_controls"]["group_live"]
            actor = detach.OriginalGPURootDetach(parent)
            before = {k: n.handler.authority.journal.bundle() for k, n in g.nodes.items()}
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(lambda _: actor.detach(), range(8)))
            assert sum(r["native_invoked"] for r in results) == 1
            assert all(r["original_root_detach_recorded"] for r in results)
            assert all(
                not r["physical_release_verified"] and not r["settlement_authorized"]
                for r in results
            )
            assert s["pin_fixture"]["native"].state["calls"].count(34) == 1
            assert {k: n.handler.authority.journal.bundle() for k, n in g.nodes.items()} == before
            assert parent.stop()[
                "parent_stop_job_done"
            ]  # Metadata/control remains, no new StopUnit.
            with pytest.raises(GPUCurrentError):
                g.dispatch_all("kill")
        finally:
            parent.close()
    recorded = detach.recorded_root_detach(s["s"]["s1"], s["s"]["host_plan"])
    assert recorded["original_root_detach_recorded"] and not recorded["native_invoked"]
    assert not recorded["allocation_authority_verified"]


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_pin_profile_cannot_use_program_only_restore_or_changed_destination(ready):
    s = ready
    with pytest.raises(GPUCurrentError), restore(s, port=False):
        pytest.fail("No original pin port")
    port = s["pin_fixture"]["port"]
    leaf = port.leaf
    port.leaf = "gpu_root_" + "e" * 64
    try:
        with pytest.raises(GPUCurrentError), restore(s):
            pytest.fail("Changed original destination")
    finally:
        port.leaf = leaf
    assert 34 not in s["pin_fixture"]["native"].state["calls"]


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("phase", ["HostRootDetachIntent", "HostRootDetachResult", "syscall"])
@pytest.mark.parametrize("committed", [False, True])
def test_effect_or_journal_response_loss_preserved_no_second_native(
    ready, monkeypatch, phase, committed
):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        parent = OriginalGPUParentStop(g, s["parent_manager"])
        try:
            parent.stop()
            actor = detach.OriginalGPURootDetach(parent)
            j = s["s"]["s1"]
            append = j.host_root_detach_event
            if phase == "syscall":
                s["pin_fixture"]["native"].state["loss"] = True
            else:

                def lost(plan, operator, proof, kind, answer=None):
                    if kind == phase:
                        if committed:
                            append(plan, operator, proof, kind, answer)
                        raise OSError("TEST durable reply lost")
                    return append(plan, operator, proof, kind, answer)

                monkeypatch.setattr(j, "host_root_detach_event", lost)
            with pytest.raises(GPUCurrentError):
                actor.detach()
            monkeypatch.setattr(j, "host_root_detach_event", append)
            s["pin_fixture"]["native"].state["loss"] = False
            before = s["pin_fixture"]["native"].state["calls"].count(34)
            if phase == "HostRootDetachIntent" and not committed:
                # No durable intent, no effect: a subsequent independent call is allowed.
                assert before == 0
                assert actor.detach()["native_invoked"]
            elif phase == "HostRootDetachResult" and committed:
                assert not actor.detach()["native_invoked"]
            else:
                with pytest.raises(GPUCurrentError):
                    actor.detach()
                with pytest.raises(GPUCurrentError):
                    detach.recorded_root_detach(j, s["s"]["host_plan"])
                assert s["pin_fixture"]["native"].state["calls"].count(34) == before
                # A second controller is not permission to replay the Unknown.
                second = detach.OriginalGPURootDetach(parent)
                with pytest.raises(GPUCurrentError):
                    second.detach()
        finally:
            parent.close()


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("result", ["failed", "timeout", "skipped"])
def test_non_done_parent_never_detaches(ready, result):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        parent = OriginalGPUParentStop(g, s["parent_manager"])
        try:
            s["parent_controls"]["result"] = result
            parent.stop()
            with pytest.raises(GPUCurrentError):
                detach.OriginalGPURootDetach(parent)
            assert 34 not in s["pin_fixture"]["native"].state["calls"]
        finally:
            parent.close()


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
@pytest.mark.parametrize("after_effect", [False, True])
def test_root_control_all_member_current_permission_revocation_after_intent(
    ready, monkeypatch, after_effect
):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        parent = OriginalGPUParentStop(g, s["parent_manager"])
        try:
            parent.stop()
            actor = detach.OriginalGPURootDetach(parent)
            inspect = s["remote"].inspect
            borrower = next(sha for sha in g.nodes if sha != g.root_sha256)

            def revoked(ref, operation, phase):
                value = inspect(ref, operation, phase)
                old = g.journal.host_read()["operations"].get("root_detach")
                effects = s["pin_fixture"]["native"].state["calls"].count(34)
                if (
                    old is not None
                    and (not after_effect or effects)
                    and ref["target_sha256"] == borrower
                ):
                    value["ownership_current"] = False
                return value

            monkeypatch.setattr(s["remote"], "inspect", revoked)
            with pytest.raises(GPUCurrentError):
                actor.detach()
            assert s["pin_fixture"]["native"].state["calls"].count(34) == int(after_effect)
            assert g.journal.host_read()["operations"]["root_detach"]["response"] is None
        finally:
            parent.close()


@pytest.mark.parametrize("retained", ["pin-ready"], indirect=True)
def test_same_S1_response_CAS_conflict_and_proof_change_rejected(ready):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        parent = OriginalGPUParentStop(g, s["parent_manager"])
        try:
            parent.stop()
            actor = detach.OriginalGPURootDetach(parent)
            actor.detach()
            j = s["s"]["s1"]
            before = j.host_read()
            response = before["operations"]["root_detach"]["response"]
            assert actor._append("HostRootDetachResult", response) == "AlreadyRecorded"
            assert actor._append("HostRootDetachIntent") == "AlreadyRecorded"
            bad = {**response, "physical_release_verified": True}
            with pytest.raises(ValueError):
                actor._append("HostRootDetachResult", bad)
            with pytest.raises(ValueError):
                actor._append("HostRootDetachResult", {**response, "native_invoked": 1})
            proof = copy.deepcopy(actor.proof)
            proof["boundary_sha256"] = "e" * 64
            with pytest.raises(ValueError):
                j.host_root_detach_event(
                    actor.plan.record(),
                    before["operations"]["root_detach"]["operator"],
                    proof,
                    "HostRootDetachIntent",
                )
            assert j.host_read() == before and digest(before) == digest(j.host_read())
        finally:
            parent.close()
