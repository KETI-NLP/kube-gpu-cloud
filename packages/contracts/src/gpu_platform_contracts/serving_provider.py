"""Operator-only, fixed-scope transport configuration for an independent witness provider."""

from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from gpu_platform_contracts.serving_acceptance import EngineConfiguration, StrictModel
from gpu_platform_contracts.serving_backends import Digest


class PinnedEndpoint(StrictModel):
    server: str = Field(max_length=256)
    ca_sha256: Digest
    credential_sha256: Digest
    ca_file: str = Field(max_length=4096)
    token_file: str = Field(max_length=4096)

    @field_validator("server")
    @classmethod
    def origin(cls, value):
        return EngineConfiguration.fixed_origin(value)

    @field_validator("ca_file", "token_file")
    @classmethod
    def absolute(cls, value):
        if not Path(value).is_absolute() or ".." in Path(value).parts:
            raise ValueError("absolute operator path required")
        return value


class ReaderNode(StrictModel):
    name: str = Field(pattern=r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
    uid: UUID


class ServingProviderConfiguration(StrictModel):
    contract: Literal["serving-witness-provider-v1"]
    profile_id: UUID
    configuration_sha256: Digest
    group_id: UUID
    lws_uid: UUID
    cluster_uid: UUID
    namespace: str = Field(pattern=r"^gp-serving-[a-z0-9-]{1,40}$")
    namespace_uid: UUID
    scope_id: UUID
    nodes: tuple[ReaderNode, ReaderNode]
    service_account_uid: UUID
    authority_file: str = Field(max_length=4096)
    reader: PinnedEndpoint
    observer: PinnedEndpoint

    @field_validator("authority_file")
    @classmethod
    def absolute(cls, value):
        return PinnedEndpoint.absolute(value)

    @model_validator(mode="after")
    def separated(self):
        if len({n.name for n in self.nodes}) != 2 or len({n.uid for n in self.nodes}) != 2:
            raise ValueError("distinct nodes required")
        if (
            self.reader.server == self.observer.server
            or self.reader.credential_sha256 == self.observer.credential_sha256
            or len({self.reader.token_file, self.observer.token_file, self.authority_file}) != 3
        ):
            raise ValueError("separate reader/observer origins and credentials required")
        return self


class WitnessChallenge(StrictModel):
    contract: Literal["serving-live-challenge-v1"]
    nonce: Digest
    configuration_sha256: Digest
    graph_sha256: Digest
