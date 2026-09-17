# 데이터·상태·트랜잭션 모델

2026-09-16 / 설계 계약 v0.3 / 로컬 일부 구현. 전체 모델과 현재 migration 범위의 차이는 [개발 증거](development-evidence.md)에 기록한다. 연결: [정책·회계](policy-and-accounting.md), [실행](execution-contract.md), [API](api-contract.md).

## 관계와 저장 규약

ID는 UUID, 업무 ID와 Kubernetes name/UID를 분리한다. DB 시각은 UTC timestamptz, duration은 비음수 bigint milliseconds, 자원은 GPU units/CPU millicores/memory bytes, 원장 수량은 고정 정밀 numeric이다. 금액·자원시간을 float로 저장하지 않는다. 모든 프로젝트 자산에 tenant_id/project_id를 두고 복합 FK로 교차 tenant 참조를 차단한다. 요청에 tenant_id를 넣어도 인증 문맥의 tenant를 대체하지 못한다.

| 엔터티 / 쓰기 소유 모듈 | 핵심 필드 | 제약·수명 |
|---|---|---|
| Principal, Team, Membership / Identity | issuer, subject, kind=user/service, disabled_at, validity, revision | unique(issuer,subject); team 다중 소속 허용; 비활성화는 이력 삭제 아님 |
| Project, RoleBinding / Identity | tenant, billing_team_id, principal/team, role, expires_at | 과금 팀은 작업 제출 때 고정. 권한 변경 revision 증가 |
| Cluster, NodePool, Node, Device / Resources | cluster_uid, node_uid, device_id, model/profile, health, observed_at | node name 재사용 시 새 자산. 장치 미관측은 0개 아님 |
| PolicyRevision, QuotaBucket / Policy | scope, revision, effective_at, limits, input_hash | revision 불변; scope/resource별 bucket 미리 생성, 누락은 승인 거절 |
| TemplateVersion / Artifacts | runtime, image_digest, input_schema, report/checkpoint capability | 불변 version; credential은 참조만, raw Pod patch 불허 |
| Workload / Workloads | project, submitter, billing_team_snapshot, spec, spec_hash, desired, generation, revision, max_elapsed_ms | 제출 spec 불변; 변경 실행은 clone/new attempt 규칙. 같은 workload에 active attempt 1개 partial unique |
| Attempt / Workloads | workload, ordinal, cluster, epoch, phase, outcome, readiness, release_state, cumulative_prior_ms | unique(workload,ordinal); 이전 attempt ReleaseVerified 전 새 attempt 금지 |
| Operation / Operations | actor, action, target, target_generation, state, reason, result_ref | Accepted/Running/Succeeded/Failed/Superseded; cancel 성공은 반환 확인 후 |
| IdempotencyRecord / Operations | tenant, actor, project, route_action, key, canonical_hash, response | 범위 복합 unique. operation과 원자 생성; 삭제된 target에도 tombstone 유지 |
| Outbox, WorkerLease / Operations | event_id, aggregate, generation, available_at, lease_epoch, lease_until, retries | unique(event_id); claim index(state,available_at); 실패는 dead-letter와 reconcile 대상 |
| ExecutionGrant, Reservation / Policy | attempt, epoch, resource_hash, policy_rev, reservation_id, deadline, budget, state | attempt/epoch/grant_revision unique; 요청량 증가 불가; expiry와 반환 구분 |
| ObservedEvent / Operations | source_cluster, execution_uid, attempt, epoch, producer_boot, seq, payload_hash, observed_at, received_at | unique(source,uid,boot,seq); 같은 key 다른 payload는 충돌 감사 |
| Allocation, UsageInterval / Accounting | attempt, pod_uid, device/claim_ref, resource_type, quantity, start/end bounds, evidence | 재시작 container가 같은 claim이면 중복 allocation 아님; event key unique |
| LedgerEntry / Accounting | interval, segment, period, quantity_ms, unit_rate_version, correction_of, reason | append only; unique(interval,segment,entry_kind,revision); 원본 수정/삭제 금지 |
| ProgressReport, Checkpoint / Reporting/Artifacts | attempt/rank/seq/phase/unit; checkpoint manifest/version/completion | 보고가 allocation 사실을 쓰지 못함. checkpoint는 검증 후만 Complete |
| ArtifactVersion, Reference / Artifacts | digest, storage_version, status, writer_epoch, lineage, acl_ref | Staging→Verifying→Published 또는 Invalid. 활성/pinned 참조 삭제 금지 |
| ServingDeployment, ReplicaGroup, Endpoint / Serving | revision, model_digest, min_groups, routing_state, owner, group worker set | workload와 별도 수명; group별 attempt/allocation 원장 공유 |
| AuditEvent, Subscription, Delivery / Operations | actor/action/policy/result/correlation; event/channel/recipient | 변경 transaction과 감사/outbox 함께 commit; 전달 unique(event,recipient,channel) |

과거 작업/원장/정책은 hard delete 대신 archive/tombstone. 계정 삭제가 FK cascade로 원장·감사를 지우지 않는다. 개인정보 익명화와 감사 보존 기간은 ENV-11에서 정하며 보존 정책 전 임의 영구 보존/삭제를 약속하지 않는다. artifact bytes 보존과 메타데이터 보존을 별도로 관리한다.

## 독립 상태 축과 불변 조건

- Workload.desired = Run / Suspend / Cancel. generation은 사용자·정책의 의도 변경마다 단조 증가한다.
- Attempt.phase = Queued → AdmissionPending → Preparing → Running → Stopping → Finished. Checkpointing은 실행 phase를 대체하지 않는 subphase다.
- Attempt.outcome = null / Succeeded / Failed / Cancelled / TimedOut / Preempted / Rejected.
- health = Healthy / Degraded / Unknown; release_state = NotAllocated / Held / Releasing / ReleaseUnknown / ReleaseVerified.
- artifact_state = NotRequired / Pending / Complete / Failed; settlement = Open / Provisional / Final / CorrectionPending.
- Workload의 사용자 상태는 위 축에서 계산한다. `Succeeded`는 계산 성공 + 필수 결과 Complete + ReleaseVerified일 때만 표시한다. 회계 잠정값은 별도 표시한다. 계산 성공 후 결과 실패는 `Finalizing`/`ResultPublicationFailed`, 재업로드만 재시도한다.
- `Suspended`는 desired=Suspend 및 ReleaseVerified일 때만 가능. Failed/Cancelled/TimedOut outcome을 알아도 자원 반환 불명확하면 사용자 상태는 Stopping/Unknown을 유지한다.
- 한 workload의 attempt가 관측 불가면 다른 cluster/attempt를 실행하지 않는다. 예외는 인프라 담당이 이전 실행의 전원/장치/네트워크 fencing 증거를 확정한 경우다. 단순 lease expiry는 이 증거가 아니다.

## 전이 결정표

| 입력 | 전제 / 원자 DB 변경 | 외부 효과 / 완료 조건 |
|---|---|---|
| submit | 권한·spec·idempotency 검사; Workload/Attempt/Operation/Outbox/Audit 한 commit | agent에 suspended 실행 준비. submit operation 완료는 실행 의도 내구화·로컬 수신, 학습 성공 아님 |
| admission | 최신 정책·grant·quota bucket 전체 lock; reservation 생성 | 모든 승인 조건 충족 후 실행 가능. 부분 실패는 실행 차단/정리 확인 후 예약 반환 |
| cancel | workload lock + If-Match, desired=Cancel, generation+1, operation/outbox | parent suspend/recreate 차단→checkpoint 유예→자식 종료→반환 확인; Accepted는 종료 아님 |
| 오래된 start | incoming generation < 현재 | 효과 없이 StaleGeneration ACK, cancel 상태 보존 |
| revoke/preempt | 보안/시간/보호 정책 우선순위 검사; desired 변경 | group 전체 정리, 원인 보존. 일반 preempt만 checkpoint 기반 재대기 가능 |
| resume | desired=Suspend, 반환 확인, 완전 checkpoint, 잔여시간>0, 최신 권한 | 같은 workload 새 attempt/epoch; 모든 admission 재검사 |
| transient fail | 인프라 오류 whitelist, retry 한도·backoff, 반환 확인 | 새 attempt. 코드 오류/사용자 cancel/시간 만료는 자동 retry 안 함 |
| 완료 이벤트 | 현재 epoch/UID 검증; outcome 기록 | 결과 검증과 반환 병행; 이벤트만으로 quota 해제 금지 |
| 관측 단절 | 마지막 상태 유지 + health Unknown | 보수적 예약 유지, 신규 증액/재배치 금지, 재연결 snapshot 비교 |
| 중복/역순 관측 | event unique/hash 검사; latest seq 이하 | 이력은 보관 가능, 최신 상태를 역행시키지 않음. 늦은 allocation 증거는 회계 정정 경로 |

## DB 경합과 worker

업무 변경은 API application service의 단일 unit-of-work로 수행한다. 업무 상태만 commit하고 outbox 기록이 빠지는 경로를 허용하지 않는다. 응답 전 crash는 같은 idempotency key로 기존 결과를 회수한다. API timeout은 실패 확정이 아니다.

worker는 짧은 transaction에서 `FOR UPDATE SKIP LOCKED`로 준비된 outbox를 claim하고 lease_epoch를 증가시킨 뒤 commit한다. 외부 호출은 lock 밖에서 한다. 완료 기록은 `WHERE lease_epoch = claimed_epoch AND state=...` CAS로만 가능하다. 오래된 worker는 DB 상태를 덮을 수 없으며 외부 수신자도 command generation/epoch를 검사한다. lease만으로 외부 효과 fencing이 완성된다고 가정하지 않는다. [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html)

취소와 resume은 같은 workload lock에서 직렬화한다. cancel이 먼저 commit되면 terminal 의도는 resume으로 부활하지 않는다. resume이 먼저 commit돼도 뒤의 cancel은 새 generation으로 새 attempt까지 중단한다. policy 변경과 admission도 policy guard row lock을 공유한다. 동시성 충돌은 bounded retry + jitter, 한도 이후 retriable 오류/대기로 표시한다.

외부 효과 성공 후 worker가 죽어도 deterministic name/소유 UID를 조회해 기존 객체를 확인한다. 이름만 같은 타 소유 객체는 채택/삭제하지 않고 OwnershipConflict로 격리한다. list/watch 유실은 snapshot reconcile로 보완한다. outbox TTL이 workload 의도를 삭제하지 않으며 dead-letter도 운영 경보와 주기적 재검사를 유지한다.

## UR-01 추가 엔터티

Identity 모듈에 AccessLease와 TokenIssuance 메타데이터를 추가한다. tenant/project/principal/cluster·profile_version·scope·TTL·policy/revocation revision·operation·상태를 소유한다. raw token은 저장하지 않는다. 상세 필드·Provisioning/Active/Revoking/Expired 상태·회수 transaction은 [cluster-access](cluster-access.md)에 정의한다. 계정 삭제 cascade로 감사/lease 이력을 삭제하지 않는다. DB 복원 후 과거 Active lease는 철회 journal 대조 전 사용할 수 없다.

## v0.2 transaction 상세와 규칙 우선순위

[transaction-contract.md](transaction-contract.md)의 공통 guard/lock 순서, submit operation 성공(로컬 Applied ACK), 미할당 cancel의 fencing 증거, 예약·원장 원자 전환을 본 모델의 상세 규칙으로 적용한다. worker lease_epoch·attempt execution_epoch·workload generation·grant revision을 같은 번호로 사용하지 않는다. 중복 물리 pool view는 동일 capacity domain을 참조하고 실제 자원 총량을 중복 합산하지 않는다.

## v0.17 구현 참조

attempt_group_pins·report_producers·progress_reports 데이터 모델의 현재 구현과 제한은 [v0.17 계약](group-recovery-reporting-contract.md)을 따른다. 기존 미래 설계를 모두 구현한 것으로 표시하지 않는다.
