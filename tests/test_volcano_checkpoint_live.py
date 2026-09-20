"""Live harness gates: bounded CPU probes, storage identity, retained uncertain effects."""

import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_volcano_checkpoint_live import VolcanoCheckpointRun, reviewed_plan
from volcano_checkpoint_scope import CheckpointScope, pin_volume, probe_manifest, storage_collection

TAG = "5619a012ab"
NS = "gpu-platform-dev-p-voltrain-" + TAG


@pytest.mark.parametrize("rank", [0, 1])
def test_probe_write_then_read_with_new_process_and_same_bytes(tmp_path, rank):
    receipts = []
    for mode in ("write", "read"):
        body, expected = probe_manifest(NS, TAG, rank, mode)
        pod = body["spec"]["template"]["spec"]
        c = pod["containers"][0]
        assert body["spec"]["activeDeadlineSeconds"] == 120 and body["spec"]["backoffLimit"] == 0
        assert "nvidia.com/gpu" not in json.dumps(c["resources"])
        assert pod["automountServiceAccountToken"] is False
        assert c["imagePullPolicy"] == "Never" and "@sha256:" in c["image"]
        assert c["volumeMounts"][0]["readOnly"] == (mode == "read")
        assert pod["volumes"][0]["persistentVolumeClaim"]["readOnly"] == (mode == "read")
        code = c["command"][-1].replace("/checkpoint/", str(tmp_path) + "/")
        import subprocess

        result = subprocess.run(
            [sys.executable, "-c", code], check=True, capture_output=True, text=True
        )
        assert json.loads(result.stdout) == expected
        receipts.append(expected)
    assert receipts[0]["sha256"] == receipts[1]["sha256"]
    (tmp_path / f"cpu-probe-{TAG}-r{rank}").write_text("corrupt")
    assert subprocess.run([sys.executable, "-c", code], capture_output=True).returncode != 0


def test_plan_bounds_and_private_scope():
    p = reviewed_plan(TAG)
    assert len(p["items"]) == 18 and len(p["cpu_probe_manifests"]) == 4
    assert p["execution_enabled"] is False and p["limits"]["gpu_attempts_max"] == 3
    assert len({b["metadata"]["name"] for b in p["cpu_probe_manifests"]}) == 4
    for body in p["items"] + p["cpu_probe_manifests"]:
        assert storage_collection(body).startswith(("/api/", "/apis/"))
    with pytest.raises(ValueError):
        probe_manifest("default", TAG, 0, "write")
    with pytest.raises(ValueError):
        probe_manifest(NS, TAG, 2, "write")


def test_cpu_storage_mode_cannot_implicitly_enable_gpu_or_open_database(tmp_path, monkeypatch):
    import validate_volcano_checkpoint_live as harness

    plan = reviewed_plan(TAG, cpu_storage_only=True)
    assert plan["limits"]["gpu_attempts_max"] == 0
    assert plan["execution_limit"] == {"cpu_probes": 4, "gpu_attempts": 0, "database_instances": 0}
    assert plan != reviewed_plan(TAG)
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    stack = tmp_path / "stack.json"
    stack.write_text("{}")
    calls = []
    scope = SimpleNamespace(
        record={},
        save=lambda: None,
        preflight=lambda stack, gpu: calls.append(("preflight", gpu)),
        prepare_storage=lambda: calls.append("prepare"),
        probe_all=lambda: calls.append("probe"),
        cleanup=lambda: calls.append("cleanup"),
        admin=SimpleNamespace(close=lambda: calls.append("close")),
    )
    monkeypatch.setattr(harness, "CheckpointScope", lambda *args: scope)
    monkeypatch.setattr(
        harness, "VolcanoCheckpointRun", lambda *args: pytest.fail("GPU/DB forbidden")
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "probe",
            "run",
            "--directory",
            str(tmp_path),
            "--tag",
            TAG,
            "--kubeconfig",
            "unused",
            "--stack-record",
            str(stack),
            "--cpu-storage-only",
        ],
    )
    harness.main()
    assert calls == [("preflight", False), "prepare", "probe", "cleanup", "close"]
    assert json.loads((tmp_path / "summary.json").read_text())["gpu_attempts"] == 0


def bound():
    claim = {
        "metadata": {"name": "checkpoint-r0", "namespace": NS, "uid": "claim-uid"},
        "status": {"phase": "Bound"},
        "spec": {
            "volumeName": "pv-name",
            "storageClassName": "private",
            "accessModes": ["ReadWriteOnce"],
        },
    }
    volume = {
        "metadata": {"name": "pv-name", "uid": "pv-uid"},
        "status": {"phase": "Bound"},
        "spec": {
            "storageClassName": "private",
            "accessModes": ["ReadWriteOnce"],
            "claimRef": {"name": "checkpoint-r0", "namespace": NS, "uid": "claim-uid"},
            "csi": {"driver": "driver.longhorn.io"},
        },
    }
    return claim, volume


@pytest.mark.parametrize(
    "change",
    [
        "pvc-uid",
        "claim-uid",
        "namespace",
        "driver",
        "pending",
        "class",
        "pvc-deleting",
        "pv-deleting",
        "rwx",
    ],
)
def test_volume_pinning_rejects_foreign_or_incomplete_storage(change):
    claim, volume = bound()
    actual = pin_volume(claim, volume, NS, "checkpoint-r0", "claim-uid", "private")
    assert actual["volume_uid"] == "pv-uid"
    if change == "pvc-uid":
        claim["metadata"]["uid"] = "foreign"
    if change == "claim-uid":
        volume["spec"]["claimRef"]["uid"] = "foreign"
    if change == "namespace":
        volume["spec"]["claimRef"]["namespace"] = "default"
    if change == "driver":
        volume["spec"]["csi"]["driver"] = "foreign"
    if change == "pending":
        volume["status"]["phase"] = "Pending"
    if change == "class":
        volume["spec"]["storageClassName"] = "default"
    if change == "pvc-deleting":
        claim["metadata"]["deletionTimestamp"] = "now"
    if change == "pv-deleting":
        volume["metadata"]["deletionTimestamp"] = "now"
    if change == "rwx":
        volume["spec"]["accessModes"] = ["ReadWriteMany"]
    with pytest.raises(ValueError):
        pin_volume(claim, volume, NS, "checkpoint-r0", "claim-uid", "private")


def test_lost_create_is_recorded_uncertain_and_not_retried():
    scope = CheckpointScope.__new__(CheckpointScope)
    scope.tag = TAG
    scope.record = {"intents": [], "created": [], "trial_objects": []}
    snapshots = []
    scope.save = lambda: snapshots.append(copy.deepcopy(scope.record))
    scope.admin = SimpleNamespace(get=lambda path: SimpleNamespace(status_code=404))
    calls = []

    def call(method, path, body):
        calls.append(path)
        if not path.endswith("?dryRun=All"):
            raise TimeoutError("POST response lost")

    scope.call = call
    with pytest.raises(TimeoutError):
        scope.create_owned(probe_manifest(NS, TAG, 0, "write")[0], trial=True)
    assert len(calls) == 2
    assert snapshots[-1]["intents"][0]["state"] == "Uncertain"
    assert not scope.record["trial_objects"]


def test_failed_probe_blocks_scope_cleanup():
    scope = CheckpointScope.__new__(CheckpointScope)
    scope.record = {"cpu_probes": [{"cleanup_verified": False}]}
    with pytest.raises(ValueError, match="retain failed CPU"):
        scope.cleanup()


def test_existing_database_cannot_be_opened(tmp_path):
    run = VolcanoCheckpointRun.__new__(VolcanoCheckpointRun)
    run.directory = tmp_path / "agent"
    run.db = SimpleNamespace(data=tmp_path)
    with pytest.raises(ValueError, match="fresh agent and DB"):
        run.open()
    assert not run.directory.exists()


@pytest.mark.parametrize("failure", ["process-stop", "cleanup", "none"])
def test_cleanup_failure_retains_review_state_and_closes_transport(failure):
    from validate_volcano_checkpoint_live import close_scope

    calls = []

    def stop():
        calls.append("stop")
        if failure == "process-stop":
            raise TimeoutError("process stop failed")

    def cleanup():
        calls.append("cleanup")
        if failure == "cleanup":
            raise TimeoutError("volume cleanup failed")

    scope = SimpleNamespace(
        record={},
        cleanup=cleanup,
        save=lambda: calls.append("save"),
        admin=SimpleNamespace(close=lambda: calls.append("transport-close")),
    )
    run = SimpleNamespace(close=stop)
    if failure == "none":
        close_scope(scope, run, True)
        assert scope.record["retained_for_review"] is False
    else:
        with pytest.raises(TimeoutError):
            close_scope(scope, run, True)
        assert scope.record["retained_for_review"] is True
        assert scope.record["cleanup_error_type"] == "TimeoutError"
        if failure == "process-stop":
            assert "cleanup" not in calls
    assert calls[-1] == "transport-close" and "save" in calls
