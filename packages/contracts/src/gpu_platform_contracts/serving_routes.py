"""Private operator authorization for one prepared group, not a user API payload."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from gpu_platform_contracts.workload_bindings import Digest, ObjectRef
from gpu_platform_contracts.workloads import Contract


class ControllerPin(Contract):
    role: Literal["lws", "volcano-scheduler", "volcano-controller", "volcano-admission"]
    namespace: ObjectRef
    deployment: ObjectRef
    spec_sha256: Digest


class WebhookPin(Contract):
    kind: Literal["MutatingWebhookConfiguration", "ValidatingWebhookConfiguration"]
    object: ObjectRef
    webhooks_sha256: Digest


class UserServingRoute(Contract):
    contract: Literal["user-serving-isolated-route-v1"]
    tenant_id: UUID
    project_id: UUID
    pool_id: UUID
    group_id: UUID
    attempt_id: UUID
    runtime_sha256: Digest
    manifest_sha256: Digest
    network_policy: ObjectRef
    dns_service: ObjectRef
    dns_spec_sha256: Digest
    dns_pod_labels: dict[str, str] = Field(min_length=1, max_length=16)
    controllers: tuple[ControllerPin, ...] = Field(min_length=4, max_length=4)
    lws_webhooks: tuple[WebhookPin, ...] = Field(min_length=2, max_length=2)
    issued_at: AwareDatetime
    expires_at: AwareDatetime

    @model_validator(mode="after")
    def bounded(self):
        if not 0 < (self.expires_at - self.issued_at).total_seconds() <= 900:
            raise ValueError("route lifetime must be positive and at most 900 seconds")
        if (
            len({p.role for p in self.controllers}) != 4
            or len({(p.namespace.name, p.deployment.name) for p in self.controllers}) != 4
        ):
            raise ValueError("four distinct serving controllers required")
        if len({p.kind for p in self.lws_webhooks}) != 2:
            raise ValueError("both LWS mutation and validation webhook pins required")
        return self
