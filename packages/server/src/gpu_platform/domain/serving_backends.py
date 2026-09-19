"""Trusted server composition, distinct from user supplied registration metadata."""

from dataclasses import dataclass
from typing import Annotated, Final, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_invocations import CompletionBackend

INVOCATION_AUDIENCE: Final = "gpu-platform:serving-invocation:v1"
TOKEN_PREFIX = "gpi_"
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


@dataclass(frozen=True)
class ResolvedBackend:
    descriptor: BackendDescriptor
    engine: CompletionBackend


class BackendCatalog(Protocol):
    """Local, side-effect-free lookup of already independently accepted engine profiles.

    Implementations must verify acceptance provenance and bind the fixed endpoint, CA,
    model, credential epoch and current cluster/node identity. A caller-supplied hash is
    not acceptance. resolve must perform no network I/O; witness runs outside transactions.
    The file adapter requires independent signed review and an explicit live witness provider.
    Default server composition does not activate it automatically.
    """

    def resolve(self, profile_id: str, group: dict) -> ResolvedBackend: ...


def descriptor_for(catalog, profile_id, group):
    if catalog is None:
        raise Problem("ServingBackendUnavailable", 503, "신뢰할 backend catalog가 없습니다.")
    try:
        resolved = catalog.resolve(str(profile_id), group)
        value = BackendDescriptor.model_validate(resolved.descriptor).model_dump(mode="json")
    except Exception:
        raise Problem(
            "ServingBackendUnavailable", 503, "수용 profile을 확인할 수 없습니다."
        ) from None
    expected = {
        "profile_id": str(profile_id),
        "group_id": str(group["id"]),
        "lws_uid": str(group["lws_uid"]),
        "cluster_uid": group["binding"]["cluster_uid"],
        "namespace_uid": group["binding"]["namespace_uid"],
    }
    nodes = sorted(r["node_uid"] for r in group["binding"]["ranks"])
    if (
        any(value[k] != v for k, v in expected.items())
        or sorted(value["node_uids"]) != nodes
        or len(set(nodes)) != 2
    ):
        raise Problem("ServingBackendBindingMismatch", 503, "수용 profile의 실행 신원이 다릅니다.")
    value["node_uids"] = sorted(value["node_uids"])
    return value, resolved.engine


def backend_revision(row):
    return 0 if row is None else 2 * row["generation"] - int(row["revoked_at"] is None)


def select_backend(repo, catalog, group, fallback):
    row = repo.latest(group["tenant_id"], group["deployment_id"])
    if row is None and catalog is None:
        return None, fallback
    repo.active(row)
    value, engine = descriptor_for(catalog, row["descriptor"]["profile_id"], group)
    if value != row["descriptor"]:
        raise Problem("ServingBackendChanged", 503, "backend 설정이나 수용 근거가 변경되었습니다.")
    return row, engine


def require_backend(repo, catalog, group, previous):
    current, _ = select_backend(repo, catalog, group, None)
    if (current["id"] if current else None) != (previous["id"] if previous else None):
        raise Problem("ServingBackendChanged", 409, "호출 중 backend 등록이 교체되었습니다.")
