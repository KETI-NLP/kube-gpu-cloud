from typing import Protocol

from gpu_platform.domain.models import Delivery, RuntimeResult
from gpu_platform.modules.accounting.ports import AccountingRepository
from gpu_platform.modules.agents.ports import AgentRepository
from gpu_platform.modules.checkpoints.ports import CheckpointRepository
from gpu_platform.modules.checkpoints.user_ports import UserCheckpointRepository
from gpu_platform.modules.credits.ports import (
    CreditCorrectionsRepository,
    CreditExecutionRepository,
    CreditManagementRepository,
    CreditPeriodsRepository,
    CreditRepository,
)
from gpu_platform.modules.identity.access_ports import AccessLeaseRepository
from gpu_platform.modules.identity.cluster_ports import ClusterSessionRepository
from gpu_platform.modules.identity.credential_ports import AccessCredentialRepository
from gpu_platform.modules.identity.object_ports import ExecutionObjectRepository
from gpu_platform.modules.identity.ports import IdentityRepository
from gpu_platform.modules.identity.provider_ports import ReaderProviderRepository
from gpu_platform.modules.inventory.ports import InventoryLinksRepository, InventoryRepository
from gpu_platform.modules.investigations.ports import InvestigationRepository
from gpu_platform.modules.observations.ports import (
    ObservationArchiveRepository,
    ObservationRepository,
    ObservationReviewRepository,
)
from gpu_platform.modules.operations.ports import OperationsRepository
from gpu_platform.modules.policy.ports import PolicyRepository
from gpu_platform.modules.recovery.ports import RecoveryRepository
from gpu_platform.modules.reporting.ports import ReportRepository
from gpu_platform.modules.serving.ports import (
    ServingGroupRepository,
    ServingMeteringRepository,
    ServingObservationRepository,
    ServingRepository,
)
from gpu_platform.modules.workloads.ports import WorkloadRepository
from gpu_platform.modules.workloads.user_ports import UserWorkloadRepository


class UnitOfWork(Protocol):
    user_workloads: UserWorkloadRepository
    observation_archive: ObservationArchiveRepository
    observation_review: ObservationReviewRepository
    observations: ObservationRepository
    user_checkpoints: UserCheckpointRepository
    checkpoints: CheckpointRepository
    identity: IdentityRepository
    access_leases: AccessLeaseRepository
    cluster_sessions: ClusterSessionRepository
    access_credentials: AccessCredentialRepository
    execution_objects: ExecutionObjectRepository
    reader_providers: ReaderProviderRepository
    workloads: WorkloadRepository
    serving: ServingRepository
    serving_groups: ServingGroupRepository
    serving_metering: ServingMeteringRepository
    serving_observations: ServingObservationRepository
    serving_engine_profiles: object
    serving_scopes: object
    operations: OperationsRepository
    accounting: AccountingRepository
    credit_corrections: CreditCorrectionsRepository
    credit_periods: CreditPeriodsRepository
    credit_execution: CreditExecutionRepository
    credits: CreditRepository
    credit_management: CreditManagementRepository
    policy: PolicyRepository
    agents: AgentRepository
    inventory_links: InventoryLinksRepository
    inventory: InventoryRepository
    investigations: InvestigationRepository
    recovery: RecoveryRepository
    reports: ReportRepository

    def __enter__(self) -> "UnitOfWork": ...
    def __exit__(self, exc_type, exc, tb) -> None: ...
    def commit(self) -> None: ...


class Runtime(Protocol):
    def apply(self, delivery: Delivery) -> RuntimeResult | None: ...
    def observe(self, attempt_id) -> RuntimeResult: ...
