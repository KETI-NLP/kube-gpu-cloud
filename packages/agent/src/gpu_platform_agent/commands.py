"""Wire-independent command identity; no server or Kubernetes dependencies."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CommandIdentity:
    cluster_id: UUID
    attempt_id: UUID
    epoch: int
    generation: int
    action: str
    grant_revision: int | None = None
    request_id: UUID | None = None

    def effect_key(self) -> tuple:
        if self.epoch < 1 or self.generation < 1:
            raise ValueError("epoch and generation must be positive")
        base = (self.cluster_id, self.attempt_id, self.epoch, self.generation, self.action)
        if self.action in {"Prepare", "Stop"}:
            if self.grant_revision is not None or self.request_id is not None:
                raise ValueError("unexpected discriminator")
            return base
        if (
            self.action == "Authorize"
            and self.grant_revision is not None
            and self.grant_revision > 0
            and self.request_id is None
        ):
            return (*base, self.grant_revision)
        if (
            self.action in {"Checkpoint", "Snapshot"}
            and self.request_id is not None
            and self.grant_revision is None
        ):
            return (*base, self.request_id)
        raise ValueError("unsupported or incomplete command identity")


class ContiguousAck:
    def __init__(self, through: int = 0):
        self.through = through
        self.pending: set[int] = set()

    def stored(self, seq: int) -> int:
        if seq < 1:
            raise ValueError("sequence must be positive")
        if seq > self.through:
            self.pending.add(seq)
        while self.through + 1 in self.pending:
            self.pending.remove(self.through + 1)
            self.through += 1
        return self.through
