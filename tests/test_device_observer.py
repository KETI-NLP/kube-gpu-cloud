import base64
import copy
import importlib.util
import json
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import grpc
import pytest
from gpu_platform_agent.device_collector import collect, failed
from gpu_platform_agent.gpu_inventory import NvidiaInventory, process_identity
from gpu_platform_agent.node_journal import NodeJournal, write_new
from gpu_platform_agent.node_observer import main
from gpu_platform_agent.podresources import PodResources
from gpu_platform_evidence import canonical, generate, node_observation
from gpu_platform_evidence import device_observation as contract
from gpu_platform_evidence.podresources import (
    MAX_WIRE,
    assignments,
    decode,
    encode,
    inventory,
    message,
)
from gpu_platform_evidence.serving import verify as serving_verify
from test_node_observer import NOW, Identity, Runtime
from test_node_observer import observation as runtime_fixture

runtime_observation = runtime_fixture
GPU = "GPU-01234567-1234-5678-abcd-0123456789ab"
OTHER_GPU = "GPU-ffffffff-1234-5678-abcd-0123456789ab"


def resource_snapshot(binding, *, target=True, owners=1, dra=False, device=GPU):
    owner = binding["runtime"]
    pods = []
    for i in range(owners):
        pods.append(
            {
                "name": owner["pod_name"] if i == 0 and target else f"other-{i}",
                "namespace": owner["namespace"],
                "containers": [
                    {
                        "name": owner["container_name"],
                        "devices": [{"resource_name": "nvidia.com/gpu", "device_ids": [device]}],
                        "dynamic_resources": [{"claim_name": "other-claim"}] if dra else [],
                    }
                ],
            }
        )
    listed = message("ListPodResourcesResponse")(pod_resources=pods).SerializeToString()
    capacity = message("AllocatableResourcesResponse")(
        devices=[{"resource_name": "nvidia.com/gpu", "device_ids": [device]}]
    ).SerializeToString()
    return {"list": encode(listed), "allocatable": encode(capacity)}


@pytest.fixture
def observation(runtime_observation):
    target, runtime = runtime_observation
    binding = {"runtime": target, "resource_name": "nvidia.com/gpu", "device_ids": [GPU]}
    snapshot = resource_snapshot(binding)
    gpu = {"gpu_uuids": [GPU], "processes": []}
    return binding, {
        "error": None,
        "runtime": runtime,
        "podresources_before": snapshot,
        "podresources_after": copy.deepcopy(snapshot),
        "gpu_before": gpu,
        "gpu_after": copy.deepcopy(gpu),
    }


def make_journal(tmp_path, observation):
    binding, raw = observation
    private, public = generate()
    with NodeJournal(tmp_path / "j", binding, private, create=True, contract=contract) as journal:
        first = journal.append((NOW, NOW, raw))
        last = journal.append((NOW + 1, NOW + 1, raw))
        bundle = journal.bundle()
    return private, public, first, last, bundle


def test_point_observations_never_create_allocation_intervals(tmp_path, observation):
    binding, _ = observation
    private, public, first, last, bundle = make_journal(tmp_path, observation)
    assert first["state"] == "AssociationObserved"
    assert first["pod_uid_link"] == "TemporalCorrelationOnly"
    result = contract.verify_bundle(bundle, binding, public, expected_head=last["head"])
    assert [h["event"] for h in result["history"]] == ["DevicesSeen", "DevicesSeenAgain"]
    assert not result["accounting_eligible"] and not result["release_verified"]
    assert all("started_at" not in h and "ended_at" not in h for h in result["history"])
    with NodeJournal(tmp_path / "j", binding, private, contract=contract) as reopened:
        assert reopened.bundle() == bundle
    with pytest.raises(ValueError):
        NodeJournal(tmp_path / "j", binding, private)


@pytest.mark.parametrize(
    "change,issue",
    [
        ("empty", "TargetDeviceAssignmentMissingOrChanged"),
        ("foreign", "TargetDeviceAssignmentMissingOrChanged"),
        ("shared", "DeviceSharedOrConflicting"),
        ("dra", "DynamicResourcesUnsupported"),
        ("other-dra", "DynamicResourcesUnsupported"),
        ("missing-capacity", "DeviceNotAdvertised"),
        ("changed", "AssignmentChangedDuringRead"),
        ("physical", "PhysicalDeviceMissing"),
        ("boot", "BootChanged"),
        ("pod", "PodChanged"),
        ("container", "PodChanged"),
        ("index", "TargetDeviceAssignmentMissingOrChanged"),
        ("replica", "TargetDeviceAssignmentMissingOrChanged"),
        ("restart", "ContainerRestarted"),
    ],
)
def test_ambiguous_assignment_is_unknown(observation, change, issue):
    binding, raw = observation
    if change == "empty":
        raw["podresources_after"] = resource_snapshot(binding, owners=0)
    elif change == "foreign":
        raw["podresources_after"] = resource_snapshot(binding, target=False)
    elif change == "shared":
        raw["podresources_after"] = resource_snapshot(binding, owners=2)
    elif change in {"dra", "other-dra"}:
        raw["podresources_after"] = resource_snapshot(binding, dra=True, target=change == "dra")
    elif change == "missing-capacity":
        raw["podresources_after"]["allocatable"] = ""
    elif change == "changed":
        raw["podresources_after"] = resource_snapshot(binding, device=OTHER_GPU)
    elif change == "physical":
        raw["gpu_after"]["gpu_uuids"] = [OTHER_GPU]
    elif change == "boot":
        raw["runtime"]["boot_after"] = str(uuid4())
    elif change == "pod":
        raw["runtime"]["after"]["pod"]["uid"] = str(uuid4())
    elif change == "container":
        raw["runtime"]["after"]["pod"]["container_id"] = "containerd://" + "f" * 64
    elif change == "index":
        raw["podresources_after"] = resource_snapshot(binding, device="0")
    elif change == "replica":
        raw["podresources_after"] = resource_snapshot(binding, device=GPU + "::0")
    elif change == "restart":
        raw["runtime"]["after"]["pod"]["restart_count"] = 1
    result = contract.derive(binding, raw)
    assert result["state"] == "Unknown" and issue in result["issues"]


@pytest.mark.parametrize("style", ["systemd", "cgroupfs"])
def test_compute_process_identity_matches_complete_pod_and_container(observation, style):
    binding, raw = observation
    uid = binding["runtime"]["pod_uid"]
    cid = binding["runtime"]["container_id"].removeprefix("containerd://")
    path = (
        f"/kubepods/burstable/pod{uid}/{cid}"
        if style == "cgroupfs"
        else f"/kubepods.slice/kubepods-burstable.slice/kubepods-burstable-pod{uid.replace('-', '_')}.slice/cri-containerd-{cid}.scope"
    )
    process = {"gpu_uuid": GPU, "pid": 123, "start_ticks": 456, "cgroup": "0::" + path + "\n"}
    raw["gpu_before"]["processes"] = [process]
    raw["gpu_after"]["processes"] = [copy.deepcopy(process)]
    assert contract.derive(binding, raw)["state"] == "AssociationObserved"
    raw["gpu_after"]["processes"][0]["cgroup"] += "1:devices:/other\n"
    assert "GpuProcessUnattributed" in contract.derive(binding, raw)["issues"]


@pytest.mark.parametrize(
    "group",
    [
        "0::/system.slice/unknown.service\n",
        "0::/fake\n",
        "malformed",
        "0::/kubepods/podFAKE/fake\n",
    ],
)
def test_unattributed_gpu_process_never_accepted(observation, group):
    binding, raw = observation
    raw["gpu_after"]["processes"] = [{"gpu_uuid": GPU, "pid": 2, "start_ticks": 3, "cgroup": group}]
    result = contract.derive(binding, raw)
    assert "GpuProcessUnattributed" in result["issues"]
    assert "GpuProcessesOrInventoryChanged" in result["issues"]


def test_missing_sample_and_disappearance_preserve_history(tmp_path, observation):
    binding, raw = observation
    key, public = generate()
    with NodeJournal(tmp_path / "j", binding, key, create=True, contract=contract) as journal:
        journal.append((NOW, NOW, raw))
        journal.append((NOW + 1, NOW + 1, failed("SourceUnavailable")))
        raw["podresources_before"] = raw["podresources_after"] = resource_snapshot(
            binding, owners=0
        )
        journal.append((NOW + 2, NOW + 2, raw))
        result = contract.verify_bundle(journal.bundle(), binding, public)
    assert [h["event"] for h in result["history"]] == [
        "DevicesSeen",
        "ObservationGap",
        "ObservationGap",
    ]
    assert not result["release_verified"]


@pytest.mark.parametrize(
    "change",
    [
        "raw",
        "result",
        "release",
        "accounting",
        "sequence",
        "previous",
        "epoch",
        "scope",
        "signature",
        "tail",
        "order",
    ],
)
def test_signed_device_history_cannot_be_rewritten(tmp_path, observation, change):
    binding, _ = observation
    key, public, _, last, bundle = make_journal(tmp_path, observation)
    r = bundle["records"][-1]
    if change == "raw":
        r["raw"]["podresources_after"]["list"] = ""
    elif change == "result":
        r["body"]["result"]["pod_uid_link"] = "Verified"
    elif change == "release":
        r["body"]["release_verified"] = True
    elif change == "accounting":
        r["body"]["accounting_eligible"] = True
    elif change == "sequence":
        r["body"]["sequence"] = True
    elif change == "previous":
        r["body"]["previous_hash"] = "0" * 64
    elif change == "epoch":
        r["body"]["epoch"] = str(uuid4())
    elif change == "scope":
        r["body"]["scope"]["device_ids"] = [OTHER_GPU]
    elif change == "signature":
        r["signature"] = "0" * 128
    elif change == "tail":
        bundle["records"].pop()
    elif change == "order":
        bundle["records"].reverse()
    if change != "signature":
        r["signature"] = contract.sign(key, r["body"])
    with pytest.raises(ValueError):
        contract.verify_bundle(bundle, binding, public, expected_head=last["head"])


def test_device_signature_does_not_authorize_usage_release_or_runtime(tmp_path, observation):
    binding, _ = observation
    _, public, _, _, bundle = make_journal(tmp_path, observation)
    r = bundle["records"][0]
    for kind in ("usage", "release"):
        with pytest.raises(ValueError):
            serving_verify(public, kind, r["body"], r["signature"])
    with pytest.raises(ValueError):
        node_observation.verify_bundle(bundle, binding["runtime"], public)
    with pytest.raises(ValueError):
        contract.verify_bundle(bundle, binding, generate()[1])


@pytest.mark.parametrize("wire", [b"\xff", b"\xa0\x06\x01", b"\x0a\x01\xff"])
def test_malformed_or_unknown_proto_fields_rejected(wire):
    with pytest.raises(ValueError):
        assignments(encode(wire))


def test_unknown_nested_proto_duplicate_names_and_devices_rejected(observation):
    binding, _ = observation
    response = message("ListPodResourcesResponse").FromString(
        base64.b64decode(resource_snapshot(binding)["list"])
    )
    response.pod_resources[0].containers[0].devices[0].device_ids.append(GPU)
    with pytest.raises(ValueError):
        assignments(encode(response.SerializeToString()))
    response = message("ListPodResourcesResponse")(
        pod_resources=[{"name": "p", "namespace": "n"}, {"name": "p", "namespace": "n"}]
    )
    with pytest.raises(ValueError):
        assignments(encode(response.SerializeToString()))
    # Unknown nested field is also preserved by protobuf and must be rejected.
    nested = message("PodResources")(name="p", namespace="n").SerializeToString() + b"\xa0\x06\x01"
    with pytest.raises(ValueError):
        assignments(encode(b"\x0a" + bytes([len(nested)]) + nested))


def test_empty_capacity_is_not_free_gpu_evidence():
    assert inventory("") == [] and assignments("") == []
    with pytest.raises(ValueError):
        decode("!!!!", "ListPodResourcesResponse")
    with pytest.raises(ValueError):
        encode(b"x" * (MAX_WIRE + 1))


@pytest.fixture
def rpc(tmp_path, observation):
    binding, raw = observation
    responses = {
        "List": base64.b64decode(raw["podresources_before"]["list"]),
        "GetAllocatableResources": base64.b64decode(raw["podresources_before"]["allocatable"]),
    }
    state = {"calls": [], "delay": 0, "error": None}
    pool = ThreadPoolExecutor(max_workers=2)
    server = grpc.server(pool)

    def handler(method):
        def call(request, context):
            assert request == b""
            state["calls"].append(method)
            if state["delay"]:
                time.sleep(state["delay"])
            if state["error"]:
                context.abort(state["error"], "secret source message")
            return responses[method]

        return grpc.unary_unary_rpc_method_handler(call)

    server.add_generic_rpc_handlers(
        (
            grpc.method_handlers_generic_handler(
                "v1.PodResourcesLister", {m: handler(m) for m in responses}
            ),
        )
    )
    path = str(tmp_path / "r.sock")
    assert server.add_insecure_port("unix:" + path)
    server.start()
    try:
        yield path, state, responses
    finally:
        server.stop(0).wait()
        pool.shutdown()


def test_actual_unix_grpc_uses_only_read_methods(rpc, monkeypatch):
    path, state, _ = rpc
    monkeypatch.setenv("HTTP_PROXY", "http://invalid.example:1")
    with PodResources(path) as reader:
        snapshot = reader.snapshot()
    assert len(assignments(snapshot["list"])) == 1
    assert state["calls"] == ["List", "GetAllocatableResources"]


@pytest.mark.parametrize(
    "failure", ["unavailable", "unimplemented", "deadline", "oversize", "malformed"]
)
def test_actual_grpc_errors_are_bounded_and_fail_closed(rpc, failure):
    path, state, responses = rpc
    if failure == "unavailable":
        state["error"] = grpc.StatusCode.UNAVAILABLE
    elif failure == "unimplemented":
        state["error"] = grpc.StatusCode.UNIMPLEMENTED
    elif failure == "deadline":
        state["delay"] = 0.2
    elif failure == "oversize":
        responses["List"] = b"x" * (MAX_WIRE + 1)
    else:
        responses["List"] = b"\xff"
    with PodResources(path, timeout=0.05) as reader:
        with pytest.raises((OSError, ValueError)) as error:
            reader.snapshot()
    assert "secret source message" not in str(error.value)


@pytest.mark.parametrize(
    "path", ["http://node/socket", "relative", "/tmp/../socket", "/tmp//socket", "/" + "x" * 104]
)
def test_remote_or_ambiguous_podresources_endpoints_rejected(path):
    with pytest.raises(ValueError):
        PodResources(path)


def stat(pid, ticks):
    return f"{pid} (secret process ) name) " + " ".join(
        ["R"] + ["0"] * 18 + [str(ticks)] + ["0"] * 3
    )


def test_gpu_process_census_keeps_identity_not_process_name():
    calls = []

    def run(args):
        calls.append(args)
        return (GPU + ("\n" if "--query-gpu=uuid" in args else ", 123\n")).encode()

    def read(path):
        return "0::/example\n" if path.endswith("cgroup") else stat(123, 7)

    raw = NvidiaInventory("/usr/bin/nvidia-smi", run=run, read=read).snapshot()
    assert raw["processes"][0]["start_ticks"] == 7
    assert b"secret" not in canonical(raw)
    assert all("--format=csv,noheader,nounits" in args for args in calls)


def test_pid_reuse_and_disappearance_are_unknown_sources():
    values = iter([stat(123, 7), "0::/example\n", stat(123, 8)])
    with pytest.raises(ValueError):
        process_identity(123, lambda path: next(values))
    with pytest.raises(FileNotFoundError):
        process_identity(123, lambda path: (_ for _ in ()).throw(FileNotFoundError()))


class Snapshot:
    def __init__(self, value):
        self.value = value

    def snapshot(self):
        return copy.deepcopy(self.value)


def test_collector_actual_rpc_journal_cli_and_process_restart(
    tmp_path, observation, rpc, monkeypatch, capsys
):
    from gpu_platform_agent import node_observer

    binding, raw = observation
    target = binding["runtime"]
    key, public = generate()
    config = {
        "server": "https://cluster.test",
        "ca_file": "/ca",
        "ca_sha256": "a" * 64,
        "token_file": "/token",
        "observer_username": "system:serviceaccount:trial:observer",
    }
    for name, value in [
        ("binding", canonical(binding)),
        ("key", key.encode()),
        ("config", canonical(config)),
    ]:
        write_new(tmp_path / name, value)
    base = [
        "--profile",
        "device",
        "--directory",
        str(tmp_path / "j"),
        "--binding",
        str(tmp_path / "binding"),
        "--key-file",
        str(tmp_path / "key"),
    ]
    main(["init", *base])
    monkeypatch.setattr(node_observer.NodeIdentity, "connect", lambda cfg: Identity(raw["runtime"]))
    monkeypatch.setattr(node_observer, "CrictlReader", lambda *a: Runtime(raw["runtime"]))
    import gpu_platform_agent.device_collector as collector_module
    import gpu_platform_agent.gpu_inventory as gpu_module

    monkeypatch.setattr(gpu_module, "NvidiaInventory", lambda *a: Snapshot(raw["gpu_before"]))
    original = collector_module.collect
    monkeypatch.setattr(
        collector_module,
        "collect",
        lambda *a: original(*a, boot=lambda: target["boot_id"], clock=lambda: NOW),
    )
    capsys.readouterr()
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
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert result["state"] == "AssociationObserved"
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
            "device",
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
    assert not json.loads(capsys.readouterr().out)["accounting_eligible"]


@pytest.mark.parametrize("source", ["runtime", "gpu", "resources", "identity"])
def test_source_failure_preserves_unknown_without_partial_claims(observation, source):
    binding, raw = observation

    class Broken:
        def snapshot(self, *args):
            raise OSError("secret")

        def version(self):
            raise OSError("secret")

    sources = {
        "identity": Identity(raw["runtime"]),
        "runtime": Runtime(raw["runtime"]),
        "resources": Snapshot(raw["podresources_before"]),
        "gpu": Snapshot(raw["gpu_before"]),
    }
    sources[source] = Broken()
    result = collect(
        binding, **sources, boot=lambda: binding["runtime"]["boot_id"], clock=lambda: NOW
    )
    assert result[2] == failed("SourceUnavailable")


def test_upstream_descriptor_is_reproducible():
    result = subprocess.run(
        [sys.executable, "scripts/podresources_proto.py", "--check"], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


@pytest.fixture
def bridge_type():
    spec = importlib.util.spec_from_file_location("device_bridge", "scripts/podresources_bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Bridge


def test_bridge_transfers_bytes_and_reaps_child(bridge_type):
    with bridge_type(["/bin/cat"], lambda: None) as bridge:
        path = bridge.path
        assert Path(path).stat().st_mode & 0o777 == 0o600
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(3)
            client.connect(path)
            client.sendall(b"opaque\x00wire")
            assert client.recv(64) == b"opaque\x00wire"
    assert bridge.child.poll() is not None
    assert not bridge.thread.is_alive()
    assert not Path(path).exists()


def test_bridge_rejected_identity_closes_without_child(bridge_type):
    def reject():
        raise ValueError("wrong UID")

    with bridge_type(["/bin/cat"], reject) as bridge:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(3)
            client.connect(bridge.path)
            assert client.recv(1) == b""
    assert bridge.fault and bridge.child is None
    assert not bridge.thread.is_alive()


def test_bridge_stop_during_identity_check_never_spawns(bridge_type):
    checking, release = threading.Event(), threading.Event()

    def check():
        checking.set()
        assert release.wait(3)

    with bridge_type(["/bin/cat"], check) as bridge:
        with socket.socket(socket.AF_UNIX) as client:
            client.connect(bridge.path)
            assert checking.wait(3)
            # Reproduce teardown beginning while the UID read is still in flight.
            bridge.stop.set()
            release.set()
    assert bridge.child is None and not bridge.thread.is_alive()


def test_bridge_oversized_output_is_closed_and_reaped(bridge_type):
    command = [sys.executable, "-c", "import os; os.write(1, b'x' * 8192)"]
    with bridge_type(command, lambda: None, limit=8) as bridge:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(3)
            client.connect(bridge.path)
            assert client.recv(1) == b""
        bridge.thread.join(3)
        assert bridge.fault
    assert bridge.child.poll() is not None and not bridge.thread.is_alive()


def test_bridge_unresponsive_child_is_killed_on_exit(bridge_type):
    command = [sys.executable, "-c", "import time; time.sleep(60)"]
    with bridge_type(command, lambda: None) as bridge:
        client = socket.socket(socket.AF_UNIX)
        client.connect(bridge.path)
        deadline = time.monotonic() + 3
        while bridge.child is None and time.monotonic() < deadline:
            time.sleep(0.01)
        assert bridge.child is not None
    client.close()
    assert bridge.child.poll() is not None and not bridge.thread.is_alive()


@pytest.mark.parametrize("fault", ["wall", "monotonic", "regression"])
def test_collector_time_boundaries_do_not_authorize_device_usage(observation, fault):
    binding, raw = observation
    clock = iter(
        [NOW, NOW - 1 if fault == "regression" else NOW + (31 * 10**9 if fault == "wall" else 1)]
    )
    timer = iter([100, 131 if fault == "monotonic" else 101])

    def observe():
        return collect(
            binding,
            Identity(raw["runtime"]),
            Runtime(raw["runtime"]),
            Snapshot(raw["podresources_before"]),
            Snapshot(raw["gpu_before"]),
            boot=lambda: binding["runtime"]["boot_id"],
            clock=lambda: next(clock),
            monotonic=lambda: next(timer),
        )

    if fault == "regression":
        with pytest.raises(ValueError):
            observe()
    else:
        result = observe()
        assert result[2] == failed("ObservationTooSlow")
        assert contract.derive(binding, result[2])["state"] == "Unknown"
