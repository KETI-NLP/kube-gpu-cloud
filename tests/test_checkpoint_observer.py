import base64
import copy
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
            "--device-checkpoint",
            str(tmp_path / "checkpoint"),
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert result["state"] == "UIDAssociationObserved"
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
    assert not json.loads(capsys.readouterr().out)["release_verified"]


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
