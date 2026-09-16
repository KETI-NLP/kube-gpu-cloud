from typing import Protocol
from uuid import UUID

from gpu_platform.domain.models import Actor


class IdentityRepository(Protocol):
    def authenticate(self, token_hash: str, exclusive: bool = False) -> Actor: ...
    def authorize(
        self, actor: Actor, project_id: UUID, action: str, owner: UUID | None = None
    ) -> None: ...
    def projects(self, actor: Actor) -> list[dict]: ...

    def for_admission(self, tenant_id: UUID, principal_id: UUID) -> Actor: ...
