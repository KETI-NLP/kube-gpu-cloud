"""Strict local catalog and independently signed GPU trial review contracts."""

import ipaddress
from datetime import timedelta
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from gpu_platform_contracts.serving_backends import Digest

CHECKS = frozenset({"model", "two_node_ranks", "completion", "worker_recovery", "cleanup"})
PublicKey = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AcceptanceAuthority(StrictModel):
    issuer_id: UUID
    epoch: UUID
    public_key: PublicKey


class EngineConfiguration(StrictModel):
    profile_id: UUID
    group_id: UUID
    lws_uid: UUID
    cluster_uid: UUID
    namespace_uid: UUID
    node_uids: tuple[UUID, UUID]
    # Images correspond to node_uids by position; the exact ordering is signed.
    image_sha256: tuple[Digest, Digest]
    model: Literal["trial-model"]
    model_sha256: Digest
    server: str = Field(max_length=256)
    ca_sha256: Digest
    credential_epoch: UUID
    credential_sha256: Digest

    @field_validator("server")
    @classmethod
    def fixed_origin(cls, value):
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.password is not None
            or url.path
            or url.query
            or url.fragment
            or "%" in url.hostname
            or url.port == 0
        ):
            raise ValueError("fixed IP HTTPS origin required")
        address = ipaddress.ip_address(url.hostname)
        host = f"[{address}]" if address.version == 6 else str(address)
        if value != f"https://{host}:{url.port or 443}":
            raise ValueError("canonical IP HTTPS origin with explicit port required")
        return value

    @field_validator("node_uids")
    @classmethod
    def two_nodes(cls, value):
        if len(set(value)) != 2:
            raise ValueError("two distinct nodes required")
        return value


class AcceptanceBody(StrictModel):
    contract: Literal["serving-acceptance-v1"]
    issuer_id: UUID
    epoch: UUID
    acceptance_id: UUID
    trial_id: UUID
    environment: Literal["real-gpu"]
    configuration_sha256: Digest
    started_at: AwareDatetime
    completed_at: AwareDatetime
    expires_at: AwareDatetime
    checks: dict[str, Digest]

    @model_validator(mode="after")
    def valid_review(self):
        if set(self.checks) != CHECKS or len(set(self.checks.values())) != len(CHECKS):
            raise ValueError("five distinct required trial artifacts required")
        if not self.started_at <= self.completed_at < self.expires_at:
            raise ValueError("invalid acceptance chronology")
        if self.expires_at - self.started_at > timedelta(hours=24):
            raise ValueError("acceptance window exceeds 24 hours")
        return self


class AcceptanceBundle(StrictModel):
    body: AcceptanceBody
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")


class CatalogProfile(StrictModel):
    configuration: EngineConfiguration
    acceptance_sha256: Digest
    ca_file: str = Field(max_length=4096)
    token_file: str = Field(max_length=4096)
    bundle_file: str = Field(max_length=4096)
    artifacts: dict[str, str]

    @model_validator(mode="after")
    def local_files(self):
        from pathlib import Path

        if set(self.artifacts) != CHECKS:
            raise ValueError("required artifacts missing")
        paths = [self.ca_file, self.token_file, self.bundle_file, *self.artifacts.values()]
        if any(not Path(p).is_absolute() or ".." in Path(p).parts for p in paths):
            raise ValueError("absolute local paths required")
        if len(set(paths)) != len(paths):
            raise ValueError("separate artifact and credential files required")
        return self


class CatalogConfiguration(StrictModel):
    contract: Literal["serving-catalog-v1"]
    authority: AcceptanceAuthority
    profiles: tuple[CatalogProfile, ...] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def distinct_profiles(self):
        ids = [p.configuration.profile_id for p in self.profiles]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate catalog profile")
        return self
