"""Independent runtime testimony, separate from GPU acceptance and termination receipts."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field

from gpu_platform_contracts.serving_acceptance import StrictModel
from gpu_platform_contracts.serving_backends import Digest


class WitnessAuthority(StrictModel):
    source_id: UUID
    epoch: UUID
    public_key: Digest
    profile_id: UUID
    configuration_sha256: Digest
    # Operator-reviewed capability evidence reference; not itself proof of capability.
    capability_acceptance_sha256: Digest
    valid_until: AwareDatetime


class WitnessRoot(StrictModel):
    contract: Literal["serving-witness-authority-v1"]
    authority: WitnessAuthority


class RuntimeRank(StrictModel):
    rank: int = Field(strict=True, ge=0, le=1)
    pod_uid: UUID
    node_uid: UUID
    container_id: str = Field(min_length=1, max_length=512)
    restart_count: int = Field(strict=True, ge=0, lt=2**31)
    image_sha256: Digest
    model_sha256: Digest


class WitnessBody(StrictModel):
    contract: Literal["serving-live-witness-v1"]
    source_id: UUID
    epoch: UUID
    nonce: Digest
    configuration_sha256: Digest
    graph_sha256: Digest
    observed_at: AwareDatetime
    ranks: tuple[RuntimeRank, RuntimeRank]


class WitnessEnvelope(StrictModel):
    body: WitnessBody
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")
