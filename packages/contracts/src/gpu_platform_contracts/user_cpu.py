"""Explicit initial execution capability; arbitrary image/argv, bounded CPU resources."""

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workloads import WorkloadSpec

RUNTIME = "kubernetes-user-cpu-experimental"


def require_cpu_execution(spec):
    s = WorkloadSpec.model_validate(spec)
    if not (
        s.adapter == "container-v1"
        and s.resources.nodes == 1
        and s.resources.gpu_per_node == 0
        and s.resources.gpu_class is None
        and s.resources.cpu_millicores_per_node <= 32000
        and s.resources.memory_bytes_per_node <= 137438953472
        and s.max_allocated_seconds <= 60
        and not s.storage_refs
        and not s.secret_refs
        and s.reporting.mode == "none"
        and s.checkpoint.mode == "none"
    ):
        raise DraftError("UserCpuCapabilityUnavailable", ("adapter",))
    return s
