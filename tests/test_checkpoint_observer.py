import base64
import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform_agent.checkpoint_reader import CheckpointReader
from gpu_platform_agent.device_checkpoint_collector import collect, failed
from gpu_platform_agent.node_journal import NodeJournal, write_new
from gpu_platform_agent.node_observer import main
from gpu_platform_evidence import canonical, device_observation, digest, generate, node_observation
from gpu_platform_evidence import checkpoint_observation as contract
from gpu_platform_evidence.device_checkpoint import (
    FORMAT,
    MAX_WIRE,
    checksum,
    decode,
    encode,
    hash_input,
    project,
)
from gpu_platform_evidence.serving import verify as serving_verify
from test_device_observer import (
    GPU,
    OTHER_GPU,
    Snapshot,
)
from test_device_observer import (
    observation as device_fixture,
)
from test_device_observer import (
    rpc as device_rpc,
)
from test_node_observer import NOW, Identity, Runtime
from test_node_observer import observation as runtime_fixture

# Register imported fixture dependencies without copying synthetic runtime data.
observation = device_fixture
runtime_observation = runtime_fixture
rpc = device_rpc
vectors = json.loads(Path("tests/fixtures/device-checkpoint-vectors.json").read_text())["vectors"]


def wire(data):
    return encode(canonical({"Data": data, "Checksum": checksum(data)}))


def data_for(binding):
    target = binding["device"]["runtime"]
    return {
        "PodDeviceEntries": [
            {
                "PodUID": target["pod_uid"],
                "ContainerName": target["container_name"],
                "ResourceName": "nvidia.com/gpu",
                "DeviceIDs": {"-1": [GPU]},
                "AllocResp": base64.b64encode(b"private allocator response").decode(),
            }
        ],
        "RegisteredDevices": {"nvidia.com/gpu": [GPU]},
    }


@pytest.fixture
def checkpoint_sample(observation):
    binding, raw = observation
    scope = {"device": binding, "checkpoint_format": FORMAT, "kubelet_version": "v1.35.5+rke2r2"}
    value = wire(data_for(scope))
    return scope, {
        "error": None,
        "device": raw,
        "checkpoint_before": value,
        "checkpoint_after": value,
        "kubelet_before": scope["kubelet_version"],
        "kubelet_after": scope["kubelet_version"],
    }


@pytest.mark.parametrize("vector", vectors, ids=lambda v: str(v["case"]))
def test_python_checksum_matches_unmodified_upstream_go(vector):
    value = vector["checkpoint"]
    assert hash_input(value["Data"]) == vector["hash_input"]
    assert checksum(value["Data"]) == value["Checksum"]
    assert decode(encode(canonical(value))) == value
    # JSON key order and insignificant whitespace are not part of the Go checksum.
    reordered = {"Checksum": value["Checksum"], "Data": dict(reversed(list(value["Data"].items())))}
    assert decode(encode(json.dumps(reordered, indent=3).encode())) == value


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate-json",
        "unknown-root",
        "unknown-data",
        "unknown-entry",
        "bool-checksum",
        "float-checksum",
        "negative-checksum",
        "bad-checksum",
        "invalid-uid",
        "duplicate-entry",
        "duplicate-id",
        "alias-numa",
        "negative-numa",
        "huge-numa",
        "invalid-base64",
        "noncanonical-base64",
        "oversize-response",
        "wrong-type",
        "bad-device",
        "invalid-json",
    ],
)
def test_checkpoint_format_or_corruption_rejected(checkpoint_sample, mutation):
    binding, _ = checkpoint_sample
    value = {"Data": data_for(binding), "Checksum": 0}
    entry = value["Data"]["PodDeviceEntries"][0]
    value["Checksum"] = checksum(value["Data"])
    if mutation == "duplicate-json":
        blob = canonical(value).decode().replace('"Checksum":', '"Checksum":1,"Checksum":')
    elif mutation == "invalid-json":
        blob = "not JSON"
    else:
        if mutation == "unknown-root":
            value["Version"] = 2
        elif mutation == "unknown-data":
            value["Data"]["Version"] = 2
        elif mutation == "unknown-entry":
            entry["StartedAt"] = NOW
        elif mutation == "bool-checksum":
            value["Checksum"] = True
        elif mutation == "float-checksum":
            value["Checksum"] = float(value["Checksum"])
        elif mutation == "negative-checksum":
            value["Checksum"] = -1
        elif mutation == "bad-checksum":
            value["Checksum"] ^= 1
        elif mutation == "invalid-uid":
            entry["PodUID"] = "fake"
        elif mutation == "duplicate-entry":
            value["Data"]["PodDeviceEntries"].append(copy.deepcopy(entry))
        elif mutation == "duplicate-id":
            entry["DeviceIDs"]["-1"].append(GPU)
        elif mutation == "alias-numa":
            entry["DeviceIDs"] = {"01": [GPU]}
        elif mutation == "negative-numa":
            entry["DeviceIDs"] = {"-2": [GPU]}
        elif mutation == "huge-numa":
            entry["DeviceIDs"] = {str(2**63): [GPU]}
        elif mutation == "invalid-base64":
            entry["AllocResp"] = "?"
        elif mutation == "noncanonical-base64":
            entry["AllocResp"] = "Zh=="
        elif mutation == "oversize-response":
            entry["AllocResp"] = base64.b64encode(b"x" * 65537).decode()
        elif mutation == "wrong-type":
            entry["DeviceIDs"] = []
        elif mutation == "bad-device":
            entry["DeviceIDs"] = {"-1": ["GPU contains whitespace"]}
        blob = json.dumps(value)
    with pytest.raises(ValueError):
        decode(encode(blob.encode()))


def test_wire_size_and_base64_bounds():
    for value in (b"", b"x" * (MAX_WIRE + 1)):
        with pytest.raises(ValueError):
            encode(value)
    for value in ("?", "Zh==", "eA==" * MAX_WIRE):
        with pytest.raises(ValueError):
            decode(value)


@pytest.mark.parametrize(
    "case,issue",
    [
        ("old-uid", "CheckpointTargetMappingMissingOrChanged"),
        ("foreign-container", "CheckpointDeviceOwnerConflict"),
        ("duplicate-owner", "CheckpointDeviceOwnerConflict"),
        ("foreign-resource", "CheckpointDeviceOwnerConflict"),
        ("empty", "CheckpointTargetMappingMissingOrChanged"),
        ("unregistered", "CheckpointDeviceNotRegistered"),
        ("changed", "CheckpointChangedDuringRead"),
        ("response-changed", "CheckpointChangedDuringRead"),
        ("version", "KubeletVersionChangedOrUnsupported"),
        ("pod-reused", "PodChanged"),
        ("runtime-gap", "DeviceAssociationUnconfirmed"),
    ],
)
def test_stale_or_conflicting_mapping_is_unknown(checkpoint_sample, case, issue):
    binding, raw = checkpoint_sample
    data = data_for(binding)
    entry = data["PodDeviceEntries"][0]
    if case == "old-uid":
        entry["PodUID"] = str(uuid4())
    elif case == "foreign-container":
        entry["ContainerName"] = "other"
    elif case == "duplicate-owner":
        other = copy.deepcopy(entry)
        other["PodUID"] = str(uuid4())
        data["PodDeviceEntries"].append(other)
    elif case == "foreign-resource":
        entry["ResourceName"] = "other/gpu"
    elif case == "empty":
        data["PodDeviceEntries"] = []
    elif case == "unregistered":
        data["RegisteredDevices"] = {}
    elif case == "changed":
        entry["DeviceIDs"] = {"-1": [OTHER_GPU]}
    elif case == "response-changed":
        entry["AllocResp"] = ""
    elif case == "version":
        raw["kubelet_after"] = "v1.36.0"
    elif case == "pod-reused":
        raw["device"]["runtime"]["after"]["pod"]["uid"] = str(uuid4())
    elif case == "runtime-gap":
        raw["device"]["runtime"]["after"]["pod"] = None
    raw["checkpoint_after"] = wire(data)
    result = contract.derive(binding, raw)
    assert result["state"] == "Unknown" and issue in result["issues"]
    assert result["pod_uid_link"] == "Unverified"


def test_multiple_numa_nodes_do_not_double_count_one_device(checkpoint_sample):
    binding, raw = checkpoint_sample
    data = data_for(binding)
    data["PodDeviceEntries"][0]["DeviceIDs"] = {"2": [GPU], "10": [GPU]}
    raw["checkpoint_before"] = raw["checkpoint_after"] = wire(data)
    assert project(raw["checkpoint_before"])["entries"][0]["device_ids"] == [GPU]
    assert contract.derive(binding, raw)["state"] == "UIDAssociationObserved"
    assert "AllocResp" not in canonical(project(raw["checkpoint_before"])).decode()


@pytest.mark.parametrize(
    "fault", ["symlink", "fifo", "oversize", "corrupt", "replacement", "in-place"]
)
def test_local_reader_rejects_unsafe_or_changing_file(
    tmp_path, checkpoint_sample, monkeypatch, fault
):
    _, raw = checkpoint_sample
    path = tmp_path / "checkpoint"
    path.write_bytes(base64.b64decode(raw["checkpoint_before"]))
    if fault == "symlink":
        path.rename(tmp_path / "real")
        path.symlink_to(tmp_path / "real")
    elif fault == "fifo":
        path.unlink()
        os.mkfifo(path)
    elif fault == "oversize":
        path.write_bytes(b"x" * (MAX_WIRE + 1))
    elif fault == "corrupt":
        path.write_text("{}")
    elif fault in {"replacement", "in-place"}:
        original = os.fstat
        calls = 0

        def changed(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                if fault == "replacement":
                    alternate = tmp_path / "replacement"
                    alternate.write_bytes(path.read_bytes())
                    alternate.replace(path)
                else:
                    path.write_bytes(path.read_bytes() + b" ")
            return original(fd)

        monkeypatch.setattr(os, "fstat", changed)
    with pytest.raises((OSError, ValueError)):
        CheckpointReader(path).snapshot()


def test_local_reader_valid_and_explicit_path(tmp_path, checkpoint_sample):
    _, raw = checkpoint_sample
    path = tmp_path / "checkpoint"
    path.write_bytes(base64.b64decode(raw["checkpoint_before"]))
    assert CheckpointReader(path).snapshot() == raw["checkpoint_before"]
    for path in ("relative", "/tmp/../checkpoint"):
        with pytest.raises(ValueError):
            CheckpointReader(path)


class CheckpointIdentity(Identity):
    def kubelet_version(self, binding):
        return "v1.35.5+rke2r2"


def run_collect(binding, raw, **kwargs):
    values = {
        "identity": CheckpointIdentity(raw["device"]["runtime"]),
        "runtime": Runtime(raw["device"]["runtime"]),
        "resources": Snapshot(raw["device"]["podresources_before"]),
        "gpu": Snapshot(raw["device"]["gpu_before"]),
        "checkpoint": Snapshot(raw["checkpoint_before"]),
        "boot": lambda: binding["device"]["runtime"]["boot_id"],
        "clock": lambda: NOW,
    }
    values.update(kwargs)
    return collect(binding, **values)


@pytest.mark.parametrize(
    "fault",
    [
        "checkpoint-offline",
        "checkpoint-corrupt",
        "runtime-offline",
        "long-window",
        "clock-regression",
    ],
)
def test_collector_failure_journals_unknown(checkpoint_sample, fault):
    binding, raw = checkpoint_sample

    class Broken:
        def snapshot(self):
            raise OSError("sensitive error")

        def version(self):
            raise OSError("sensitive error")

    if fault == "checkpoint-offline":
        result = run_collect(binding, raw, checkpoint=Broken())
    elif fault == "checkpoint-corrupt":
        result = run_collect(binding, raw, checkpoint=Snapshot(encode(b"{}")))
    elif fault == "runtime-offline":
        result = run_collect(binding, raw, runtime=Broken())
    elif fault == "long-window":
        ticks = iter([NOW, NOW, NOW, NOW + 31 * 10**9])
        result = run_collect(binding, raw, clock=lambda: next(ticks))
    else:
        ticks = iter([NOW, NOW, NOW, NOW - 1])
        with pytest.raises(ValueError):
            run_collect(binding, raw, clock=lambda: next(ticks))
        return
    assert result[2]["error"] in {"SourceUnavailable", "SourceInvalid", "ObservationTooSlow"}
    assert all(v is None for k, v in result[2].items() if k != "error")


def make_bundle(tmp_path, checkpoint_sample):
    binding, raw = checkpoint_sample
    key, public = generate()
    with NodeJournal(tmp_path / "journal", binding, key, create=True, contract=contract) as journal:
        result = journal.append(run_collect(binding, raw))
        assert result["state"] == "UIDAssociationObserved"
        journal.append((NOW + 1, NOW + 1, failed("SourceUnavailable")))
        bundle = journal.bundle()
    with NodeJournal(tmp_path / "journal", binding, key, contract=contract) as journal:
        assert journal.bundle() == bundle
    return key, public, bundle


def test_durable_uid_history_never_generates_billing_intervals(tmp_path, checkpoint_sample):
    key, public, bundle = make_bundle(tmp_path, checkpoint_sample)
    result = contract.verify_bundle(bundle, checkpoint_sample[0], public)
    assert [h["event"] for h in result["history"]] == ["DevicesSeen", "ObservationGap"]
    assert result["accounting_eligible"] is False and result["release_verified"] is False
    assert all("allocated_at" not in h and "released_at" not in h for h in result["history"])
    assert "private allocator response" not in canonical(result).decode()


def test_response_history_is_scoped_and_replayed_before_disclosure(tmp_path, checkpoint_sample):
    _, public, bundle = make_bundle(tmp_path, checkpoint_sample)
    binding = checkpoint_sample[0]
    head = digest({k: bundle["records"][-1][k] for k in ("body", "signature")})

    def replay():
        return contract.verified_allocation_responses(bundle, binding, public, expected_head=head)

    result = replay()
    first, gap = result["history"]
    assert (
        first["allocation_response_sha256"]
        == hashlib.sha256(b"private allocator response").hexdigest()
    )
    assert gap["allocation_response_sha256"] is None
    assert not result["accounting_eligible"] and not result["release_verified"]
    assert "private allocator response" not in str(result)
    bundle["records"][0]["raw"]["checkpoint_after"] = wire(
        {"PodDeviceEntries": [], "RegisteredDevices": {}}
    )
    with pytest.raises(ValueError):
        replay()


@pytest.mark.parametrize(
    "fault",
    [
        "checkpoint",
        "result",
        "head",
        "order",
        "gap",
        "epoch",
        "usage",
        "release",
        "future-runtime",
        "source-key",
    ],
)
def test_signed_checkpoint_evidence_tampering_rejected(tmp_path, checkpoint_sample, fault):
    key, public, bundle = make_bundle(tmp_path, checkpoint_sample)
    binding = checkpoint_sample[0]
    record = bundle["records"][0]
    head = digest({k: bundle["records"][-1][k] for k in ("body", "signature")})
    if fault == "checkpoint":
        record["raw"]["checkpoint_after"] = record["raw"]["checkpoint_before"][:-4]
    elif fault == "result":
        record["body"]["result"]["pod_uid_link"] = "AllocationProven"
    elif fault == "head":
        head = "0" * 64
    elif fault == "order":
        bundle["records"].reverse()
    elif fault == "gap":
        bundle["records"].pop()
    elif fault == "epoch":
        record["body"]["epoch"] = str(uuid4())
    elif fault == "usage":
        record["body"]["accounting_eligible"] = True
    elif fault == "release":
        record["body"]["release_verified"] = True
    elif fault == "future-runtime":
        record["body"]["observed_end_ns"] = 1
    else:
        public = generate()[1]
    record["signature"] = contract.sign(key, record["body"])
    with pytest.raises(ValueError):
        contract.verify_bundle(bundle, binding, public, expected_head=head)


def test_signature_domains_cannot_be_crossed(tmp_path, checkpoint_sample):
    _, public, bundle = make_bundle(tmp_path, checkpoint_sample)
    r = bundle["records"][0]
    for kind in ("usage", "release"):
        with pytest.raises(ValueError):
            serving_verify(public, kind, r["body"], r["signature"])
    for profile, binding in (
        (device_observation, checkpoint_sample[0]["device"]),
        (node_observation, checkpoint_sample[0]["device"]["runtime"]),
    ):
        with pytest.raises(ValueError):
            profile.verify_bundle(bundle, binding, public)


def test_cli_real_rpc_file_reader_export_and_process_restart(
    tmp_path, checkpoint_sample, rpc, monkeypatch, capsys
):
    from gpu_platform_agent import device_checkpoint_collector, gpu_inventory, node_observer

    binding, raw = checkpoint_sample
    target = binding["device"]["runtime"]
    key, public = generate()
    config = {
        "server": "https://cluster.test",
        "ca_file": "/ca",
        "ca_sha256": "a" * 64,
        "token_file": "/token",
        "observer_username": "system:serviceaccount:trial:observer",
    }
    for name, value in (
        ("binding", canonical(binding)),
        ("key", key.encode()),
        ("config", canonical(config)),
        ("checkpoint", base64.b64decode(raw["checkpoint_before"])),
    ):
        write_new(tmp_path / name, value)
    base = [
        "--profile",
        "checkpoint",
        "--directory",
        str(tmp_path / "journal"),
        "--binding",
        str(tmp_path / "binding"),
        "--key-file",
        str(tmp_path / "key"),
    ]
    main(["init", *base])
    capsys.readouterr()
    monkeypatch.setattr(
        node_observer.NodeIdentity,
        "connect",
        lambda cfg: CheckpointIdentity(raw["device"]["runtime"]),
    )
    monkeypatch.setattr(node_observer, "CrictlReader", lambda *a: Runtime(raw["device"]["runtime"]))
    monkeypatch.setattr(
        gpu_inventory, "NvidiaInventory", lambda *a: Snapshot(raw["device"]["gpu_before"])
    )
    original = device_checkpoint_collector.collect
    monkeypatch.setattr(
        device_checkpoint_collector,
        "collect",
        lambda *a: original(*a, boot=lambda: target["boot_id"], clock=lambda: NOW),
    )
    main(
        [
            "collect",
            *base,
            "--config",
            str(tmp_path / "config"),
            "--crictl",
            "/bin/crictl",
            "--endpoint",
            "unix:///run/cri.sock",
            "--nvidia-smi",
            "/bin/nvidia-smi",
            "--podresources-socket",
            rpc[0],
            "--watch-checkpoint",
            "--samples",
            "2",
            "--device-checkpoint",
            str(tmp_path / "checkpoint"),
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert result["sequence"] == 2 and result["state"] == "UIDAssociationObserved"
    restart = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform_agent.node_observer",
            "export",
            *base,
            "--output",
            str(tmp_path / "bundle"),
        ],
        capture_output=True,
        text=True,
    )
    assert restart.returncode == 0, restart.stderr
    main(
        [
            "verify",
            "--allocation-responses",
            "--profile",
            "checkpoint",
            "--bundle",
            str(tmp_path / "bundle"),
            "--binding",
            str(tmp_path / "binding"),
            "--trusted-public-key",
            public,
            "--expected-head",
            result["head"],
        ]
    )
    verified = json.loads(capsys.readouterr().out)
    assert len(verified["history"]) == 2 and not verified["release_verified"]
    assert all(row["allocation_response_sha256"] for row in verified["history"])


@pytest.mark.parametrize("wrong_uid", [False, True])
def test_kubelet_version_lookup_is_bound_to_node_uid(checkpoint_sample, wrong_uid):
    from gpu_platform_agent.node_runtime import NodeIdentity

    binding = checkpoint_sample[0]["device"]["runtime"]

    class API:
        def request(self, method, path):
            assert method == "GET" and path == "/api/v1/nodes/" + binding["node_name"]
            return {
                "metadata": {"uid": str(uuid4()) if wrong_uid else binding["node_uid"]},
                "status": {"nodeInfo": {"kubeletVersion": "v1.35.5+rke2r2"}},
            }

    identity = NodeIdentity(API(), "observer")
    if wrong_uid:
        with pytest.raises(ValueError):
            identity.kubelet_version(binding)
    else:
        assert identity.kubelet_version(binding) == "v1.35.5+rke2r2"


@pytest.mark.parametrize(
    "field,value", [("checkpoint_format", "unverified-v3"), ("kubelet_version", "v1.36.0")]
)
def test_unverified_checkpoint_profile_never_initializes_journal(
    tmp_path, checkpoint_sample, field, value
):
    binding, _ = checkpoint_sample
    binding[field] = value
    with pytest.raises(ValueError):
        NodeJournal(tmp_path / "journal", binding, generate()[0], create=True, contract=contract)
    assert not (tmp_path / "journal").exists()


@pytest.mark.parametrize(
    "case", ["absent", "exited", "busy_gpu", "assigned", "changed_boot", "not_ready"]
)
def test_signed_checkpoint_observes_task_and_device_separately(tmp_path, checkpoint_sample, case):
    from test_device_observer import resource_snapshot

    binding, raw = checkpoint_sample
    device = raw["device"]
    runtime = device["runtime"]
    if case == "exited":
        runtime["statuses"][0].update(
            state="CONTAINER_EXITED", finishedAt="2026-09-18T00:00:09.987654321Z"
        )
    else:
        runtime.update(containers=[], statuses=[])
        for side in ("before", "after"):
            runtime[side]["pod"] = None
    for side in ("before", "after"):
        if case != "assigned":
            device["podresources_" + side] = resource_snapshot(binding["device"], owners=0)
        device["gpu_" + side]["processes"] = (
            [dict(gpu_uuid=GPU, pid=31, start_ticks=7, cgroup="0::/unrelated")]
            if case == "busy_gpu"
            else []
        )
    if case == "changed_boot":
        runtime["boot_after"] = str(uuid4())
    if case == "not_ready":
        runtime["after"]["node_ready"] = False
    key, public = generate()
    with NodeJournal(tmp_path / "j", binding, key, create=True, contract=contract) as journal:
        sample = journal.append((NOW, NOW, raw))
        outcome = contract.verified_allocation_responses(
            journal.bundle(), binding, public, expected_head=sample["head"]
        )
    (row,) = outcome["history"]
    assert row["no_podresources_owner_or_compute_process_observed"] is (
        case in {"absent", "exited"}
    )
    if case == "exited":
        assert row["cri_container"]["finished_ns"] == node_observation.utc_ns(
            runtime["statuses"][0]["finishedAt"]
        )
    else:
        assert row["cri_container"] is None
    assert row["allocation_response_sha256"] is None
    assert not outcome["release_verified"] and not outcome["accounting_eligible"]


@pytest.mark.parametrize(
    "case", ["removed", "stale", "reassigned", "unregistered", "raced", "empty-entry"]
)
def test_signed_detachment_requires_checkpoint_agreement(tmp_path, checkpoint_sample, case):
    from test_device_observer import resource_snapshot

    binding, raw = checkpoint_sample
    device = raw["device"]
    runtime = device["runtime"]
    runtime.update(containers=[], statuses=[])
    data = data_for(binding)
    if case in {"removed", "unregistered", "raced"}:
        data["PodDeviceEntries"] = []
    if case == "unregistered":
        data["RegisteredDevices"] = {}
    if case == "reassigned":
        data["PodDeviceEntries"][0]["PodUID"] = str(uuid4())
    if case == "empty-entry":
        data["PodDeviceEntries"][0]["DeviceIDs"] = {}
    for side in ("before", "after"):
        runtime[side]["pod"] = None
        device["podresources_" + side] = resource_snapshot(binding["device"], owners=0)
        device["gpu_" + side]["processes"] = []
        if side == "after" or case != "raced":
            raw["checkpoint_" + side] = wire(data)
    key, public = generate()
    with NodeJournal(tmp_path / "j", binding, key, create=True, contract=contract) as journal:
        receipt = journal.append((NOW, NOW, raw))
        result = contract.verified_allocation_responses(
            journal.bundle(), binding, public, expected_head=receipt["head"]
        )
    assert result["history"][0]["checkpoint_and_runtime_detachment_observed"] is (case == "removed")
    assert not result["release_verified"] and not result["accounting_eligible"]


def test_checkpoint_change_watch_tracks_rename_filters_noise_and_fails_on_directory_loss(tmp_path):
    from gpu_platform_agent.checkpoint_changes import checkpoint_changes

    directory = tmp_path / "manager"
    directory.mkdir()
    path = directory / "checkpoint"
    path.write_bytes(b"first")
    with checkpoint_changes(path) as wait:
        other = directory / "unrelated"
        other.write_bytes(b"second")
        assert not wait(0.02)
        other.replace(path)
        assert wait(2)
        assert path.read_bytes() == b"second"
        directory.rename(tmp_path / "replacement")
        with pytest.raises(OSError, match="interrupted"):
            wait(2)


@pytest.mark.parametrize(
    "fault", [None, "reverse", "same-pod", "same-container", "boot", "missing", "head", "signature"]
)
def test_reassignment_requires_two_independent_ordered_observations(
    tmp_path, checkpoint_sample, fault, capsys
):
    original, original_raw = checkpoint_sample
    successor, successor_raw = copy.deepcopy(checkpoint_sample)
    target = successor["device"]["runtime"]
    runtime = successor_raw["device"]["runtime"]
    if fault != "same-pod":
        target["pod_uid"] = str(uuid4())
    if fault != "same-container":
        target["container_id"] = "containerd://" + "c" * 64
    if fault == "boot":
        target["boot_id"] = str(uuid4())
    for side in ("before", "after"):
        runtime["boot_" + side] = runtime[side]["boot_id"] = target["boot_id"]
        runtime[side]["pod"].update(uid=target["pod_uid"], container_id=target["container_id"])
        successor_raw["checkpoint_" + side] = wire(data_for(successor))
    for entry in (runtime["containers"][0], runtime["statuses"][0]):
        entry["id"] = target["container_id"].split("//")[1]
        entry["labels"]["io.kubernetes.pod.uid"] = target["pod_uid"]
    if fault == "missing":
        successor_raw = failed("SourceUnavailable")
    pins = {}
    bundles = {}
    for role, binding, raw, at in (
        ("original", original, original_raw, NOW),
        ("successor", successor, successor_raw, NOW if fault == "reverse" else NOW + 1),
    ):
        private, public = generate()
        with NodeJournal(
            tmp_path / role, binding, private, create=True, contract=contract
        ) as journal:
            receipt = journal.append((at, at, raw))
            bundles[role] = journal.bundle()
            pins[role] = {"binding": binding, "public_key": public, "head": receipt["head"]}
    if fault == "head":
        pins["original"]["head"] = "0" * 64
    if fault == "signature":
        bundles["successor"]["records"][0]["signature"] = "0" * 128
    if fault:
        with pytest.raises(ValueError):
            contract.verify_reassignment(**bundles, pins=pins)
        return
    for name, data in {**bundles, "pins": pins}.items():
        write_new(tmp_path / (name + ".json"), canonical(data))
    main(
        [
            "verify-reassignment",
            "--original",
            str(tmp_path / "original.json"),
            "--successor",
            str(tmp_path / "successor.json"),
            "--pins",
            str(tmp_path / "pins.json"),
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert result["device_uuid"] == GPU and result["state"] == "SuccessiveGPUAssignmentsObserved"
    assert not result["release_verified"] and not result["accounting_eligible"]
    assert result["original"]["pod_uid"] != result["successor"]["pod_uid"]
    assert (
        result["original"]["allocation_response_sha256"]
        == result["successor"]["allocation_response_sha256"]
    )
