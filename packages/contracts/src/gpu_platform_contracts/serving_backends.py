"""Shared serving validation contracts, independent of server composition."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class BackendDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    profile_id: UUID
    group_id: UUID
    lws_uid: UUID
    cluster_uid: UUID
    namespace_uid: UUID
    node_uids: list[UUID] = Field(min_length=2, max_length=2)
    acceptance_sha256: Digest
    configuration_sha256: Digest
    credential_epoch: UUID
    audience: Literal["gpu-platform:serving-invocation:v1"]
    model: Literal["trial-model"]
