from typing import Protocol
from uuid import UUID

from gpu_platform.domain.models import Actor, Delivery


class OperationsRepository(Protocol):
    def replay(
        self, actor: Actor, project: UUID, action: str, key: str, request_hash: str
    ) -> dict | None: ...
    def remember(
        self, actor: Actor, project: UUID, action: str, key: str, request_hash: str, response: dict
    ) -> None: ...
    def create(
        self,
        actor: Actor,
        project: UUID,
        workload: UUID,
        attempt: UUID,
        action: str,
        generation: int,
        payload: dict | None = None,
    ) -> UUID: ...
    def get(self, actor: Actor, operation_id: UUID) -> dict: ...
    def audit(
        self,
        actor: Actor,
        project: UUID | None,
        action: str,
        target: UUID,
        detail: dict | None = None,
    ) -> None: ...
    def claim(self, lease_seconds: int) -> Delivery | None: ...
    def owned(self, delivery: Delivery) -> bool: ...
    def complete(self, delivery: Delivery, applied: bool) -> None: ...
    def retry(self, delivery: Delivery, error: str) -> None: ...
    def reconcile(self) -> int: ...

    def audit_page(
        self,
        actor: Actor,
        project: UUID | None,
        target: UUID | None,
        limit: int,
        after: tuple | None,
    ) -> list[dict]: ...

    def defer(self, delivery: Delivery) -> None: ...
