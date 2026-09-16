"""Report value contract only; no delivery/checkpoint capability advertised yet."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Progress:
    attempt_id: UUID
    producer_boot_id: UUID
    seq: int
    completed: int
    total: int | None
    unit: str = "step"

    def __post_init__(self):
        if (
            self.seq < 1
            or self.completed < 0
            or (self.total is not None and self.total < self.completed)
        ):
            raise ValueError("invalid progress")
