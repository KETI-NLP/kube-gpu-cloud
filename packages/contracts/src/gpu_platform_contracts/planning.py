"""Pure validation and integer resource planning; no imports of submitted code or network I/O."""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from types import MappingProxyType

from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec


@dataclass(frozen=True)
class Adapter:
    kinds: tuple[str, ...]
    multiple_nodes: bool
    reporting_modes: tuple[str, ...]
    checkpoint_modes: tuple[str, ...]
    process_layout: str


ADAPTERS = MappingProxyType(
    {
        "container-v1": Adapter(
            ("batch", "training"), False, ("none", "sdk-v1"), ("none", "sdk-v1"), "user-command"
        ),
        "torchrun-v1": Adapter(
            ("training",), True, ("none", "sdk-v1"), ("none", "sdk-v1"), "torchrun"
        ),
        "lws-v1": Adapter(("serving",), True, ("none", "sdk-v1"), ("none",), "engine-managed"),
    }
)


class DraftError(ValueError):
    def __init__(self, code: str, fields: tuple[str, ...]):
        self.code, self.fields = code, fields
        super().__init__(code)


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode()


def revision_document(spec: WorkloadSpec) -> dict:
    """Normalize unordered bindings only. Never split/expand/reinterpret argv or values."""
    body = WorkloadSpec.model_validate(spec).model_dump(mode="json")
    for key, by in (
        ("images", "architecture"),
        ("environment", "name"),
        ("secret_refs", "environment_name"),
        ("storage_refs", "mount_path"),
    ):
        body[key].sort(key=lambda item: item[by])
    return body


def adapters():
    return {
        "contract": "user-workload-adapters-v1",
        "adapters": [
            {
                "id": name,
                "kinds": list(a.kinds),
                "multiple_nodes": a.multiple_nodes,
                "reporting_modes": list(a.reporting_modes),
                "checkpoint_modes": list(a.checkpoint_modes),
                "process_layout": a.process_layout,
                "contract_supported": True,
                "execution_enabled": False,
            }
            for name, a in ADAPTERS.items()
        ],
    }


def plan_workload(spec, policy=None, *, now=None):
    spec = WorkloadSpec.model_validate(spec)
    adapter = ADAPTERS.get(spec.adapter)
    if (
        adapter is None
        or spec.kind not in adapter.kinds
        or (spec.resources.nodes > 1 and not adapter.multiple_nodes)
        or spec.reporting.mode not in adapter.reporting_modes
        or spec.checkpoint.mode not in adapter.checkpoint_modes
    ):
        raise DraftError("UnsupportedCapability", ("adapter", "kind", "reporting", "checkpoint"))
    r = spec.resources
    if adapter.process_layout != "torchrun" and r.processes_per_node != 1:
        raise DraftError("UnsupportedProcessLayout", ("resources.processes_per_node",))
    if (
        adapter.process_layout == "torchrun"
        and r.gpu_per_node
        and r.gpu_per_node != r.processes_per_node
    ):
        raise DraftError("GPUProcessMismatch", ("resources",))
    totals = {
        "nodes": r.nodes,
        "gpu": r.nodes * r.gpu_per_node,
        "cpu_millicores": r.nodes * r.cpu_millicores_per_node,
        "memory_bytes": r.nodes * r.memory_bytes_per_node,
    }
    preview = None
    if policy is not None:
        p = PolicySnapshot.model_validate(policy)
        now = now or datetime.now(UTC)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("aware planning time required")
        if now >= p.expires_at:
            raise DraftError("PolicyExpired", ("policy.expires_at",))
        if spec.project_id != p.project_id or r.pool_id != p.pool_id:
            raise DraftError("PolicyScopeMismatch", ("project_id", "resources.pool_id"))
        if spec.adapter not in p.allowed_adapters:
            raise DraftError("AdapterNotAllowed", ("adapter",))
        if spec.network_profile not in p.allowed_network_profiles:
            raise DraftError("NetworkProfileNotAllowed", ("network_profile",))
        if r.gpu_class and r.gpu_class not in p.allowed_gpu_classes:
            raise DraftError("GPUClassNotAllowed", ("resources.gpu_class",))
        if any(i.architecture not in p.allowed_architectures for i in spec.images):
            raise DraftError("ArchitectureNotAllowed", ("images",))
        if any(i.reference.split("/", 1)[0] not in p.allowed_registries for i in spec.images):
            raise DraftError("ImageRegistryNotAllowed", ("images",))
        exceeded = tuple(k for k, value in totals.items() if value > getattr(p.ceiling, k))
        if exceeded:
            raise DraftError("ResourceCeilingExceeded", exceeded)
        if spec.max_allocated_seconds > p.ceiling.max_allocated_seconds:
            raise DraftError("TimeLimitExceeded", ("max_allocated_seconds",))
        stores = {g.storage_id: g for g in p.storage_grants}
        if any(
            ref.storage_id not in stores
            or (not ref.read_only and not stores[ref.storage_id].writable)
            for ref in spec.storage_refs
        ):
            raise DraftError("StorageReferenceNotAllowed", ("storage_refs",))
        secrets = {g.secret_id: g for g in p.secret_grants}
        if any(
            ref.secret_id not in secrets or ref.key not in secrets[ref.secret_id].keys
            for ref in spec.secret_refs
        ):
            raise DraftError("SecretReferenceNotAllowed", ("secret_refs",))
        preview = {"revision": p.revision, "expires_at": p.expires_at.isoformat()}
    document = revision_document(spec)
    return {
        "contract": "user-workload-plan-v1",
        "state": "DraftValidatedNotAdmitted",
        "revision_sha256": hashlib.sha256(
            b"gpu-platform:user-workload:v1\x00" + canonical(document)
        ).hexdigest(),
        "kind": spec.kind,
        "adapter": spec.adapter,
        "resources": totals,
        "process_layout": adapter.process_layout,
        "declared_processes": r.nodes * r.processes_per_node
        if adapter.process_layout == "torchrun"
        else None,
        "max_allocated_seconds": spec.max_allocated_seconds,
        "resource_upper_bound": {
            "gpu_seconds": totals["gpu"] * spec.max_allocated_seconds,
            "cpu_millicore_seconds": totals["cpu_millicores"] * spec.max_allocated_seconds,
        },
        "policy_preview": preview,
        "eta": {"state": "unknown", "reason": "NoRuntimeReports"},
        "reporting_mode": spec.reporting.mode,
        "checkpoint_mode": spec.checkpoint.mode,
        "storage_references": len(spec.storage_refs),
        "secret_references": len(spec.secret_refs),
        "admission_required": True,
        "image_resolution_verified": False,
        "credit_quote": None,
        "reservation_created": False,
        "execution_enabled": False,
    }
