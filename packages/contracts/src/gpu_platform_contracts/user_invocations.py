"""Model-independent, bounded JSON invocation. No streaming or user-selected URL."""

import json
import math
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, IPvAnyAddress, model_validator

from gpu_platform_contracts.workload_bindings import Digest
from gpu_platform_contracts.workloads import Contract


def bounded_json(value, limit):
    def visit(v, depth=0):
        if depth > 16:
            raise ValueError("JSON nesting limit")
        if v is None or type(v) in (bool, str, int):
            return
        if type(v) is float and math.isfinite(v):
            return
        if type(v) is dict and all(type(k) is str for k in v):
            for item in v.values():
                visit(item, depth + 1)
            return
        if type(v) is list:
            for item in v:
                visit(item, depth + 1)
            return
        raise ValueError("JSON values required")

    if type(value) is not dict:
        raise ValueError("JSON object required")
    visit(value)
    if (
        len(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode())
        > limit
    ):
        raise ValueError("JSON byte limit")
    return value


class UserInvocationInput(Contract):
    payload: dict

    @model_validator(mode="after")
    def bounded(self):
        bounded_json(self.payload, 32768)
        return self


class UserInvocationWitness(Contract):
    contract: Literal["user-serving-json-witness-v1"]
    group_id: UUID
    lws_uid: UUID
    pod_uids: tuple[UUID, ...] = Field(min_length=2, max_length=2)
    leader_uid: UUID
    leader_ip: IPvAnyAddress
    observed_at: AwareDatetime

    @model_validator(mode="after")
    def identities(self):
        if len(set(self.pod_uids)) != 2 or self.leader_uid not in self.pod_uids:
            raise ValueError("two distinct pods and bound leader required")
        return self


class UserBackendDescriptor(Contract):
    contract: Literal["user-serving-json-backend-v1"]
    profile_id: UUID
    group_id: UUID
    lws_uid: UUID
    cluster_uid: UUID
    namespace_uid: UUID
    configuration_sha256: Digest
    profile_generation: int | None = Field(default=None, strict=True, ge=1, le=2**63 - 1)
    profile_sha256: Digest | None = None
    audience: Literal["gpu-platform:serving-invocation:v1"]
