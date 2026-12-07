"""Operator-only gateway identity and leader TLS material references."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, IPvAnyAddress, StringConstraints, model_validator

from gpu_platform_contracts.serving_routes import UserServingRoute
from gpu_platform_contracts.workload_bindings import Digest, KubeName, ObjectRef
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


class ControlTLSPeer(Contract):
    address: IPvAnyAddress
    port: int = Field(strict=True, ge=1024, le=65535)
    server_name: DNSName | IPvAnyAddress
    ca_sha256: Digest

    @model_validator(mode="after")
    def unicast(self):
        if any(
            (
                self.address.is_unspecified,
                self.address.is_multicast,
                self.address.is_loopback,
                self.address.is_link_local,
            )
        ):
            raise ValueError("explicit routable unicast peer required")
        return self


class ServingControlPlane(Contract):
    contract: Literal["user-serving-control-plane-v1"]
    frontend_address: IPvAnyAddress
    listen_port: int = Field(strict=True, ge=1024, le=65535)
    server_name: DNSName
    ca_sha256: Digest
    tls_secret: ObjectRef
    tls_resource_version: str = Field(strict=True, min_length=1, max_length=128)
    database: ControlTLSPeer
    kubernetes: ControlTLSPeer

    @model_validator(mode="after")
    def frontend(self):
        if any(
            (
                self.frontend_address.is_unspecified,
                self.frontend_address.is_multicast,
                self.frontend_address.is_loopback,
                self.frontend_address.is_link_local,
            )
        ):
            raise ValueError("explicit frontend host required")
        if str(self.kubernetes.server_name) != str(self.kubernetes.address):
            raise ValueError("Kubernetes transport requires literal-IP TLS identity")
        return self


class ServingControlGatewayBinding(ServingGatewayBinding):
    contract: Literal["user-serving-control-gateway-binding-v1"]  # type: ignore[assignment]
    control_plane: ServingControlPlane


class IdentityTLSPeer(ControlTLSPeer):
    # HTTPS identity providers commonly listen on privileged destination port443.
    port: int = Field(strict=True, ge=1, le=65535)


class ServingControllerPeer(Contract):
    namespace: ObjectRef
    release: KubeName
    attempt_id: UUID
    deployment_id: UUID
    scope_id: UUID

    def network_peer(self):
        return {
            "namespaceSelector": {
                "matchLabels": {"kubernetes.io/metadata.name": self.namespace.name}
            },
            "podSelector": {
                "matchLabels": {
                    "gpu-platform.dev/controller-access": self.release,
                    "gpu-platform.dev/controller-attempt": str(self.attempt_id),
                }
            },
        }


class ServingControlPlaneV2(ServingControlPlane):
    contract: Literal["user-serving-control-plane-v2"]  # type: ignore[assignment]
    identity: IdentityTLSPeer
    controller_peer: ServingControllerPeer | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class ServingControlGatewayBindingV2(ServingControlGatewayBinding):
    contract: Literal["user-serving-control-gateway-binding-v2"]  # type: ignore[assignment]
    control_plane: ServingControlPlaneV2


GatewayBinding = Annotated[
    ServingGatewayBinding | ServingControlGatewayBinding | ServingControlGatewayBindingV2,
    Field(discriminator="contract"),
]


def serving_gateway_binding(value):
    from pydantic import TypeAdapter

    return TypeAdapter(GatewayBinding).validate_python(value)


class UserServingControlRoute(UserServingGatewayRoute):
    contract: Literal["user-serving-control-route-v1"]  # type: ignore[assignment]


ServingRoute = Annotated[
    UserServingRoute | UserServingGatewayRoute | UserServingControlRoute,
    Field(discriminator="contract"),
]


def serving_route(value):
    from pydantic import TypeAdapter

    return TypeAdapter(ServingRoute).validate_python(value)
