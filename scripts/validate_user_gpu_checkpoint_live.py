"""Opt-in actual two-GPU CUDA/NCCL user checkpoint journey, after CPU RWO probes."""

import json
import subprocess
from datetime import UTC, datetime

from gateway_live_scope import save
from gpu_platform_agent.user_training_config import UserTrainingConfig
from training_volcano_scope import TrainingScope
from user_checkpoint_live_plan import results
from user_gpu_checkpoint_live_plan import gpu_bootstrap, plan, spec
from validate_lws_live import RANKS
from validate_user_checkpoint_live import CheckpointRun, UserCheckpointScope, main


def inspect_gpus(kubeconfig):
    base = [
        "kubectl",
        "--kubeconfig",
        str(kubeconfig),
        "--context",
        "local",
        "--request-timeout=15s",
    ]
    pods = json.loads(
        subprocess.check_output(base + ["get", "pods", "-A", "-o", "json"], timeout=30)
    )["items"]
    result = []
    for rank in RANKS:
        node = rank["node_name"]
        matches = [
            p
            for p in pods
            if p["spec"].get("nodeName") == node
            and any(c["name"] == "nvidia-device-plugin" for c in p["spec"]["containers"])
        ]
        if len(matches) != 1:
            raise ValueError("one known GPU observer Pod required on each worker")
        pod = matches[0]
        ns, name, uid = (pod["metadata"][k] for k in ("namespace", "name", "uid"))
        prefix = base + ["exec", "-n", ns, name, "-c", "nvidia-device-plugin", "--", "nvidia-smi"]
        gpu = subprocess.check_output(
            prefix
            + [
                "--query-gpu=name,uuid,driver_version,memory.used,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            timeout=30,
            text=True,
        ).strip()
        processes = subprocess.check_output(
            prefix
            + [
                "--query-compute-apps=pid,process_name,used_memory",
                "--format=csv,noheader,nounits",
            ],
            timeout=30,
            text=True,
        ).strip()
        current = json.loads(
            subprocess.check_output(base + ["get", "pod", "-n", ns, name, "-o", "json"], timeout=30)
        )
        if (
            current["metadata"]["uid"] != uid
            or processes
            or not gpu
            or gpu.split(",")[-1].strip() != "0"
        ):
            raise ValueError("GPU identity/idle gate failed; do not preempt existing users")
        result.append({"node": node, "pod_uid": uid, "gpu": gpu, "compute_processes": processes})
    return {"observed_at": datetime.now(UTC).isoformat(), "read_only": True, "nodes": result}


class GpuCheckpointScope(UserCheckpointScope):
    def __init__(self, kubeconfig, here, tag):
        super().__init__(kubeconfig, here, tag)
        self.kubeconfig = kubeconfig
        self.bodies = gpu_bootstrap(tag)

    def preflight(self, stack, *, gpu=True):
        super().preflight(stack, gpu=False)  # DNS/rank identity and CPU gates remain necessary.
        TrainingScope.preflight(self, stack, gpu=True)
        observed = inspect_gpus(self.kubeconfig)
        save(self.here / "gpu-preflight.json", observed)

    def execution(self):
        values = super().execution()
        values.update(gpu_class="nvidia-full", gpu_resource="nvidia.com/gpu")
        return UserTrainingConfig(values).values


class GpuCheckpointRun(CheckpointRun):
    def workload_spec(self, mode):
        return spec(self.tag, mode)

    @staticmethod
    def numerical_results(logs, mode):
        return results(logs, mode, device="cuda", backend="nccl")

    @staticmethod
    def rate_price(meter):
        return "3600000" if meter == "gpu" else CheckpointRun.rate_price(meter)

    @staticmethod
    def check_accounting(usage, credit, charge):
        if credit <= 0 or credit != charge or usage[0] <= 0 or usage[1] <= 0:
            raise ValueError("actual GPU and CPU usage must be charged")
        if credit != usage[1] + usage[0] / 1000:
            raise ValueError("GPU/CPU rate calculation differs from immutable ledger")


if __name__ == "__main__":
    main(
        scope_type=GpuCheckpointScope,
        run_type=GpuCheckpointRun,
        make_plan=plan,
        description=__doc__,
    )
