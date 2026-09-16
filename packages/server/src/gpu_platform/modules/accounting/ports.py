from typing import Protocol
from uuid import UUID

from gpu_platform.domain.models import Actor, RuntimeResult


class AccountingRepository(Protocol):
    def usage(self, actor: Actor, project_id: UUID) -> dict: ...

    def record(self, workload: dict, result: RuntimeResult, reservation: dict | None) -> bool: ...
    def workload_time(self, workload: dict) -> dict: ...
