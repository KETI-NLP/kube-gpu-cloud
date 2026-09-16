from typing import Protocol
from uuid import UUID

from gpu_platform.domain.models import Actor


class AccountingRepository(Protocol):
    def usage(self, actor: Actor, project_id: UUID) -> dict: ...
