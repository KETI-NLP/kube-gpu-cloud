"""Separate logical artifacts, runtime layout, and per-rank loaded bytes.

These operator-internal v2 contracts do not expand the v1 trial API or activate serving.
"""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from gpu_platform_contracts.serving_acceptance import StrictModel
from gpu_platform_contracts.serving_backends import Digest


class TensorInventory(StrictModel):
    inventory_sha256: Digest
    tensor_count: int = Field(strict=True, ge=1, le=100_000)
    total_bytes: int = Field(strict=True, ge=0, le=2**50)


class RankExpectation(StrictModel):
    rank: int = Field(strict=True, ge=0, le=1023)
    tensors: TensorInventory


class ModelLayout(StrictModel):
    contract: Literal["serving-model-layout-v1"]
    # An opaque content identity, independent of a user's model name or repository URL.
    model_bundle_sha256: Digest
    file_lock_sha256: Digest
    runtime_adapter_sha256: Digest
    # Parallelism, architecture, dtype, quantization and transformations are locked here.
    execution_layout_sha256: Digest
    ranks: tuple[RankExpectation, ...] = Field(min_length=1, max_length=1024)

    @model_validator(mode="after")
    def ordered(self):
        if [r.rank for r in self.ranks] != list(range(len(self.ranks))):
            raise ValueError("complete ordered rank layout required")
        return self


class RankIdentity(StrictModel):
    rank: int = Field(strict=True, ge=0, le=1023)
    pod_uid: UUID
    node_uid: UUID
    container_id: str = Field(min_length=1, max_length=512)
    restart_count: int = Field(strict=True, ge=0, lt=2**31)
    image_sha256: Digest
    worker_epoch: UUID
    model_generation: int = Field(strict=True, ge=1, lt=2**63)


class MeasuredRank(RankIdentity):
    tensors: TensorInventory


class MeasurementChallenge(StrictModel):
    contract: Literal["serving-tensor-challenge-v2"]
    nonce: Digest
    configuration_sha256: Digest
    graph_sha256: Digest
    layout_sha256: Digest


class MeasurementPolicy(StrictModel):
    source_id: UUID
    epoch: UUID
    public_key: Digest
    configuration_sha256: Digest
    graph_sha256: Digest
    valid_until: AwareDatetime
    layout: ModelLayout
    identities: tuple[RankIdentity, ...] = Field(min_length=1, max_length=1024)

    @model_validator(mode="after")
    def complete(self):
        if [r.rank for r in self.identities] != [r.rank for r in self.layout.ranks]:
            raise ValueError("identity/layout rank mismatch")
        if len({r.worker_epoch for r in self.identities}) != len(self.identities):
            raise ValueError("distinct worker process epochs required")
        return self


class MeasurementBody(StrictModel):
    contract: Literal["serving-tensor-witness-v2"]
    source_id: UUID
    epoch: UUID
    challenge: MeasurementChallenge
    observed_at: AwareDatetime
    ranks: tuple[MeasuredRank, ...] = Field(min_length=1, max_length=1024)


class MeasurementEnvelope(StrictModel):
    body: MeasurementBody
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")
