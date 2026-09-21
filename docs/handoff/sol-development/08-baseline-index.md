# 08 — 실제 코드에서 추출한 기준점 인덱스

제품 기준 commit `bae0e6a99309de11aa06ba11867a605c50fbd28a`. schema053. [시작점](README.md).

이 파일은 현재 package manifest·migration 파일·OpenAPI snapshot을 읽어 추출했다. API 존재는 운영 활성화/실측 수용을 뜻하지 않는다.
정확한 요청/응답 필드와 제약은 [OpenAPI](../../../api/openapi.json)와 해당 DTO를 읽는다.
`baseline.json`은 파일 drift 확인용이며 전체를 대화 context에 넣을 필요는 없다. [05의 hash 검사](05-test-runbook.md)를 사용한다.

## 기준 수치

- Python package 7개, migration 53개.
- OpenAPI path 181개, HTTP operation 201개.
- 코드·시험·도구·schema·lock 등 fingerprint 669개.
- v0.93 관련 고유197시험 통과·신규25개. 전체3,770개는 수집만 했음.
- 보존35DB·동결45파일·원본11문서 hash. 이 인계 작성이 새 제품/GPU 검증을 수행한 것은 아님.

## 패키지와 명령 진입점

| manifest | 배포 이름/version | console entry point |
| --- | --- | --- |
| [packages/agent/pyproject.toml](../../../packages/agent/pyproject.toml) | gpu-platform-agent 0.1.0 | `gpu-platform-workload-compile` → `gpu_platform_agent.workload_compile:main`<br>`gpu-platform-checkpoints` → `gpu_platform_agent.checkpoint_collector:main`<br>`gpu-platform-pod-reports` → `gpu_platform_agent.pod_reports:main`<br>`gpu-platform-report-relay` → `gpu_platform_agent.report_relay:main`<br>`gpu-platform-observer` → `gpu_platform_agent.recovery_observer:main`<br>`gpu-platform-node-observer` → `gpu_platform_agent.node_observer:main`<br>`gpu-platform-boundary` → `gpu_platform_agent.boundary_cli:main` |
| [packages/cli/pyproject.toml](../../../packages/cli/pyproject.toml) | gpu-platform-cli 0.1.0 | `gpuctl` → `gpu_platform_cli.main:app` |
| [packages/client/pyproject.toml](../../../packages/client/pyproject.toml) | gpu-platform-client 0.1.0 | 라이브러리 |
| [packages/contracts/pyproject.toml](../../../packages/contracts/pyproject.toml) | gpu-platform-contracts 0.1.0 | 라이브러리 |
| [packages/evidence/pyproject.toml](../../../packages/evidence/pyproject.toml) | gpu-platform-evidence 0.1.0 | 라이브러리 |
| [packages/server/pyproject.toml](../../../packages/server/pyproject.toml) | gpu-platform-server 0.1.0 | `gpu-platform-server` → `gpu_platform.entrypoints.main:main`<br>`gpu-platform-catalog` → `gpu_platform.entrypoints.serving_catalog:main`<br>`gpu-platform-identity` → `gpu_platform.entrypoints.identity:main` |
| [packages/training-sdk/pyproject.toml](../../../packages/training-sdk/pyproject.toml) | gpu-platform-training-sdk 0.1.0 | 라이브러리 |

## Migration001..053

생성 table 목록은 해당 SQL의 CREATE TABLE 문이다. 후속 ALTER/DROP/trigger를 반영한 최종 DDL 목록으로 오해하지 않는다.
기존 파일을 수정하지 않고 필요한 경우 다음 번호를 추가한다. 실제 적용 이력은 public.schema_migrations checksum으로 검사한다.

| SQL | 해당 SQL에서 생성한 table |
| --- | --- |
| [001_initial.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/001_initial.sql) | `control.tenants`, `control.principals`, `control.projects`, `control.memberships`, `control.workloads`, `control.attempts`, `control.operations`, `control.idempotency`, `control.outbox`, `control.audit`, `control.ledger`, `fake_runtime.executions`, `fake_runtime.inbox` |
| [002_quota_accounting.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/002_quota_accounting.sql) | `control.teams`, `control.pools`, `control.quota_buckets`, `control.reservations`, `control.reservation_buckets`, `control.grants`, `control.usage_intervals`, `fake_runtime.allocations` |
| [003_identity_diagnostics.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/003_identity_diagnostics.sql) | `control.admin_commands`, `control.revocations` |
| [004_agent_transport.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/004_agent_transport.sql) | `control.agents`, `control.agent_commands`, `control.agent_observations` |
| [005_cpu_jobs.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/005_cpu_jobs.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [006_investigations.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/006_investigations.sql) | `control.investigations`, `control.investigation_events` |
| [007_credit_foundation.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/007_credit_foundation.sql) | `control.rate_versions`, `control.rate_rows`, `control.billing_accounts`, `control.credit_periods`, `control.credit_snapshots`, `control.credit_rounding_groups`, `control.priced_usage`, `control.credit_postings` |
| [008_credit_management.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/008_credit_management.sql) | `control.credit_rate_bindings`, `control.credit_account_controls`, `control.credit_grants`, `control.credit_budget_policies`, `control.credit_budget_periods` |
| [009_credit_execution.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/009_credit_execution.sql) | `control.credit_enforcement`, `control.credit_holds`, `control.credit_hold_budgets` |
| [010_credit_corrections.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/010_credit_corrections.sql) | `control.credit_corrections`, `control.credit_correction_decisions` |
| [011_recovery_and_gpu.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/011_recovery_and_gpu.sql) | `control.recovery_issuers`, `control.recovery_challenges`, `control.recovery_evidence`, `control.recovery_decisions` |
| [012_ddp_profile.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/012_ddp_profile.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [013_group_recovery.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/013_group_recovery.sql) | `control.attempt_group_pins` |
| [014_progress_reports.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/014_progress_reports.sql) | `control.report_producers`, `control.progress_reports` |
| [015_pod_reporting.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/015_pod_reporting.sql) | `control.report_revocations`, `control.report_collection_status` |
| [016_checkpoints.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/016_checkpoints.sql) | `control.checkpoints`, `control.checkpoint_resumes` |
| [017_checkpoint_reporting.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/017_checkpoint_reporting.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [018_rendezvous.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/018_rendezvous.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [019_report_retirement.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/019_report_retirement.sql) | `control.report_retirements` |
| [020_inventory_scopes.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/020_inventory_scopes.sql) | `control.inventory_scopes`, `control.inventory_clear_requests`, `control.inventory_decisions`, `control.inventory_events` |
| [021_inventory_attempt_links.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/021_inventory_attempt_links.sql) | `control.inventory_attempt_links` |
| [022_access_leases.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/022_access_leases.sql) | `control.access_leases`, `control.access_lease_events` |
| [023_access_credentials.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/023_access_credentials.sql) | `control.access_issuers`, `control.access_issuer_epochs`, `control.access_credentials` |
| [024_execution_objects.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/024_execution_objects.sql) | `control.execution_objects` |
| [025_reader_providers.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/025_reader_providers.sql) | `control.reader_providers`, `control.reader_provider_epochs`, `control.reader_provider_events` |
| [026_cluster_sessions.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/026_cluster_sessions.sql) | `control.cluster_sessions`, `control.cluster_session_events`, `control.cluster_credentials` |
| [027_log_access.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/027_log_access.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [028_serving_drafts.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/028_serving_drafts.sql) | `control.serving_deployments` |
| [029_serving_reservations.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/029_serving_reservations.sql) | `control.serving_reservations` |
| [030_serving_groups.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/030_serving_groups.sql) | `control.serving_groups`, `control.serving_commands`, `control.serving_group_events` |
| [031_serving_metering.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/031_serving_metering.sql) | `control.serving_meter_sources`, `control.serving_usage_reports`, `control.serving_settlements`, `control.serving_release_evidence`, `control.serving_settlement_decisions` |
| [032_volcano_training.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/032_volcano_training.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [033_volcano_fault_probe.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/033_volcano_fault_probe.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [034_volcano_checkpoint.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/034_volcano_checkpoint.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [035_observation_ingest.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/035_observation_ingest.sql) | `control.observation_sources`, `control.observation_registrations`, `control.observation_sessions`, `control.observation_batches`, `control.observation_conflicts` |
| [036_observation_review.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/036_observation_review.sql) | `control.observation_policies`, `control.observation_bindings`, `control.observation_binding_revocations`, `control.observation_retained` |
| [037_observation_archive.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/037_observation_archive.sql) | `control.observation_archives`, `control.observation_archive_verifications`, `control.observation_archive_tombstones` |
| [038_serving_invocations.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/038_serving_invocations.sql) | `control.serving_invocations` |
| [039_serving_invocation_disposition.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/039_serving_invocation_disposition.sql) | `control.serving_invocation_withdrawals`, `control.serving_invocation_erasures` |
| [040_serving_backends.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/040_serving_backends.sql) | `control.serving_backends`, `control.serving_invocation_credentials`, `control.serving_invocation_backend_bindings` |
| [041_invocation_recovery.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/041_invocation_recovery.sql) | `control.serving_invocation_terminations`, `control.serving_invocation_slots` |
| [042_user_workload_submissions.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/042_user_workload_submissions.sql) | `control.user_workload_policies`, `control.user_workload_revisions`, `control.user_workload_submissions` |
| [043_user_workload_reservations.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/043_user_workload_reservations.sql) | `control.user_workload_reservations` |
| [044_user_cpu_execution.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/044_user_cpu_execution.sql) | `control.user_workload_executions` |
| [045_agent_routes.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/045_agent_routes.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [046_user_training_execution.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/046_user_training_execution.sql) | `control.user_training_pins` |
| [047_user_training_reports.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/047_user_training_reports.sql) | ALTER/함수/trigger 등; 파일 확인 |
| [048_user_checkpoints.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/048_user_checkpoints.sql) | `control.user_checkpoint_ranks`, `control.user_checkpoint_groups`, `control.user_checkpoint_restores` |
| [049_external_identities.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/049_external_identities.sql) | `control.external_identities` |
| [050_user_serving.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/050_user_serving.sql) | `control.user_serving_intents` |
| [051_user_serving_routes.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/051_user_serving_routes.sql) | `control.user_serving_routes`, `control.user_serving_starts` |
| [052_serving_placements.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/052_serving_placements.sql) | `control.user_serving_placements`, `control.user_serving_group_placements` |
| [053_user_serving_drains.sql](../../../packages/server/src/gpu_platform/adapters/postgres/migrations/053_user_serving_drains.sql) | `control.user_serving_drains` |

## 현재 API 목록

요청 모델은 OpenAPI의 application/json schema에서 추출했다. 응답은 각 endpoint의 현재 schema와 service의 view를 함께 읽는다.
동적으로 반환되는 dict의 의미는 해당 계약 문서가 필요하다. If-Match가 없는 경로에 임의로 추가하지 않는다.

| Method | Path | JSON 입력 모델 | 주요 precondition/query |
| --- | --- | --- |
| GET | `/api/v1/access-issuer` | `—` | — |
| POST | `/api/v1/access-issuer:activate` | `AccessReason` | if-match, idempotency-key |
| GET | `/api/v1/access-probe` | `—` | — |
| GET | `/api/v1/accounting/reconciliation` | `—` | project_id |
| POST | `/api/v1/agents` | `AgentRegistration` | idempotency-key |
| GET | `/api/v1/agents/{agent_id}` | `—` | — |
| PATCH | `/api/v1/agents/{agent_id}` | `AgentUpdate` | idempotency-key, if-match |
| POST | `/api/v1/agents/{agent_id}/checkpoints/{attempt_id}:commit` | `CheckpointCommit` | — |
| GET | `/api/v1/agents/{agent_id}/commands` | `—` | limit |
| POST | `/api/v1/agents/{agent_id}/inventory/clear-requests/{request_id}:ack` | `InventoryDecision` | — |
| GET | `/api/v1/agents/{agent_id}/inventory/control` | `—` | — |
| POST | `/api/v1/agents/{agent_id}/inventory/scans` | `InventoryScan` | — |
| POST | `/api/v1/agents/{agent_id}/observations` | `Observation` | — |
| POST | `/api/v1/agents/{agent_id}/report-producers` | `Producer` | — |
| GET | `/api/v1/agents/{agent_id}/report-producers/{producer_id}` | `—` | — |
| POST | `/api/v1/agents/{agent_id}/report-producers/{producer_id}/collection` | `CollectionStatus` | — |
| POST | `/api/v1/agents/{agent_id}/report-producers/{producer_id}:retire` | `RetirementRequest` | — |
| POST | `/api/v1/agents/{agent_id}/report-producers/{producer_id}:revoke` | `—` | — |
| POST | `/api/v1/agents/{agent_id}/report-producers:retire-expired` | `UnregisteredRetirement` | — |
| POST | `/api/v1/agents/{agent_id}/user-checkpoints/{attempt}:commit` | `UserCheckpointCommit` | — |
| GET | `/api/v1/audit` | `—` | project_id, target_id, limit, cursor |
| GET | `/api/v1/capabilities` | `—` | — |
| GET | `/api/v1/cluster-access-leases` | `—` | project_id, after_position, limit |
| POST | `/api/v1/cluster-access-leases` | `AccessRequest` | idempotency-key |
| GET | `/api/v1/cluster-access-leases/{lease_id}` | `—` | — |
| GET | `/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/gateway` | `—` | — |
| POST | `/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/gateway:credential` | `GatewayCredentialRequest` | idempotency-key |
| GET | `/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/objects` | `—` | — |
| GET | `/api/v1/cluster-access-leases/{lease_id}/events` | `—` | after_revision, limit |
| GET | `/api/v1/cluster-access-leases/{lease_id}/session` | `—` | — |
| POST | `/api/v1/cluster-access-leases/{lease_id}/session:provision` | `ProvisionRequest` | if-match, idempotency-key |
| POST | `/api/v1/cluster-access-leases/{lease_id}:approve` | `AccessReason` | idempotency-key, if-match |
| POST | `/api/v1/cluster-access-leases/{lease_id}:cluster-credential` | `CredentialRequest` | idempotency-key |
| POST | `/api/v1/cluster-access-leases/{lease_id}:credential` | `CredentialRequest` | idempotency-key |
| POST | `/api/v1/cluster-access-leases/{lease_id}:deny` | `AccessReason` | idempotency-key, if-match |
| POST | `/api/v1/cluster-access-leases/{lease_id}:renew` | `AccessRenew` | idempotency-key, if-match |
| POST | `/api/v1/cluster-access-leases/{lease_id}:revoke` | `AccessReason` | idempotency-key, if-match |
| GET | `/api/v1/cluster-issuer` | `—` | — |
| POST | `/api/v1/cluster-issuer:activate` | `AccessReason` | if-match, idempotency-key |
| GET | `/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/pods/{pod_uid}/logs` | `—` | seconds, tail, follow |
| GET | `/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{resource}` | `—` | — |
| GET | `/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{resource}/follow` | `—` | seconds |
| GET | `/api/v1/credit/balances` | `—` | project_id |
| GET | `/api/v1/credit/budgets/{scope}/{target_id}` | `—` | — |
| PUT | `/api/v1/credit/budgets/{scope}/{target_id}` | `Budget` | idempotency-key, if-match |
| GET | `/api/v1/credit/corrections` | `—` | project_id, limit, cursor |
| POST | `/api/v1/credit/corrections` | `CorrectionRequest` | idempotency-key, if-match |
| GET | `/api/v1/credit/corrections/{correction_id}` | `—` | — |
| POST | `/api/v1/credit/corrections/{correction_id}:decide` | `CorrectionDecision` | idempotency-key, if-match |
| GET | `/api/v1/credit/enforcement` | `—` | — |
| POST | `/api/v1/credit/enforcement:enable` | `Reason` | idempotency-key, if-match |
| GET | `/api/v1/credit/entries` | `—` | project_id, limit, cursor |
| GET | `/api/v1/credit/grant-allocations` | `—` | project_id, period_start, limit, cursor |
| POST | `/api/v1/credit/grants` | `Grant` | idempotency-key, if-match |
| GET | `/api/v1/credit/periods` | `—` | project_id, period_start |
| POST | `/api/v1/credit/quotes` | `Submit` | — |
| PUT | `/api/v1/credit/rate-bindings/{project_id}/{kind}` | `Binding` | idempotency-key, if-match |
| GET | `/api/v1/credit/rates` | `—` | project_id, kind |
| POST | `/api/v1/credit/rates/{version_id}:publish` | `Publish` | idempotency-key, if-match |
| GET | `/api/v1/inventory-scopes` | `—` | project_id, after_id, limit |
| GET | `/api/v1/inventory-scopes/{agent_id}` | `—` | — |
| POST | `/api/v1/inventory-scopes/{agent_id}` | `ScopeBind` | idempotency-key |
| GET | `/api/v1/inventory-scopes/{agent_id}/attempt-links` | `—` | after_position, limit |
| POST | `/api/v1/inventory-scopes/{agent_id}/attempt-links` | `InventoryLinkInput` | idempotency-key, if-match |
| GET | `/api/v1/inventory-scopes/{agent_id}/attempt-links/{link_id}` | `—` | — |
| GET | `/api/v1/inventory-scopes/{agent_id}/events` | `—` | after_revision, limit |
| POST | `/api/v1/inventory-scopes/{agent_id}/reviews` | `ScopeReview` | idempotency-key, if-match |
| GET | `/api/v1/investigations` | `—` | project_id, limit, after_id |
| GET | `/api/v1/log-provider` | `—` | — |
| POST | `/api/v1/log-provider:activate` | `AccessReason` | if-match, idempotency-key |
| POST | `/api/v1/log-provider:revoke` | `AccessReason` | if-match, idempotency-key |
| POST | `/api/v1/log-provider:verify` | `AccessReason` | if-match, idempotency-key |
| GET | `/api/v1/me` | `—` | — |
| GET | `/api/v1/observation-sessions/{sid}` | `—` | — |
| GET | `/api/v1/observation-sessions/{sid}/archive/{sequence}` | `—` | — |
| GET | `/api/v1/observation-sessions/{sid}/archive/{sequence}/plan` | `—` | — |
| POST | `/api/v1/observation-sessions/{sid}/archive/{sequence}:intent` | `ObservationArchiveChange` | idempotency-key |
| POST | `/api/v1/observation-sessions/{sid}/archive/{sequence}:purge` | `ObservationArchiveChange` | idempotency-key, if-match |
| POST | `/api/v1/observation-sessions/{sid}/archive/{sequence}:verify` | `ObservationArchiveChange` | idempotency-key |
| GET | `/api/v1/observation-sessions/{sid}/batches/{sequence}` | `—` | — |
| GET | `/api/v1/observation-sessions/{sid}/bindings` | `—` | after, limit |
| GET | `/api/v1/observation-sessions/{sid}/decision` | `—` | — |
| GET | `/api/v1/observation-sessions/{sid}/receipts/{sequence}` | `—` | — |
| POST | `/api/v1/observation-sources` | `ObservationRegisterSource` | if-match, idempotency-key |
| POST | `/api/v1/observation-sources/{source_id}/bindings` | `ObservationBindingCreate` | idempotency-key |
| GET | `/api/v1/observation-sources/{source_id}/bindings/{ident}/events` | `—` | after, limit |
| POST | `/api/v1/observation-sources/{source_id}/bindings:revoke` | `ObservationBindingRevoke` | idempotency-key |
| PUT | `/api/v1/observation-sources/{source_id}/policy` | `ObservationPolicyChange` | if-match, idempotency-key |
| POST | `/api/v1/observation-sources/{source_id}/retained` | `ObservationRetain` | idempotency-key |
| GET | `/api/v1/observation-sources/{source_id}/retained/{ident}` | `—` | — |
| GET | `/api/v1/observation-sources/{source_id}/retention-plan` | `—` | — |
| POST | `/api/v1/observation-sources/{source_id}:revoke` | `ObservationRevokeSource` | if-match, idempotency-key |
| GET | `/api/v1/operations/{operation_id}` | `—` | — |
| GET | `/api/v1/principals` | `—` | limit, after_id |
| GET | `/api/v1/principals/{principal_id}` | `—` | — |
| PATCH | `/api/v1/principals/{principal_id}` | `PrincipalUpdate` | idempotency-key, if-match |
| GET | `/api/v1/projects` | `—` | — |
| GET | `/api/v1/projects/{project_id}/memberships` | `—` | limit, after_id |
| PUT | `/api/v1/projects/{project_id}/memberships/{principal_id}` | `MembershipUpdate` | idempotency-key, if-match |
| PATCH | `/api/v1/quota-buckets/{bucket_id}` | `QuotaUpdate` | idempotency-key, if-match |
| GET | `/api/v1/quotas` | `—` | project_id, pool_id |
| GET | `/api/v1/reader-provider` | `—` | — |
| POST | `/api/v1/reader-provider:activate` | `AccessReason` | if-match, idempotency-key |
| POST | `/api/v1/reader-provider:revoke` | `AccessReason` | if-match, idempotency-key |
| POST | `/api/v1/reader-provider:verify` | `AccessReason` | if-match, idempotency-key |
| GET | `/api/v1/recovery/issuers` | `—` | project_id, limit, after_id |
| POST | `/api/v1/recovery/issuers` | `Issuer` | if-match, idempotency-key |
| POST | `/api/v1/recovery/issuers/{issuer_id}:revoke` | `Reason` | if-match, idempotency-key |
| GET | `/api/v1/recovery/{challenge_id}` | `—` | — |
| POST | `/api/v1/recovery/{challenge_id}/evidence` | `Evidence` | if-match, idempotency-key |
| POST | `/api/v1/recovery/{challenge_id}:decide` | `Decision` | if-match, idempotency-key |
| POST | `/api/v1/report-producers/{producer_id}/reports` | `ProgressReport` | — |
| GET | `/api/v1/serving-deployments` | `—` | project_id, after_position, limit |
| POST | `/api/v1/serving-deployments` | `ServingDraftRequest` | idempotency-key |
| GET | `/api/v1/serving-deployments/{deployment_id}` | `—` | — |
| GET | `/api/v1/serving-deployments/{deployment_id}/backend` | `—` | — |
| POST | `/api/v1/serving-deployments/{deployment_id}/backend` | `BackendRegistrationInput` | idempotency-key |
| POST | `/api/v1/serving-deployments/{deployment_id}/backend/revoke` | `BackendChangeInput` | idempotency-key |
| POST | `/api/v1/serving-deployments/{deployment_id}/completions` | `CompletionInput` | idempotency-key |
| GET | `/api/v1/serving-deployments/{deployment_id}/group` | `—` | — |
| GET | `/api/v1/serving-deployments/{deployment_id}/group/events` | `—` | after_position, limit |
| POST | `/api/v1/serving-deployments/{deployment_id}/invocation-credentials` | `—` | — |
| DELETE | `/api/v1/serving-deployments/{deployment_id}/invocation-credentials/{credential_id}` | `—` | — |
| GET | `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}` | `—` | — |
| GET | `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/disposition` | `—` | — |
| DELETE | `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/output` | `—` | — |
| GET | `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/recovery` | `—` | — |
| POST | `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/recovery` | `TerminationEvidenceInput` | idempotency-key |
| POST | `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/withdraw` | `—` | — |
| POST | `/api/v1/serving-deployments/{deployment_id}/meter-sources` | `ServingSource` | if-match, idempotency-key |
| POST | `/api/v1/serving-deployments/{deployment_id}/meter-sources/{source_id}:revoke` | `Reason` | if-match, idempotency-key |
| GET | `/api/v1/serving-deployments/{deployment_id}/metering` | `—` | — |
| GET | `/api/v1/serving-deployments/{deployment_id}/settlements` | `—` | after_id, limit |
| POST | `/api/v1/serving-deployments/{deployment_id}/settlements` | `Reason` | if-match, idempotency-key |
| GET | `/api/v1/serving-deployments/{deployment_id}/settlements/{request_id}` | `—` | — |
| POST | `/api/v1/serving-deployments/{deployment_id}/settlements/{request_id}/evidence` | `ServingSignedEvidence` | if-match, idempotency-key |
| POST | `/api/v1/serving-deployments/{deployment_id}/settlements/{request_id}:decide` | `ServingSettlementDecision` | if-match, idempotency-key |
| POST | `/api/v1/serving-deployments/{deployment_id}/usage-reports` | `ServingSignedEvidence` | if-match, idempotency-key |
| GET | `/api/v1/serving-deployments/{deployment_id}/user-spec` | `—` | — |
| POST | `/api/v1/serving-deployments/{deployment_id}:preflight` | `—` | — |
| POST | `/api/v1/serving-deployments/{deployment_id}:stop` | `ServingStopRequest` | idempotency-key, if-match |
| POST | `/api/v1/serving-plans:validate` | `ServingPlanRequest` | — |
| GET | `/api/v1/usage` | `—` | project_id |
| POST | `/api/v1/user-serving-deployments` | `UserServingDraft` | idempotency-key |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/backend` | `—` | — |
| POST | `/api/v1/user-serving-deployments/{deployment_id}/backend` | `BackendRegistrationInput` | idempotency-key |
| POST | `/api/v1/user-serving-deployments/{deployment_id}/backend:revoke` | `—` | idempotency-key, if-match |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/drain` | `—` | — |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/invocations/{invocation_id}` | `—` | — |
| POST | `/api/v1/user-serving-deployments/{deployment_id}/invoke` | `UserInvocationInput` | idempotency-key |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/placements` | `—` | after_id, limit |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/placements/{profile_id}` | `—` | — |
| PUT | `/api/v1/user-serving-deployments/{deployment_id}/placements/{profile_id}` | `ServingPlacementPublication` | idempotency-key, if-match |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/placements/{profile_id}/history` | `—` | after_generation, limit |
| POST | `/api/v1/user-serving-deployments/{deployment_id}/placements/{profile_id}:revoke` | `ServingPlacementRevocation` | idempotency-key, if-match |
| GET | `/api/v1/user-serving-deployments/{deployment_id}/route` | `—` | — |
| POST | `/api/v1/user-serving-deployments/{deployment_id}/route` | `—` | idempotency-key, if-match |
| POST | `/api/v1/user-serving-deployments/{deployment_id}/route:revoke` | `—` | idempotency-key, if-match |
| POST | `/api/v1/user-serving-deployments/{deployment_id}:drain` | `ServingDrainInput` | idempotency-key, if-match |
| POST | `/api/v1/user-serving-deployments/{deployment_id}:prepare` | `ServingPrepareInput` | idempotency-key, if-match |
| POST | `/api/v1/user-serving-deployments/{deployment_id}:reserve` | `—` | idempotency-key, if-match |
| POST | `/api/v1/user-serving-deployments/{deployment_id}:start` | `—` | idempotency-key, if-match |
| GET | `/api/v1/user-workload-policies` | `—` | project_id, pool_id |
| PUT | `/api/v1/user-workload-policies` | `UserPolicyUpdate` | idempotency-key, if-match |
| GET | `/api/v1/user-workloads` | `—` | project_id, after_position, limit |
| POST | `/api/v1/user-workloads` | `UserWorkloadSpec` | idempotency-key |
| GET | `/api/v1/user-workloads/{identity}` | `—` | — |
| GET | `/api/v1/user-workloads/{identity}/checkpoints` | `—` | — |
| GET | `/api/v1/user-workloads/{identity}/progress` | `—` | — |
| GET | `/api/v1/user-workloads/{identity}/spec` | `—` | — |
| POST | `/api/v1/user-workloads/{identity}:cancel` | `UserCancel` | idempotency-key, if-match |
| POST | `/api/v1/user-workloads/{identity}:preflight` | `—` | — |
| POST | `/api/v1/user-workloads/{identity}:reserve` | `—` | idempotency-key, if-match |
| POST | `/api/v1/user-workloads/{identity}:restore` | `UserRestore` | if-match, idempotency-key |
| POST | `/api/v1/user-workloads/{identity}:start` | `—` | idempotency-key, if-match |
| GET | `/api/v1/workloads` | `—` | project_id, limit, cursor |
| POST | `/api/v1/workloads` | `Submit` | idempotency-key |
| GET | `/api/v1/workloads/{workload_id}` | `—` | — |
| GET | `/api/v1/workloads/{workload_id}/checkpoints` | `—` | — |
| GET | `/api/v1/workloads/{workload_id}/diagnostics` | `—` | — |
| GET | `/api/v1/workloads/{workload_id}/events` | `—` | limit, cursor |
| GET | `/api/v1/workloads/{workload_id}/inventory-links` | `—` | after_position, limit |
| GET | `/api/v1/workloads/{workload_id}/investigation` | `—` | — |
| POST | `/api/v1/workloads/{workload_id}/investigation` | `InvestigationOpen` | idempotency-key |
| GET | `/api/v1/workloads/{workload_id}/investigation/events` | `—` | limit, after_revision |
| POST | `/api/v1/workloads/{workload_id}/investigation/reviews` | `InvestigationReview` | idempotency-key, if-match |
| GET | `/api/v1/workloads/{workload_id}/lineage` | `—` | — |
| GET | `/api/v1/workloads/{workload_id}/progress` | `—` | — |
| GET | `/api/v1/workloads/{workload_id}/recovery` | `—` | limit, after_id |
| POST | `/api/v1/workloads/{workload_id}/recovery` | `Challenge` | if-match, idempotency-key |
| GET | `/api/v1/workloads/{workload_id}/reports` | `—` | rank, after_seq, limit |
| POST | `/api/v1/workloads/{workload_id}:cancel` | `Cancel` | idempotency-key, if-match |
| POST | `/api/v1/workloads/{workload_id}:resume` | `Resume` | if-match, idempotency-key |
| POST | `/api/v1/workloads:validate` | `Submit` | — |
| GET | `/health/live` | `—` | — |
| GET | `/internal/v1/observation-archive-protocol` | `—` | — |
| POST | `/internal/v1/observation-batches` | `ObservationEnvelope` | — |
| GET | `/internal/v1/observation-sessions` | `—` | — |
| GET | `/internal/v1/observation-sessions/{sid}` | `—` | — |
| GET | `/internal/v1/observation-sessions/{sid}/archive/{sequence}` | `—` | — |
| GET | `/internal/v1/observation-sessions/{sid}/receipts/{sequence}` | `—` | — |

## 최종 확인할 실제 근거

- [v0.93 중앙 사용자 정산 증거](../../evidence/user-serving-metering-2026-09-21.json)
- [v0.92 drain/rank 장애 증거](../../evidence/user-serving-drain-recovery-2026-09-21.json)
- [v0.84 사용자 GPU 학습/checkpoint 증거](../../evidence/user-gpu-checkpoint-2026-09-21.json)
- [기존 요구268행 추적표](../../design/traceability.md)
- [원본 handoff README](../gpu-cluster-research/README.md)

원본 연구 문서 전체 맥락이 필요하면 원본 README → 09 → 08 → 07 → 06 → 05 → 10 순서다.
원본09의 상세 설계 시작 프롬프트는 당시 작업 맥락이며, 현재 v0.93 구현을 지우거나 처음부터 다시 설계할 지시가 아니다.
