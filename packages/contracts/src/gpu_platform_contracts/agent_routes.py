"""Operator-declared CPU routing capabilities; not a live readiness attestation."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from gpu_platform_contracts.workloads import Architecture, Contract, SecretGrant, StorageGrant


class AgentRoute(Contract):
    contract: Literal["user-cpu-route-v1"]
    pool_id: UUID
    scope_id: UUID
    namespace_uid: UUID
    configuration_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    architecture: Architecture
    valid_until: AwareDatetime
    storage_grants: tuple[StorageGrant, ...] = Field(default=(), max_length=256)
    secret_grants: tuple[SecretGrant, ...] = Field(default=(), max_length=256)

    @model_validator(mode="after")
    def unique_grants(self):
        if len({g.storage_id for g in self.storage_grants}) != len(self.storage_grants) or len(
            {g.secret_id for g in self.secret_grants}
        ) != len(self.secret_grants):
            raise ValueError("duplicate route reference grants")
        return self

    def accepts(self, spec, now):
        storage = {g.storage_id: g for g in self.storage_grants}
        secrets = {g.secret_id: g for g in self.secret_grants}
        return (
            spec.adapter == "container-v1"
            and self.pool_id == spec.resources.pool_id
            and self.architecture in {i.architecture for i in spec.images}
            and self.valid_until > now
            and all(
                r.storage_id in storage and (r.read_only or storage[r.storage_id].writable)
                for r in spec.storage_refs
            )
            and all(
                r.secret_id in secrets and r.key in secrets[r.secret_id].keys
                for r in spec.secret_refs
            )
        )
