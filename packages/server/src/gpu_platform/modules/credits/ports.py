from datetime import datetime
from typing import Protocol
from uuid import UUID

from gpu_platform.domain.credits import Rate


class CreditRepository(Protocol):
    """Internal persistence primitives; caller owns authorization, audit, and commit."""

    def publish(
        self, tenant: UUID, version: UUID, effective_at: datetime, rates: tuple[Rate, ...]
    ) -> dict: ...
    def account(self, tenant: UUID, project: UUID) -> dict: ...
    def pin(
        self, tenant: UUID, workload: UUID, version: UUID, tier: str, classes: dict[str, str]
    ) -> dict: ...
    def price(self, tenant: UUID, ledger_id: UUID) -> dict: ...
