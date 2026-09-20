"""Bounded agent-kernel capability; not yet a public admission/runtime contract."""

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workloads import WorkloadSpec

RUNTIME = "kubernetes-user-training-experimental"


def require_training_execution(spec):
    s = WorkloadSpec.model_validate(spec)
    if not (
        s.adapter == "torchrun-v1"
        and s.resources.nodes == 2
        and s.resources.gpu_per_node <= 4
        and s.resources.processes_per_node <= 4
        and s.resources.cpu_millicores_per_node <= 32000
        and s.resources.memory_bytes_per_node <= 137438953472
        and s.max_allocated_seconds <= 60
        and not s.storage_refs
        and not s.secret_refs
        and s.reporting.mode == "none"
        and s.checkpoint.mode == "none"
    ):
        raise DraftError("UserTrainingCapabilityUnavailable", ("adapter",))
    return s
