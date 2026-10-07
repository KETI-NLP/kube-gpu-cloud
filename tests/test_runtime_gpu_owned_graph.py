"""Real S1/signed member journals/harmless ELF; host/PID1/BPF are TEST only.

No actual GPU authority/fence/physical return/settlement or parent/root teardown.
"""

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import pytest
import test_runtime_gpu_current as f
import test_runtime_gpu_owned as o
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_current as current
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_gpu_owned_graph import restore_owned_graph
from gpu_platform_evidence import canonical, digest
from runtime_gpu_reference_fixture import retained as s1_retained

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
retained = o.retained


@pytest.fixture
def setup(prepared, tmp_path, monkeypatch):
    gen = f.setup.__wrapped__(prepared, tmp_path, monkeypatch)
    s = next(gen)
    installation = s["installation"]
    j, plan = s1_retained(
        tmp_path,
        installation.target.scope,
        installation.controller,
        init=installation.manager.original,
    )
    creator = identity(j.host_read()["operations"]["creator"]["response"]["controller"])
    s["reader"].close()
    s["flags"]["controller"] = creator
    s["runtime"].owner.creator_identity = creator
    s["runtime"].host.plan = plan
    from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

    s["runtime"].admission = OriginalGPUHostAdmission(s["runtime"])
    s["runtime"].owner.gpu_host_admission = s["runtime"].owner.gpu_host_admission_pin = s[
        "runtime"
    ].admission
    s["installation"] = replace(installation, controller=creator)
    s["original_daemon_sha256"] = identity(
        j.host_read()["operations"]["daemon"]["response"]["daemon"]
    ).sha256

    class Held:
        def __init__(self, original):
            assert original == creator
            self.closed = False
            s["flags"]["handles"].append(self)

        def inspect(self):
            assert not self.closed
            return s["flags"]["controller"]

        def close(self):
            self.closed = True

    monkeypatch.setattr(current, "KernelProcessHandle", Held)
    s["reader"] = current.InstalledGPUCurrent(
        s["installation"], s["runtime"], s["lease"], original_shim=s["deadline"]["shim"]
    )
    s["factory"]["current_reader"] = s["reader"]
    s["root_majors"] = tuple(
        sorted(
            {
                n.major
                for n in s["bundle"].gpu_spec.mapping.nodes
                if n.path.startswith("/dev/nvidia")
            }
        )
    )
    s["s1"], s["host_plan"] = j, plan
    try:
        yield s
    finally:
        j.close()
        try:
            next(gen)
        except StopIteration:
            pass


def original_reference(directory, receipt):
    from gpu_platform_agent.runtime_dispatch_journal import binding
    from gpu_platform_agent.runtime_gpu_host_references import PROFILE

    body, _, native, plan = bootstrap.load(directory, receipt)
    return dict(
        profile=PROFILE,
        directory=directory,
        directory_pin=body["directory_pin"],
        bootstrap_sha256=receipt,
        binding=binding(native.target, native.custody_sha256),
        public_key=body["public_key"],
        plan_sha256=plan.sha256,
    )


@pytest.fixture
def members(retained, tmp_path):
    """Explicit second ORIGINAL signed fixture journal, not product adoption.

    Harmless native root/ELF are shared, as is the original root BPF boundary.
    The second member has no root-install history; the product must borrow A's.
    """
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_agent.oci_deadline import OCIDeadline
    from gpu_platform_agent.runtime_dispatch_journal import binding
    from gpu_platform_agent.runtime_permission_reader import reference
    from gpu_platform_agent.scoped_runc import DirectoryPin, ScopedRunc, opened
    from gpu_platform_agent.systemd_deadline import DeadlinePlan
    from gpu_platform_evidence import runtime_dispatch as contract
    from gpu_platform_evidence.boundary_events import signed

    s = retained
    body, key, original, _ = bootstrap.load(s["directory"], s["receipt"])
    body = copy.deepcopy(body)
    target_b = replace(original.target, container_id=digest("TEST-borrower-original"))
    plan_b = DeadlinePlan(target_b, body["anchor_sha256"], gpu_managed=True)
    spec_b = replace(original.gpu_spec, target_sha256=target_b.sha256)
    native_b = ScopedRunc(
        target_b,
        authority=object(),
        **body["native"],
        root_pin=original.root_pin,
        bundle_pin=original.bundle_pin,
        oci_deadline=OCIDeadline(plan_b, plan_b.anchor_group),
        gpu_spec=spec_b,
        cri=original.cri,
    )
    installation_b = replace(s["s"]["installation"], target=target_b)
    directory = str(tmp_path / "original-borrower-TEST")
    with SignedDispatchJournal(
        directory,
        binding(target_b, native_b.custody_sha256),
        key,
        contract=contract,
        create=True,
        threadsafe=True,
    ) as journal:
        body.update(
            directory=directory,
            directory_pin=asdict(DirectoryPin.capture(directory)),
            target=target_b.record(),
            target_sha256=target_b.sha256,
            plan_sha256=plan_b.sha256,
            custody_sha256=native_b.custody_sha256,
            gpu_spec=spec_b.record(),
            gpu_native_installation=dict(
                installation=installation_b.record(),
                target_sha256=target_b.sha256,
                custody_sha256=native_b.custody_sha256,
                plan_sha256=plan_b.sha256,
                worker_sha256=bootstrap.shim_identity(body).sha256,
            ),
        )
        body["gpu_permissions"]["reference"] = reference(
            target_b, native_b.custody_sha256, spec_b.program
        )
        raw = canonical(signed(key, bootstrap.DOMAIN, body))
        with opened(directory, directory=True) as fd:
            bootstrap.publish(fd, raw)
        assert journal.state().get("gpu_kernel_boundary") is None
    receipt = hashlib.sha256(raw).hexdigest()
    bootstrap.load(directory, receipt)
    s["member_refs"] = [
        original_reference(s["directory"], s["receipt"]),
        original_reference(directory, receipt),
    ]
    s["borrower_directory"] = directory
    return s


def close_inventory(s, refs):
    j, plan = s["s"]["s1"], s["s"]["host_plan"]
    for ref in refs:
        assert j.host_gpu_reference(plan.record(), ref) == "ReferenceDurable"
    inventory = j.host_read()["operations"]["gpu_references"]["response"]
    assert (
        j.host_gpu_reference(plan.record(), expected_inventory_sha256=digest(inventory))
        == "AdmissionClosed"
    )
    s["root_ref"], s["member_refs"] = refs[0], refs
    return s


@pytest.fixture
def shared(members):
    return close_inventory(members, members["member_refs"])


@pytest.fixture
def graph(retained):
    s = retained
    ref = original_reference(s["directory"], s["receipt"])
    return close_inventory(s, [ref])


def restore(s):
    return restore_owned_graph(
        s["s"]["s1"],
        s["s"]["host_plan"],
        actor=s["actor"],
        permission_remotes={
            ref["binding"]["target_sha256"]: s["remote"] for ref in s["member_refs"]
        },
        clock=s["s"]["factory"]["clock"],
    )


def test_exact_original_root_graph_existing_Owned_stage_no_new_authority(graph):
    s = graph
    with restore(s) as g:
        assert len(g.nodes) == 1 and g.root_node is next(iter(g.nodes.values()))
        before = g.root_node.handler.authority.journal.bundle()
        result = g.dispatch_all("kill")
        assert result["original_members"] == 1 and result["member_results"][0]["native_invoked"]
        assert not any(
            result[k]
            for k in (
                "physical_release_verified",
                "settlement_authorized",
                "parent_stopped",
                "root_detached",
            )
        )
        assert (
            g.root_node.handler.authority.journal.bundle()["records"][: len(before["records"])]
            == before["records"]
        )
    assert (
        g.closed and s["s"]["s1"].host_read()["operations"]["gpu_references"]["response"]["closed"]
    )


def test_competing_graph_requires_all_original_flocks_no_partial_yield(graph):
    with restore(graph) as g:
        with pytest.raises(ValueError):
            with restore(graph):
                pytest.fail("competing graph must not acquire root journal")
        assert not g.root_node.handler.authority.closed


def test_borrowed_original_root_all_exact_members_owned_kill_without_root_copy(shared):
    with restore(shared) as g:
        assert len(g.nodes) == 2
        borrower = list(g.nodes.values())[1]
        assert borrower.handler.authority.journal.state().get("gpu_kernel_boundary") is None
        result = g.dispatch_all("kill")
        assert result["original_members"] == 2
        assert all(r["native_invoked"] for r in result["member_results"])
        assert borrower.handler.authority.journal.state().get("gpu_kernel_boundary") is None
        assert not result["physical_release_verified"] and not result["settlement_authorized"]
    assert Path(shared["borrower_directory"], bootstrap.NAME).exists()


def test_all_member_central_owned_masks_checked_before_first_native_effect(shared):
    s = shared
    with restore(s) as g:
        inspect = s["remote"].inspect
        borrower = list(g.nodes)[1]
        s["remote"].inspect = lambda ref, *args: (
            inspect(ref, *args)
            | ({"permission_current": False} if ref["target_sha256"] == borrower else {})
        )
        before = [n.handler.authority.journal.bundle() for n in g.nodes.values()]
        with pytest.raises(ValueError):
            g.dispatch_all("kill")
        assert before == [n.handler.authority.journal.bundle() for n in g.nodes.values()]
        assert not Path(g.root_node.handler.native.root, "calls").exists()


def test_revocation_after_first_receipt_preserves_it_without_dispatching_second(shared):
    s = shared
    with restore(s) as g:
        root = g.root_node
        original = root.dispatch
        inspect = s["remote"].inspect

        def revoke(query):
            result = original(query)
            s["remote"].inspect = lambda ref, *args: (
                inspect(ref, *args) | {"ownership_current": False}
            )
            return result

        root.dispatch = revoke
        with pytest.raises(ValueError):
            g.dispatch_all("kill")
        assert root.handler.authority.journal.state()["operations"]["kill"]["exit_code"] == 0
        borrower = list(g.nodes.values())[1]
        assert "kill" not in borrower.handler.authority.journal.state()["operations"]
        s["remote"].inspect = inspect
        root.dispatch = original
    with restore(s) as g:
        results = g.dispatch_all("kill")["member_results"]
        assert [r["native_invoked"] for r in results] == [False, True]


def test_shared_competitors_then_whole_actor_restart_replays_original_receipts(shared):
    with restore(shared) as g:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: g.dispatch_all("kill"), range(8)))
        assert sum(r["native_invoked"] for x in results for r in x["member_results"]) == 2
        histories = [n.handler.authority.journal.bundle() for n in g.nodes.values()]
    with restore(shared) as g:
        assert not any(r["native_invoked"] for r in g.dispatch_all("kill")["member_results"])
        assert histories == [n.handler.authority.journal.bundle() for n in g.nodes.values()]


def test_first_original_unknown_stops_graph_and_restart_never_retries(shared):
    with restore(shared) as g:
        j = g.root_node.handler.authority.journal
        append = j.append

        def loss(kind, *args):
            if kind == "Receipt":
                raise OSError("TEST native receipt publication loss")
            return append(kind, *args)

        j.append = loss
        with pytest.raises(ValueError):
            g.dispatch_all("kill")
        j.append = append
        assert j.state()["operations"]["kill"]["exit_code"] is None
        histories = [n.handler.authority.journal.bundle() for n in g.nodes.values()]
        native_root = g.root_node.handler.native.root
    with restore(shared) as g:
        with pytest.raises(ValueError):
            g.dispatch_all("kill")
        assert histories == [n.handler.authority.journal.bundle() for n in g.nodes.values()]
    assert Path(native_root, "calls").read_text().splitlines() == ["kill"]


@pytest.mark.parametrize(
    "operation",
    ["create", "start", "device-allow", "deadline-anchor", "deadline-timer", "deadline-helper"],
)
def test_closed_graph_never_grants_new_admission(shared, operation):
    with restore(shared) as g:
        before = [n.handler.authority.journal.bundle() for n in g.nodes.values()]
        with pytest.raises(ValueError):
            g.dispatch_all(operation)
        assert before == [n.handler.authority.journal.bundle() for n in g.nodes.values()]


@pytest.mark.parametrize("mapping", ["missing", "extra", "not-dict"])
def test_exact_all_remotes_required_before_any_member_flock(shared, mapping):
    remotes = {r["binding"]["target_sha256"]: shared["remote"] for r in shared["member_refs"]}
    if mapping == "missing":
        remotes.pop(next(reversed(remotes)))
    elif mapping == "extra":
        remotes["f" * 64] = shared["remote"]
    else:
        remotes = list(remotes.items())
    with pytest.raises(ValueError):
        with restore_owned_graph(
            shared["s"]["s1"],
            shared["s"]["host_plan"],
            actor=shared["actor"],
            permission_remotes=remotes,
            clock=shared["s"]["factory"]["clock"],
        ):
            pytest.fail("incomplete/remapped remote set")
    with restore(shared) as g:
        assert len(g.nodes) == 2


def test_borrower_without_exact_retained_graph_never_discovers_root(members):
    from gpu_platform_agent.runtime_gpu_node import restore_owned

    ref = members["member_refs"][1]
    with pytest.raises(ValueError):
        with restore_owned(
            ref["directory"],
            ref["bootstrap_sha256"],
            actor=members["actor"],
            permission_remote=members["remote"],
            clock=members["s"]["factory"]["clock"],
        ):
            pytest.fail("no root journal adoption")


def test_open_inventory_not_a_complete_owned_graph(members):
    j, plan = members["s"]["s1"], members["s"]["host_plan"]
    for ref in members["member_refs"]:
        j.host_gpu_reference(plan.record(), ref)
    members["root_ref"] = members["member_refs"][0]
    with pytest.raises(ValueError):
        with restore(members):
            pytest.fail("unclosed admission")


@pytest.mark.parametrize("retained", ["program"], indirect=True)
def test_borrower_cannot_complete_original_unknown_root_ready(shared):
    with pytest.raises(ValueError):
        with restore(shared):
            pytest.fail("borrowed root requires original Ready receipt")


@pytest.mark.parametrize(
    "loss",
    [
        "actor-birth",
        "PID1-birth",
        "program-time",
        "root-inode",
        "members-mapping",
        "root-reference",
    ],
)
def test_shared_slow_original_root_loss_never_dispatches_or_repins(shared, loss):
    s = shared
    with restore(s) as g:
        before = [n.handler.authority.journal.bundle() for n in g.nodes.values()]
        reader = g.root_node.handler.authority.gpu_installation_reader

        def mutate():
            s["flags"]["root_hook"] = lambda: None
            if loss == "actor-birth":
                s["flags"]["controller"] = replace(
                    s["actor"], start_ticks=s["actor"].start_ticks + 1
                )
            elif loss == "PID1-birth":
                s["flags"]["init"] = replace(
                    s["flags"]["init"], start_ticks=s["flags"]["init"].start_ticks + 1
                )
            elif loss == "program-time":
                reader.program = replace(
                    reader.program, load_time_ns=reader.program.load_time_ns + 1
                )
            elif loss == "root-inode":
                s["flags"]["root_live"] = False
            elif loss == "members-mapping":
                from types import MappingProxyType

                g.nodes = MappingProxyType(dict(g.nodes))
            else:
                g.root_node = list(g.nodes.values())[1]

        s["flags"]["root_hook"] = mutate
        with pytest.raises(ValueError):
            g.dispatch_all("kill")
        assert before == [n.handler.authority.journal.bundle() for n in g.nodes.values()]
        assert not Path(reader.native.root, "calls").exists()


@pytest.mark.parametrize("member", [0, 1])
def test_missing_exact_original_raw_after_restore_never_omitted(shared, member):
    with restore(shared) as g:
        path = Path(shared["member_refs"][member]["directory"], bootstrap.NAME)
        raw = path.read_bytes()
        path.rename(path.with_suffix(".retained"))
        try:
            with pytest.raises(ValueError):
                g.dispatch_all("kill")
            assert not Path(g.root_node.handler.native.root, "calls").exists()
        finally:
            path.with_suffix(".retained").rename(path)
        assert path.read_bytes() == raw


def test_second_original_flock_conflict_closes_only_candidate_root_and_can_restore(shared):
    from gpu_platform_agent.boundary_journal import SignedDispatchJournal
    from gpu_platform_evidence import runtime_dispatch as contract

    ref = shared["member_refs"][1]
    _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    with SignedDispatchJournal(
        ref["directory"], ref["binding"], key, contract=contract
    ) as retained_owner:
        before = retained_owner.bundle()
        with pytest.raises(ValueError):
            with restore(shared):
                pytest.fail("must acquire ALL original flocks before yielding")
        assert retained_owner.bundle() == before
        assert not retained_owner.lock.closed
    with restore(shared) as g:
        assert len(g.nodes) == 2


def test_shared_s1_snapshot_change_during_original_kernel_io_never_cached_positive(shared):
    with restore(shared) as g:
        before = [n.handler.authority.journal.bundle() for n in g.nodes.values()]

        def mutate():
            shared["flags"]["root_hook"] = lambda: None
            g.snapshot["operations"]["gpu_references"]["response"]["closed"] = False

        shared["flags"]["root_hook"] = mutate
        with pytest.raises(ValueError):
            g.dispatch_all("kill")
        assert before == [n.handler.authority.journal.bundle() for n in g.nodes.values()]
