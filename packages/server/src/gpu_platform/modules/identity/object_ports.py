from typing import Protocol


class ExecutionObjectRepository(Protocol):
    def read(self, lease, attempt_id) -> dict: ...

    def log_container(self, lease) -> str: ...
