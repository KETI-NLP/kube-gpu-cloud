from typing import Protocol

from gpu_platform.domain.models import Delivery, RuntimeResult
from gpu_platform.modules.accounting.ports import AccountingRepository
from gpu_platform.modules.agents.ports import AgentRepository
from gpu_platform.modules.credits.ports import (
    CreditExecutionRepository,
    CreditManagementRepository,
    CreditRepository,
)
from gpu_platform.modules.identity.ports import IdentityRepository
from gpu_platform.modules.investigations.ports import InvestigationRepository
from gpu_platform.modules.operations.ports import OperationsRepository
from gpu_platform.modules.policy.ports import PolicyRepository
from gpu_platform.modules.workloads.ports import WorkloadRepository


class UnitOfWork(Protocol):
    identity: IdentityRepository
    workloads: WorkloadRepository
    operations: OperationsRepository
    accounting: AccountingRepository
    credit_execution: CreditExecutionRepository
    credits: CreditRepository
    credit_management: CreditManagementRepository
    policy: PolicyRepository
    agents: AgentRepository
    investigations: InvestigationRepository

    def __enter__(self) -> "UnitOfWork": ...
    def __exit__(self, exc_type, exc, tb) -> None: ...
    def commit(self) -> None: ...


class Runtime(Protocol):
    def apply(self, delivery: Delivery) -> RuntimeResult | None: ...
    def observe(self, attempt_id) -> RuntimeResult: ...
