"""Canonical user LWS Pod quantities; not observation or accounting authority."""

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workload_bindings import WorkloadBinding


def claim_template(binding):
    budget = binding.scope_resource_budget
    return budget.claim_template if budget else None


def claim_references(binding):
    template = claim_template(binding)
    if template is None:
        return {}, {}
    return (
        {"resourceClaims": [{"name": "gpu", "resourceClaimTemplateName": template.name}]},
        {"claims": [{"name": "gpu"}]},
    )


def pod_quantities(binding: WorkloadBinding, *, cpu: int, memory: int, gpu: int) -> dict[str, str]:
    if not (
        type(cpu) is int
        and 1 <= cpu <= 1_000_000
        and type(memory) is int
        and 1 <= memory <= 2**50
        and type(gpu) is int
        and 0 <= gpu <= 256
        and bool(binding.gpu_resource) == bool(gpu)
    ):
        raise DraftError("ServingResourcePlanMismatch", ("binding",))
    quantities = {"cpu": f"{cpu}m", "memory": str(memory)}
    if binding.gpu_resource:
        quantities[binding.gpu_resource] = str(gpu)
    budget = binding.scope_resource_budget
    if budget is not None:
        quantities["ephemeral-storage"] = str(budget.pod_defaults.ephemeral_storage_bytes)
        quantities["nvidia.com/gpu"] = str(gpu)
        if not (
            2 * cpu <= budget.resources.cpu_millicores
            and 2 * memory <= budget.resources.memory_bytes
            and 2 * gpu <= budget.resources.gpu
        ):
            raise DraftError("ServingScopeResourceBudgetExceeded", ("binding",))
    if claim_template(binding):
        if gpu != 1:
            raise DraftError("ServingDRAFullGPURequired", ("binding",))
        del quantities["nvidia.com/gpu"]
    return quantities
