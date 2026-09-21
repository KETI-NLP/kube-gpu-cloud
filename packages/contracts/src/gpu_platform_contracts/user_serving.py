"""User-selected LWS programs. This contract does not grant cluster or invocation access."""

import hashlib
from typing import Literal

from pydantic import Field, model_validator

from gpu_platform_contracts.planning import canonical, plan_workload
from gpu_platform_contracts.workloads import Contract, Text, WorkloadSpec

PROFILE = "user-lws-v1"


class ServingOptions(Contract):
    contract: Literal["user-serving-options-v1"] = "user-serving-options-v1"
    port: int = Field(strict=True, ge=1024, le=65535, default=8080)
    # Both programs receive LWS_LEADER_ADDRESS/LWS_WORKER_INDEX from the controller.
    worker_argv: tuple[Text, ...] | None = Field(default=None, min_length=1, max_length=256)
    process_guard: Literal["python3-v1"] = "python3-v1"

    @model_validator(mode="after")
    def argv_limit(self):
        if self.worker_argv is not None and (
            not self.worker_argv[0] or sum(len(v.encode("utf-8")) for v in self.worker_argv) > 65536
        ):
            raise ValueError("nonempty executable and bounded worker argv required")
        return self


class UserServingDraft(Contract):
    name: str = Field(strict=True, min_length=1, max_length=100, pattern=r"\S")
    spec: WorkloadSpec
    options: ServingOptions = Field(default_factory=ServingOptions)

    @model_validator(mode="after")
    def supported(self):
        s = self.spec
        if (
            s.adapter != "lws-v1"
            or s.kind != "serving"
            or s.resources.nodes != 2
            or s.resources.processes_per_node != 1
            or not 60 <= s.max_allocated_seconds <= 870
            or s.reporting.mode != "none"
            or s.checkpoint.mode != "none"
        ):
            raise ValueError("two-node LWS, 60..870 seconds, no report/checkpoint required")
        if any(r.mount_path == "/tmp" or r.mount_path.startswith("/tmp/") for r in s.storage_refs):
            raise ValueError("scratch path is runtime owned")
        return self


def serving_plan(draft, policy=None, *, now=None):
    d = UserServingDraft.model_validate(draft)
    p = plan_workload(d.spec, policy, now=now)
    r = d.spec.resources
    return {
        "project_id": str(d.spec.project_id),
        "profile": PROFILE,
        "state": "PlannedNotAdmitted",
        "revision_sha256": p["revision_sha256"],
        "options_sha256": hashlib.sha256(canonical(d.options.model_dump(mode="json"))).hexdigest(),
        "resources": {
            "replica_groups": 1,
            "nodes_per_group": r.nodes,
            "gpu_per_node": r.gpu_per_node,
            "cpu_millicores_per_node": r.cpu_millicores_per_node,
            "memory_bytes_per_node": r.memory_bytes_per_node,
        },
        "max_allocated_seconds": d.spec.max_allocated_seconds,
        "resource_upper_bound": p["resource_upper_bound"],
        "endpoint": None,
        "execution_enabled": False,
        "reservation_created": False,
        "credit_quote": None,
        "required_checks": [
            "CurrentUserPolicyAndReferences",
            "CurrentClusterAndNodeIdentity",
            "AtomicQuotaAndCreditAdmission",
            "DurableGroupDeadlineAndRelease",
            "AuthenticatedUserInferenceGateway",
        ],
    }
