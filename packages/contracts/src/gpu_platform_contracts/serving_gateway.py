"""Operator-only gateway identity and leader TLS material references."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints, model_validator

from gpu_platform_contracts.serving_routes import UserServingRoute
from gpu_platform_contracts.workload_bindings import Digest, ObjectRef
from gpu_platform_contracts.workloads import Contract

GATEWAY_LABEL = "gpu-platform.dev/serving-gateway"
TLS_ROOT = "/run/gpu-platform/serving-tls"
DNSName = Annotated[
    str,
    StringConstraints(
        strict=True,
        max_length=253,
        pattern=r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+$",
    ),
]


class ServingGatewayBinding(Contract):
    contract: Literal["user-serving-gateway-binding-v1"]
    gateway_id: UUID
    namespace: ObjectRef
    service_account: ObjectRef
    pod: ObjectRef
    pod_spec_sha256: Digest
    tls_secret: ObjectRef
    tls_resource_version: str = Field(strict=True, min_length=1, max_length=128)
    tls_server_name: DNSName
    ca_sha256: Digest
    port: int = Field(strict=True, ge=1024, le=65535)

    @model_validator(mode="after")
    def dedicated(self):
        if self.namespace.name == "default" or self.namespace.name.startswith("kube-"):
            raise ValueError("dedicated gateway namespace required")
        return self


class UserServingGatewayRoute(UserServingRoute):
    contract: Literal["user-serving-gateway-route-v1"]  # type: ignore[assignment]
    gateway_policy: ObjectRef
    client_policy: ObjectRef


ServingRoute = Annotated[
    UserServingRoute | UserServingGatewayRoute, Field(discriminator="contract")
]


def serving_route(value):
    from pydantic import TypeAdapter

    return TypeAdapter(ServingRoute).validate_python(value)
