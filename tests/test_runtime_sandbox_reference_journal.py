"""Real original S1 SQLite CAS/hash history; synthetic references, no rights."""

import copy
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
import test_runtime_gpu_host_references as gpu
from gpu_platform_agent.runtime_sandbox_host_reference import PROFILE, event

graph = gpu.graph


def ref(graph):
    value = gpu.ref(graph)
    value["profile"] = PROFILE
    creator = graph[0].host_read()["operations"]["creator"]["response"]["controller"]
    value["creator_sha256"] = gpu.ShimIdentity(
        **(creator | {"namespaces": tuple(tuple(n) for n in creator["namespaces"])})
    ).sha256
    return value


@pytest.mark.parametrize(
    "field", ["node", "boot", "creator", "path", "mode", "inode", "profile", "shape", "extra"]
)
def test_initial_invalid_reference_rolls_back_same_store(graph, field):
    j, plan = graph
    value = ref(graph)
    if field in {"node", "boot"}:
        value["binding"]["node_uid" if field == "node" else "boot_id"] = str(uuid4())
    elif field == "creator":
        value["creator_sha256"] = "e" * 64
    elif field == "path":
        value["directory"] = "/tmp/../foreign"
    elif field == "mode":
        value["directory_pin"]["mode"] = 0o40755
    elif field == "inode":
        value["directory_pin"]["inode"] = True
    elif field == "profile":
        value["profile"] = gpu.PROFILE
    elif field == "shape":
        value.pop("public_key")
    else:
        value["permissions"] = True
    before = j.host_read()
    with pytest.raises(ValueError):
        j.host_sandbox_reference(plan.record(), value)
    assert j.host_read() == before


def test_32_first_publish_competitors_one_original_CAS_event(graph):
    j, plan = graph
    value = ref(graph)
    barrier = Barrier(8)
    before = j.c.execute("SELECT count(*) FROM events").fetchone()[0]

    def worker(index):
        if index < 8:
            barrier.wait(timeout=10)
        return j.host_sandbox_reference(plan.record(), value)

    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = list(pool.map(worker, range(32)))
    assert answers.count("ReferenceDurable") == 1 and answers.count("AlreadyRecorded") == 31
    assert j.c.execute("SELECT count(*) FROM events").fetchone()[0] == before + 1
    assert j.host_read()["operations"]["sandbox_reference"]["response"] == value


def test_two_conflicting_first_publishers_never_overwrite(graph):
    j, plan = graph
    a = ref(graph)
    b = a | {"bootstrap_sha256": "f" * 64}
    barrier = Barrier(2)

    def worker(value):
        barrier.wait(timeout=10)
        try:
            return j.host_sandbox_reference(plan.record(), value)
        except ValueError:
            return "Conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        answers = list(pool.map(worker, [a, b]))
    assert sorted(answers) == ["Conflict", "ReferenceDurable"]
    assert j.host_read()["operations"]["sandbox_reference"]["response"] in (a, b)


@pytest.mark.parametrize("recorded", [False, True])
def test_closed_GPU_cutoff_denies_new_reference_but_exact_replay_is_only_metadata(graph, recorded):
    j, plan = graph
    value = ref(graph)
    if recorded:
        j.host_sandbox_reference(plan.record(), value)
    gpu.record(graph, gpu.ref(graph))
    j.host_gpu_reference(plan.record(), expected_inventory_sha256=gpu.digest(gpu.inventory(graph)))
    before = j.host_read()
    if recorded:
        assert j.host_sandbox_reference(plan.record(), value) == "AlreadyRecorded"
    else:
        with pytest.raises(ValueError):
            j.host_sandbox_reference(plan.record(), value)
    assert j.host_read() == before
    assert not before["physical_release_verified"] and not before["settlement_authorized"]


@pytest.mark.parametrize("recorded", [False, True])
def test_daemon_stop_cutoff_never_reopens_original_admission(graph, recorded):
    j, plan = graph
    value = ref(graph)
    if recorded:
        j.host_sandbox_reference(plan.record(), value)
    request = j.host_read()["operations"]["daemon"]["request"]
    j.host_daemon_event(plan.record(), request, "HostDaemonStopIntent")
    before = j.host_read()
    if recorded:
        assert j.host_sandbox_reference(plan.record(), value) == "AlreadyRecorded"
    else:
        with pytest.raises(ValueError):
            j.host_sandbox_reference(plan.record(), value)
    assert j.host_read() == before


@pytest.mark.parametrize("phase", ["before-daemon", "creator-stop", "wrong-plan"])
def test_event_replay_rejects_illegal_lifecycle_and_foreign_installation(graph, phase):
    j, plan = graph
    host = copy.deepcopy(j.host_read()["operations"])
    value = dict(phase="HostSandboxReference", plan=plan.record(), reference=ref(graph))
    if phase == "before-daemon":
        host.pop("daemon")
    elif phase == "creator-stop":
        host["creator_stop"] = {"plan": plan.record(), "response": None}
    else:
        value["plan"]["attempt_id"] = str(uuid4())
    with pytest.raises(ValueError):
        event(value, host, j.header)


def test_recreated_journal_inode_and_forked_writer_rejected(graph, monkeypatch):
    j, plan = graph
    value = ref(graph)
    before = j.host_read()
    with monkeypatch.context() as m:
        m.setattr(j, "origin_pid", os.getpid() + 1)
        with pytest.raises(ValueError):
            j.host_sandbox_reference(plan.record(), value)
    with monkeypatch.context() as m:
        original = j._file_pin()
        m.setattr(j, "_file_pin", lambda: ("TEST different inode", *original))
        with pytest.raises(ValueError):
            j.host_sandbox_reference(plan.record(), value)
    assert j.host_read() == before
