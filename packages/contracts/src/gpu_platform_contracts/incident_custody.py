"""Bounded forensic references, NOT signed host evidence or release authority."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, TypeAdapter, model_validator

from gpu_platform_contracts.workload_bindings import Digest, NodeBinding
from gpu_platform_contracts.workloads import Contract, absolute_path

PROFILE = "incident-pre-native-custody/v1"
EVENT = "LostEvidencePreNativeCustodyRetained"
LOST_PROFILE = "incident-original-terminal-loss-custody/v1"
LOST_EVENT = "LostEvidenceOriginalTerminalLossRetained"
EVENTS = (EVENT, LOST_EVENT)


class OriginalTerminal(Contract):
    event: Literal["NativeExecutionCredentialsClosed"]
    original_FDs_closed: bool = Field(strict=True)
    original_namespace_restored: bool = Field(strict=True)
    bootstrap_journal_prepared: bool = Field(strict=True)
    no_runtime_attempt: bool = Field(strict=True)
    no_S1_or_GPU_effects: bool = Field(strict=True)
    normal_route_restoration_checked: bool = Field(strict=True)
    private_credentials_removed: bool = Field(strict=True)
    native_root_preserved: bool = Field(strict=True)
    authority: bool = Field(strict=True)

    @model_validator(mode="after")
    def pre_native(self):
        if not all(
            getattr(self, k)
            for k in (
                "original_FDs_closed",
                "original_namespace_restored",
                "bootstrap_journal_prepared",
                "no_runtime_attempt",
                "private_credentials_removed",
                "native_root_preserved",
            )
        ) or any(
            getattr(self, k)
            for k in (
                "no_S1_or_GPU_effects",
                "normal_route_restoration_checked",
                "authority",
            )
        ):
            raise ValueError("original pre-native terminal reference required, not authority")
        return self


class OriginalStoreReference(Contract):
    node: NodeBinding
    boot_id: UUID
    native_attempt_id: UUID
    bootstrap_ready_sha256: Digest
    prepared_template_sha256: Digest
    S1_metadata_sha256: Digest
    S1_metadata_bytes: int = Field(strict=True, gt=0, le=1048576)
    S1_header_sha256: Digest
    S1_head: Digest


class OriginalNodeCustody(OriginalStoreReference):
    terminal_artifact_sha256: Digest
    terminal_exit_code: int = Field(strict=True, ge=0, le=0)
    terminal: OriginalTerminal


class OriginalHolderReference(Contract):
    """Declared scope to verify later, never a current Pod/kernel end claim."""

    namespace: str = Field(
        strict=True, min_length=1, max_length=63, pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$"
    )
    namespace_uid: UUID
    pod_name: str = Field(
        strict=True, min_length=1, max_length=253, pattern=r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$"
    )
    pod_uid: UUID
    container_id: str = Field(strict=True, pattern=r"^containerd://[a-f0-9]{64}$")
    cgroup: str = Field(strict=True, min_length=2, max_length=4096, pattern=r"^/")

    @model_validator(mode="after")
    def confined(self):
        absolute_path(self.cgroup)
        return self


class LostOriginalTerminal(OriginalStoreReference):
    terminal_status: Literal["OriginalTerminalLost"]
    transport_exit_code: int | None = Field(strict=True, ge=-255, le=255)
    original_holder: OriginalHolderReference


def unique_nodes(nodes):
    for values in (
        [n.node.uid for n in nodes],
        [n.node.rank for n in nodes],
        [n.native_attempt_id for n in nodes],
    ):
        if len(values) != len(set(values)):
            raise ValueError("unique original node/rank/native attempts required")
    if [n.node.rank for n in nodes] != sorted(n.node.rank for n in nodes):
        raise ValueError("original rank order required")


class PreNativeCustody(Contract):
    profile: Literal["incident-pre-native-custody/v1"]
    cluster_uid: UUID
    group_id: UUID
    attempt_id: UUID
    nodes: list[OriginalNodeCustody] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def identities(self):
        unique_nodes(self.nodes)
        return self


class TerminalLossCustody(Contract):
    profile: Literal["incident-original-terminal-loss-custody/v1"]
    cluster_uid: UUID
    group_id: UUID
    attempt_id: UUID
    nodes: list[OriginalNodeCustody | LostOriginalTerminal] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def identities(self):
        unique_nodes(self.nodes)
        if not any(type(n) is LostOriginalTerminal for n in self.nodes):
            raise ValueError(
                "terminal-loss profile requires an actually missing terminal reference"
            )
        return self


Custody = Annotated[PreNativeCustody | TerminalLossCustody, Field(discriminator="profile")]


def parse_custody(value):
    return TypeAdapter(Custody).validate_python(value)


class IncidentCustodyInput(Contract):
    incident_id: UUID
    request_sha256: Digest
    plan_sha256: Digest
    custody: Custody
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")
