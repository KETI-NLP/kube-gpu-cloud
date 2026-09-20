import base64
import json
import sys
import zlib
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from user_gpu_checkpoint_live_plan import plan
from validate_user_gpu_checkpoint_live import GpuCheckpointRun, inspect_gpus


def test_gpu_plan_cannot_be_confused_with_cpu_and_keeps_bounded_lineage():
    from user_checkpoint_live_plan import plan as cpu_plan

    p = plan("8421a012ab")
    assert p["sha256"] != cpu_plan("8421a012ab")["sha256"]
    assert p == plan("8421a012ab")
    assert p["body"]["bounds"]["gpu"] == 2
    for spec in p["body"]["workloads"]:
        assert spec["resources"]["gpu_per_node"] == spec["resources"]["processes_per_node"] == 1
        assert spec["max_allocated_seconds"] == 60
        payload = json.loads(zlib.decompress(base64.b64decode("".join(spec["argv"][2:]))))
        compile(payload["program"], "gpu-user-checkpoint.py", "exec")
        assert 'init_process_group("nccl"' in payload["program"]
        assert 'device="cuda"' in payload["program"]
    quotas = [x["spec"]["hard"] for x in p["body"]["bootstrap"] if x["kind"] == "ResourceQuota"]
    assert quotas[0]["requests.nvidia.com/gpu"] == "2"
    assert quotas[0]["persistentvolumeclaims"] == "2"


def test_gpu_result_requires_both_actual_device_and_backend():
    rows = [
        {
            "rank": rank,
            "mode": "restore",
            "start": 2,
            "stop": 4,
            "weight": 1.875,
            "device": "cuda",
            "backend": "nccl",
        }
        for rank in (0, 1)
    ]

    def logs():
        return ["USER_CHECKPOINT_RESULT " + json.dumps(row) for row in rows]

    assert GpuCheckpointRun.numerical_results(logs(), "restore") == rows
    rows[1]["device"] = "cpu"
    with pytest.raises(ValueError):
        GpuCheckpointRun.numerical_results(logs(), "restore")


@pytest.mark.parametrize(
    "cpu,gpu,charge",
    [(40000000, 20000, 60000), (40000000, 0, 40000), (40000000, 20000, 40000), (0, 20000, 20000)],
)
def test_gpu_credit_includes_both_meters(cpu, gpu, charge):
    values = (Decimal(cpu), Decimal(gpu))
    if cpu and gpu and charge == 60000:
        GpuCheckpointRun.check_accounting(values, Decimal(charge), Decimal(charge))
    else:
        with pytest.raises(ValueError):
            GpuCheckpointRun.check_accounting(values, Decimal(charge), Decimal(charge))


@pytest.mark.parametrize("fault", [None, "busy", "utilization", "uid", "missing"])
def test_gpu_probe_is_read_only_uid_checked_and_refuses_occupied_devices(monkeypatch, fault):
    import validate_user_gpu_checkpoint_live as module

    pods = [
        {
            "metadata": {"name": "plugin-" + node, "namespace": "gpu-system", "uid": node},
            "spec": {"nodeName": node, "containers": [{"name": "nvidia-device-plugin"}]},
        }
        for node in ("workstation1", "spark-6bd6")
    ]
    calls = []

    def output(argv, **kwargs):
        calls.append(argv)
        if "pods" in argv:
            return json.dumps({"items": [] if fault == "missing" else pods}).encode()
        if "pod" in argv:
            name = argv[argv.index("-o") - 1]
            obj = next(p for p in pods if p["metadata"]["name"] == name)
            return json.dumps(
                {
                    **obj,
                    "metadata": {
                        **obj["metadata"],
                        "uid": "foreign" if fault == "uid" else obj["metadata"]["uid"],
                    },
                }
            ).encode()
        if any("query-gpu=" in a for a in argv):
            return "GPU, GPU-uuid, driver, [N/A], " + ("40" if fault == "utilization" else "0")
        return "123, busy-training, 1024" if fault == "busy" else ""

    monkeypatch.setattr(module.subprocess, "check_output", output)
    if fault:
        with pytest.raises(ValueError):
            inspect_gpus("test-config")
    else:
        assert len(inspect_gpus("test-config")["nodes"]) == 2
    assert all("get" in c or ("exec" in c and "nvidia-smi" in c) for c in calls)
