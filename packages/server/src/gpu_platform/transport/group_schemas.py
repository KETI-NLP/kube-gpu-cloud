"""Pinned fixed-profile group identities; no credentials or connection settings."""

from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from gpu_platform.transport.checkpoint_schemas import CheckpointExecution, CheckpointStorage
from gpu_platform.transport.schemas import Input


class RankScope(Input):
    node_name: str = Field(min_length=1, max_length=253, pattern=r"^[a-z0-9][a-z0-9.-]*$")
    node_uid: UUID
    architecture: Literal["amd64", "arm64"]
    image: str = Field(max_length=512, pattern=r"^[a-zA-Z0-9./:_-]+@sha256:[a-f0-9]{64}$")


class VolcanoScope(Input):
    profile: Literal[
        "ddp-volcano-smoke-v1", "ddp-volcano-fault-probe-v1", "ddp-volcano-checkpoint-report-v1"
    ]
    queue_name: str = Field(pattern=r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
    queue_uid: UUID


class GroupScope(Input):
    volcano: VolcanoScope | None = None
    checkpoint_storage: CheckpointStorage | None = None
    checkpoint_execution: CheckpointExecution | None = None
    rendezvous_profile: Literal["cluster-ip-v1"] | None = None
    report_profile: Literal["pod-log-v1", "pod-log-v2"] | None = None
    namespace_uid: UUID
    ranks: list[RankScope] = Field(min_length=2, max_length=2)
    hold_seconds: Literal[0, 20] = 0

    @model_validator(mode="after")
    def distinct(self):
        if (
            len({r.node_uid for r in self.ranks}) != 2
            or len({r.node_name for r in self.ranks}) != 2
        ):
            raise ValueError("two distinct pinned nodes required")
        return self


class RankReference(Input):
    job_uid: UUID | None
    pod_uids: list[UUID] = Field(max_length=1)


class GroupReference(Input):
    podgroup_uid: UUID | None = None
    scope: GroupScope
    service_uid: UUID | None
    ranks: list[RankReference] = Field(min_length=2, max_length=2)
