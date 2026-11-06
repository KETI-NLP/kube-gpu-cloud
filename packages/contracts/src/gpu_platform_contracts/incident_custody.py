"""Bounded forensic references, NOT signed host evidence or release authority."""

from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from gpu_platform_contracts.workload_bindings import Digest, NodeBinding
from gpu_platform_contracts.workloads import Contract

PROFILE = "incident-pre-native-custody/v1"
EVENT = "LostEvidencePreNativeCustodyRetained"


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


class OriginalNodeCustody(Contract):
    node: NodeBinding
    boot_id: UUID
    native_attempt_id: UUID
    bootstrap_ready_sha256: Digest
    prepared_template_sha256: Digest
    S1_metadata_sha256: Digest
    S1_metadata_bytes: int = Field(strict=True, gt=0, le=1048576)
    S1_header_sha256: Digest
    S1_head: Digest
    terminal_artifact_sha256: Digest
    terminal_exit_code: int = Field(strict=True, ge=0, le=0)
    terminal: OriginalTerminal


class PreNativeCustody(Contract):
    profile: Literal["incident-pre-native-custody/v1"]
    cluster_uid: UUID
    group_id: UUID
    attempt_id: UUID
    nodes: list[OriginalNodeCustody] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def identities(self):
        for values in (
            [n.node.uid for n in self.nodes],
            [n.node.rank for n in self.nodes],
            [n.native_attempt_id for n in self.nodes],
        ):
            if len(values) != len(set(values)):
                raise ValueError("unique original node/rank/native attempts required")
        if [n.node.rank for n in self.nodes] != sorted(n.node.rank for n in self.nodes):
            raise ValueError("original rank order required")
        return self


class IncidentCustodyInput(Contract):
    incident_id: UUID
    request_sha256: Digest
    plan_sha256: Digest
    custody: PreNativeCustody
    reason: str = Field(strict=True, min_length=1, max_length=500, pattern=r"\S")
