"""Reusable operator-approved user-serving engine profiles."""

import ipaddress
import re
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import AwareDatetime, Field, field_validator, model_validator

from gpu_platform_contracts.serving_gateway import DNSName
from gpu_platform_contracts.workload_bindings import Digest
from gpu_platform_contracts.workloads import Contract


class ServingEngineProfile(Contract):
    contract: Literal["user-serving-engine-profile-v1"]
    profile_id: UUID
    tenant_id: UUID
    project_id: UUID
    protocol: Literal["user-serving-json-v1"]
    server: str
    path: str
    ca_sha256: Digest
    tls_server_name: DNSName | None = None
    readiness_path: Literal["/health/ready"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    issued_at: AwareDatetime
    expires_at: AwareDatetime

    @field_validator("server")
    @classmethod
    def fixed_https_ip(cls, value):
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or url.path
            or url.query
            or url.fragment
            or "%" in url.hostname
            or url.port is None
            or not 1024 <= url.port <= 65535
        ):
            raise ValueError("fixed HTTPS IP and explicit non-privileged port required")
        address = ipaddress.ip_address(url.hostname)
        host = f"[{address}]" if address.version == 6 else str(address)
        return f"https://{host}:{url.port}"

    @field_validator("path")
    @classmethod
    def fixed_path(cls, value):
        if not re.fullmatch(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", value):
            raise ValueError("fixed HTTPS path required")
        return value

    @model_validator(mode="after")
    def bounded_lease(self):
        issued_offset = self.issued_at.utcoffset()
        expires_offset = self.expires_at.utcoffset()
        if (
            issued_offset is None
            or expires_offset is None
            or issued_offset.total_seconds() != 0
            or expires_offset.total_seconds() != 0
            or not self.issued_at < self.expires_at
            or (self.expires_at - self.issued_at).total_seconds() > 30 * 24 * 60 * 60
        ):
            raise ValueError("bounded UTC approval lease required")
        return self


class ServingEngineProfilePublication(Contract):
    profile: ServingEngineProfile
    reason: str = Field(strict=True, min_length=1, max_length=500)


class ServingEngineProfileRevocation(Contract):
    reason: str = Field(strict=True, min_length=1, max_length=500)
