from typing import Protocol
from uuid import UUID

from gpu_platform.domain.models import Actor


class IdentityRepository(Protocol):
    def authenticate(self, token_hash: str) -> Actor: ...
    def authorize(
        self, actor: Actor, project_id: UUID, action: str, owner: UUID | None = None
    ) -> None: ...
    def projects(self, actor: Actor) -> list[dict]: ...
