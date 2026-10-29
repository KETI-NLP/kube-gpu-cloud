"""Actual retained SQLite/bootstrap/key/ELF; host/PID1/BPF positives TEST only.

No actual GPU authority, root detach, physical return, settlement or pilot write.
"""

import copy
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
import test_runtime_gpu_host_prepare_native as n
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_references import (
    PROFILE,
    capture,
    verify_inventory,
)
from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope
from gpu_platform_evidence.runtime_dispatch import PROFILE as BINDING_PROFILE
from runtime_gpu_reference_fixture import retained

target = n.target
elf = n.elf
native_setup = n.native_setup
native_os = n.native_os
head = n.head
handler_setup = n.handler_setup
gpu_setup = n.gpu_setup
image_native = n.image_native
inputs = n.inputs
prepared = n.prepared
setup = n.setup
native = n.native


@pytest.fixture
def graph(tmp_path):
    scope = NodeScope(*(str(uuid4()) for _ in range(3)))
    journal, plan = retained(tmp_path, scope, ShimIdentity.inspect_kernel(os.getpid()))
    try:
        yield journal, plan
    finally:
        journal.close()


def ref(g, index=1):
    journal, _ = g
    return dict(
        profile=PROFILE,
        directory=f"/tmp/TEST-retained-member-{index}",
        directory_pin=dict(device=17, inode=1000 + index, owner=os.getuid(), mode=0o40700),
        bootstrap_sha256="a" * 64,
        public_key="b" * 64,
        plan_sha256="c" * 64,
        binding=dict(
            profile=BINDING_PROFILE,
            target_sha256=digest(index),
            custody_sha256="d" * 64,
            **{k: journal.header[k] for k in ("cluster_uid", "node_uid", "boot_id")},
        ),
    )


def record(g, value):
    return g[0].host_gpu_reference(g[1].record(), value)


@pytest.mark.parametrize("threaded", [False, True])
def test_cutoff_full_head_CAS_before_effect_even_if_inventory_unchanged(graph, threaded):
    j, plan = graph
    record(graph, ref(graph))
    old = j.host_read()["event_head"]
    request = j.host_read()["operations"]["daemon"]["request"]
    j.host_daemon_event(plan.record(), request, "HostDaemonStopIntent")
    current = j.host_read()

    def stale():
        return j.host_gpu_reference(
            plan.record(),
            expected_inventory_sha256=digest(inventory(graph)),
            expected_head=old,
        )

    with pytest.raises(ValueError, match="S1GPUReferenceHeadChanged"):
        if threaded:
            with ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(stale).result()
        else:
            stale()
    assert j.host_read() == current
    assert (
        j.host_gpu_reference(
            plan.record(),
            expected_inventory_sha256=digest(inventory(graph)),
            expected_head=current["event_head"],
        )
        == "AdmissionClosed"
    )


def inventory(g):
    return g[0].host_read()["operations"]["gpu_references"]["response"]


def test_complete_ordered_inventory_original_root_restart_no_discovery(graph):
    j, plan = graph
    a, b = ref(graph), ref(graph, 2)
    assert record(graph, a) == "ReferenceDurable"
    assert record(graph, b) == "ReferenceDurable"
    assert record(graph, a) == "AlreadyRecorded"
    expected = dict(root=a, members=[a, b], closed=False)
    assert inventory(graph) == expected
    with S1InstallJournalView(j) as reopened:
        state = reopened.host_read()
        assert state["operations"]["gpu_references"]["response"] == expected
        assert not any(
            state[k]
            for k in (
                "allocation_authority_verified",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
        assert not state["unknown_request_outcome"]
        assert reopened.host_gpu_reference(plan.record(), b) == "AlreadyRecorded"


class S1InstallJournalView:
    def __init__(self, j, *, read_only=False):
        self.j = S1InstallJournal(**j.read_view_args, read_only=read_only)

    def __enter__(self):
        return self.j

    def __exit__(self, *_):
        self.j.close()


@pytest.mark.parametrize(
    "field",
    ["bootstrap_sha256", "public_key", "plan_sha256", "directory", "directory_pin", "binding"],
)
def test_same_target_cannot_rebind_original_reference(graph, field):
    a = ref(graph)
    record(graph, a)
    changed = copy.deepcopy(a)
    if field == "directory":
        changed[field] += "-other"
    elif field == "directory_pin":
        changed[field]["inode"] += 99
    elif field == "binding":
        changed[field]["custody_sha256"] = "e" * 64
    else:
        changed[field] = "e" * 64
    before = graph[0].host_read()
    with pytest.raises(ValueError):
        record(graph, changed)
    assert graph[0].host_read() == before


@pytest.mark.parametrize("change", ["node", "boot", "path", "mode", "inode", "shape", "extra"])
def test_invalid_foreign_or_replacement_reference_no_event(graph, change):
    a = ref(graph)
    if change in {"node", "boot"}:
        a["binding"][change + ("_uid" if change == "node" else "_id")] = str(uuid4())
    elif change == "path":
        a["directory"] = "/tmp/../foreign"
    elif change == "mode":
        a["directory_pin"]["mode"] = 0o40777
    elif change == "inode":
        a["directory_pin"]["inode"] = True
    elif change == "shape":
        a.pop("public_key")
    else:
        a["physical_release_verified"] = True
    before = graph[0].host_read()
    with pytest.raises(ValueError):
        record(graph, a)
    assert graph[0].host_read() == before


def test_same_member_32_workers_only_one_existing_store_event(graph):
    barrier = Barrier(8)
    before = graph[0].c.execute("SELECT count(*) FROM events").fetchone()[0]

    def worker(index):
        if index < 8:
            barrier.wait(timeout=10)
        return record(graph, ref(graph))

    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(worker, range(32)))
    assert values.count("ReferenceDurable") == 1 and values.count("AlreadyRecorded") == 31
    assert graph[0].c.execute("SELECT count(*) FROM events").fetchone()[0] == before + 1
    assert inventory(graph)["members"] == [ref(graph)]


def test_closure_CAS_race_and_restart_never_silently_reopens(graph):
    record(graph, ref(graph))
    old = digest(inventory(graph))
    record(graph, ref(graph, 2))
    before = graph[0].host_read()
    with pytest.raises(ValueError):
        graph[0].host_gpu_reference(graph[1].record(), expected_inventory_sha256=old)
    assert graph[0].host_read() == before
    current = digest(inventory(graph))
    assert (
        graph[0].host_gpu_reference(graph[1].record(), expected_inventory_sha256=current)
        == "AdmissionClosed"
    )
    assert inventory(graph)["closed"]
    with S1InstallJournalView(graph[0]) as restarted:
        assert (
            restarted.host_gpu_reference(graph[1].record(), expected_inventory_sha256=current)
            == "AlreadyRecorded"
        )
        with pytest.raises(ValueError):
            restarted.host_gpu_reference(graph[1].record(), ref(graph, 3))
        with pytest.raises(ValueError):
            restarted.host_gpu_reference(graph[1].record(), ref(graph))


def test_worker_close_competes_with_registration_serialized_not_omitted(graph):
    record(graph, ref(graph))
    expected = digest(inventory(graph))
    barrier = Barrier(2)

    def worker(close):
        barrier.wait(timeout=10)
        try:
            return graph[0].host_gpu_reference(
                graph[1].record(),
                None if close else ref(graph, 2),
                expected_inventory_sha256=expected if close else None,
            )
        except ValueError:
            return "Rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(worker, (False, True)))
    assert result in (["ReferenceDurable", "Rejected"], ["Rejected", "AdmissionClosed"])
    state = inventory(graph)
    assert len(state["members"]) == (1 if state["closed"] else 2)


def test_readonly_or_original_view_drift_cannot_write(graph):
    j, plan = graph
    with S1InstallJournalView(j, read_only=True) as reader:
        with pytest.raises(ValueError, match="ReadOnly"):
            reader.host_gpu_reference(plan.record(), ref(graph))
    j.read_view_args["attempt_id"] = str(uuid4())
    with pytest.raises(ValueError, match="ReadViewChanged"):
        record(graph, ref(graph))


def test_append_failure_rolls_back_same_existing_store(graph, monkeypatch):
    j, _ = graph
    before = j.host_read()
    append = j._append

    def loss(*args):
        append(*args)
        raise OSError("TEST loss before transaction commit")

    monkeypatch.setattr(j, "_append", loss)
    with pytest.raises(OSError):
        record(graph, ref(graph))
    assert j.host_read() == before and not j.c.in_transaction


def test_actual_signed_member_reference_before_any_root_or_deadline_effect(native, monkeypatch):
    s = native.s
    before = s.node.handler.authority.journal.bundle()
    original = native.runtime._install_boundary

    def effect(*args, **kwargs):
        refs = verify_inventory(native.runtime.host.journal, native.runtime.host.plan)
        assert len(refs["members"]) == 1 and refs["root"] == refs["members"][0]
        assert refs["root"]["bootstrap_sha256"] == s.receipt
        assert s.node.handler.authority.journal.bundle() == before
        return original(*args, **kwargs)

    monkeypatch.setattr(native.runtime, "_install_boundary", effect)
    # The second configure call occurs after effects, so only examine first call.
    calls = []

    def once(*args, **kwargs):
        calls.append(True)
        return effect(*args, **kwargs) if len(calls) == 1 else original(*args, **kwargs)

    monkeypatch.setattr(native.runtime, "_install_boundary", once)
    n.invoke(native)
    assert len(calls) == 2
    assert not verify_inventory(native.runtime.host.journal, native.runtime.host.plan)["closed"]


@pytest.mark.parametrize("loss", ["wrong-receipt", "bootstrap", "key", "native-root"])
def test_original_raw_reference_loss_rejects_before_first_effect(native, loss):
    s = native.s
    if loss == "wrong-receipt":
        receipt = "f" * 64
    else:
        receipt = s.receipt
        body = __import__("gpu_platform_agent.runtime_bootstrap", fromlist=["load"]).load(
            str(s.node.handler.authority.journal.directory), receipt
        )[0]
        if loss == "bootstrap":
            Path(body["directory"], "runtime-bootstrap.json").rename(
                Path(body["directory"], "retained-TEST-bootstrap")
            )
        elif loss == "key":
            Path(body["key_file"]).rename(Path(body["key_file"] + ".retained-TEST"))
        else:
            Path(body["native"]["root"]).rename(Path(body["native"]["root"] + ".retained-TEST"))
    before = native.runtime.host.journal.host_read()
    with pytest.raises((ValueError, OSError)):
        native.runtime.prepare_native(
            s.node, s.lease, s.installer.policy, caller_scope=native.scope, bootstrap_sha256=receipt
        )
    assert native.runtime.host.journal.host_read() == before
    assert not s.calls and not s.owner.gpu_claims


def test_lost_reference_append_reply_retains_inventory_no_GPU_effect(native, monkeypatch):
    j = native.runtime.host.journal
    original = j.host_gpu_reference

    def lost(*args, **kwargs):
        original(*args, **kwargs)
        raise OSError("TEST lost metadata commit reply")

    monkeypatch.setattr(j, "host_gpu_reference", lost)
    with pytest.raises(OSError):
        n.invoke(native)
    assert len(j.host_read()["operations"]["gpu_references"]["response"]["members"]) == 1
    assert not native.s.calls and not native.s.owner.gpu_claims
    monkeypatch.setattr(j, "host_gpu_reference", original)
    # This retries only idempotent metadata, never an uncertain GPU effect.
    assert (
        original(native.runtime.host.plan.record(), capture(native.s.node, native.s.receipt))
        == "AlreadyRecorded"
    )


def test_current_reference_recheck_rejects_IO_loss_after_durable_metadata(native, monkeypatch):
    j = native.runtime.host.journal
    original = j.host_gpu_reference
    root = Path(native.s.node.handler.native.root)

    def loss(*args, **kwargs):
        result = original(*args, **kwargs)
        root.rename(Path(str(root) + ".retained-TEST"))
        return result

    monkeypatch.setattr(j, "host_gpu_reference", loss)
    with pytest.raises((ValueError, OSError)):
        n.invoke(native)
    assert len(j.host_read()["operations"]["gpu_references"]["response"]["members"]) == 1
    assert not native.s.calls


def test_no_adoption_or_omission_when_raw_inventory_member_missing(native):
    j, plan = native.runtime.host.journal, native.runtime.host.plan
    value = capture(native.s.node, native.s.receipt)
    assert j.host_gpu_reference(plan.record(), value) == "ReferenceDurable"
    raw = Path(value["directory"], "runtime-bootstrap.json")
    raw.rename(raw.with_name("retained-TEST-bootstrap"))
    before = j.host_read()
    with pytest.raises((ValueError, OSError)):
        verify_inventory(j, plan)
    assert j.host_read() == before


def test_inventory_verification_never_caches_positive_across_IO(native, monkeypatch):
    from gpu_platform_agent import runtime_bootstrap as bootstrap

    j, plan = native.runtime.host.journal, native.runtime.host.plan
    value = capture(native.s.node, native.s.receipt)
    j.host_gpu_reference(plan.record(), value)
    original = bootstrap.load

    def changed(*args):
        result = original(*args)
        j.host_gpu_reference(
            plan.record(),
            expected_inventory_sha256=digest(
                j.host_read()["operations"]["gpu_references"]["response"]
            ),
        )
        return result

    monkeypatch.setattr(bootstrap, "load", changed)
    with pytest.raises(ValueError):
        verify_inventory(j, plan)
    assert j.host_read()["operations"]["gpu_references"]["response"]["closed"]
