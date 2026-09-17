# 다음 세션 인계 상태 — v0.6 로컬 agent 전송·CPU 통합 준비

2026-09-17. 사용자는 설계 보완 후 별도 작업 디렉토리 생성·git init·개발과 다음 단계 진행을 승인했다. 과거 handoff의 구현 금지 문구를 현재 지시로 해석하지 않는다.

## 작성 원본과 재개 순서

제품 Git 저장소: `/home/san/backup/gpu_platform/platform`, branch main. 기반 commit은 `e88833e`(v0.5), 이번 단계 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 제품 저장소가 수정 원본이다. handoff Markdown 11개와 267개 요구사항 행은 보존했다.

[제품 README](../../README.md) → [v0.3 구현 계약](implementation-contract.md) → [v0.4 quota·회계](quota-accounting-contract.md) → [v0.5 권한·진단](identity-diagnostics-contract.md) → [v0.6 agent 전송](agent-transport-contract.md) → [CPU 통합 준비](cpu-integration-preparation.md) → [개발 증거](development-evidence.md)를 읽는다.

## 현재 구현 범위

- Python 3.12 uv workspace server/agent/client/CLI/training SDK. UI 없이 API·CLI·worker·agent 사용. 중앙 PostgreSQL UoW/내구 outbox, 개발 신원·객체 권한·멱등성·서명 cursor·ETag 취소·operation.
- tenant/principal(다중 project 합산)/billing team/project/pool/physical GPU·CPU·RAM quota와 시간 상한. 정렬 bucket 잠금, reservation/grant/Authorize·감사 원자 기록. quota CLI와 operator 정책 관리.
- Prepare → admission → Authorize → Running(fake) → 취소/시간 초과 → 전체 모의 반환 확인 → 정산. Held/Bound/Unknown/Released 예약. 관측 단절 시 quota 유지. 정수 자원시간·attempt/rank 구간 합집합·UTC 월별 append-only ledger, overrun/잠정·확정 usage.
- principal disabled/policy_admin 및 project membership active/role 관리, If-Match/key/reason 감사. 내구 revocation fence로 worker 중단 중 disable→restore해도 기존 workload 재승인 금지. 감사/이벤트/진단 API/CLI. 운영 OIDC는 verifier port만 있음.
- **이번 단계:** policy_admin의 agent 등록/조회/활성 관리 API·CLI. project당 agent 1개, cluster_uid/namespace binding. 신규 attempt에 agent_id 고정, 이전 attempt는 내장 fake 유지. 비활성 agent에 새 제출 거절, 자동 다른 runtime 이전 없음.
- immutable 중앙 명령과 source/seq/hash 기반 append-only 관측·연속 ACK. ACK hole 너머 결과 미사용. 명령은 중앙 Applied(Done)까지 재전송, 기다리는 worker는 retry 소모 없이 defer. Stop 우선 전달·늦은 Prepare/Authorize fencing.
- 독립 stdlib agent: loopback HTTP·owner-only token/SQLite WAL/FULL journal, writer lock, durable seq/command effect/deadline/Stop tombstone·미ACK spool. 중앙 commit 후 응답 유실·agent 재시작 replay. 논리 spool 상한/atomic rollback, active snapshot 순환 batch 50.
- 관측 비활성/30초 freshness 초과 → Unknown/예약 유지. 새 관측 복구 시 Healthy/Held/Bound. registration의 cluster_uid는 등록자가 제공한 값이며 원격 소유권 증명은 아직 아님.

**아직 미구현:** 실제 Kubernetes/CPU Job/GPU·Execution CRD/admission·원격 agent TLS/운영 신원·독립 deadline·자연 완료/재개·report/ETA/checkpoint·추론·AccessLease/kubeconfig·기간 예산·복원/혼합 버전·선택 UI. `agent_transport=true`, runtime=`local-simulated`이며 `oidc/gpu_execution/kubernetes/offline_deadline=false`다. GPU>=1 fake 입력 모델에 CPU=0 profile을 추가하는 작업부터 필요하다. T-07 전체나 P0 수용 완료로 표시하지 않는다.

전체 pytest **68 passed**, 의존성 deprecation 경고 2개(75.62초). ruff 68개 파일·mypy source 55개·OpenAPI snapshot 통과. 새 agent 시험 10개와 별도 API/worker/agent/CLI subprocess variant 1개가 기존 57개에 추가됐다. command/observation 소유권 FK와 populated legacy upgrade 3개 variant도 통과했다. 실제 GPU/물리 반환/PVC HA/운영 처리량 증거는 아니다.

## 환경·종료 상태

개발 호스트 `san-Precision-5820-Tower` / x86_64, Python 3.12.10. 기존 Conda/시스템 환경 변경 없음, uv.lock 유지, 추가 의존성 없음. 개발 PostgreSQL은 pgserver 0.1.4 번들의 16.2/owner-only Unix socket. `.local` DB는 001~003 checksum을 유지한 채 **004까지 upgrade·init 2회** 후 중지했다. 기존 workload/ledger/audit 각 0행과 token 보존을 확인했다. 데이터가 있는 upgrade는 임시 DB fixture로 검증했다. 상주 API/worker/agent는 남기지 않는다. 다음에는 README의 local_postgres → init → api/worker, 필요 시 agent run 순서로 재개한다.

실제 대상은 첨부 `test_cluster.yaml`의 **local context**다. 첨부 경로는 `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`. credential을 저장소에 복사하지 않았다. 이번 단계에 읽기 전용 재조회했다. 2026-09-17 spark-6bd6/workstation1 Ready·각 GPU allocatable 1, workstation2 Ready·cordoned·GPU 미표시, kubelet v1.35.5+rke2r2. endpoint/CA bundle hash/kube-system UID·StorageClass·현재 credential 인가 조회는 [CPU 통합 준비](cpu-integration-preparation.md)에 있다. namespace/SA/Job 생성·설치·GPU 실행은 없었다. fake physical 2 units는 실제 가용 GPU와 별도다.

## 다음 구현 묶음

1. **T-08a:** CPU 전용 resource/profile/backend port와 실제 execution_mode·capability·GPU=0 quota/회계 확장. 기존 fake 모델·ledger 의미 보존. 자연 완료 상태/정산 계약 추가.
2. **T-07b/T-08b:** Python Kubernetes Job adapter, 명시 cluster 식별과 제한 credential, UID ownership/epoch/spec hash, create timeout reconcile·Stop fence·watch/relist/반환 증거. SQLite 모의 효과 원자성이 실제 K8s 효과까지 보장한다고 가정하지 않는다.
3. **T-08c 실제 시험:** 문서의 전용 namespace/RBAC/자원·시간/정리 제안을 구체적인 manifest/image digest로 완성한다. 먼저 SA의 Rancher/API 인증 경로·audience·만료, registry/image pull·CPU 여유·정책 강제를 확인한다. 첨부 관리자 token을 상시 agent credential로 복사하지 않는다. 실제 CPU integration 뒤 단일 GPU→혼합 2노드→report/ETA/checkpoint/추론으로 진행한다.

cluster는 이미 확정됐으므로 다시 선택을 묻지 않는다. 미확인 입력은 추측하지 않고 해당 gate에만 남긴다. 큰 cluster 설치 묶음, 기존 workload 종료, 노드 uncordon/시스템 변경은 이 CPU 시험의 암묵 선행이 아니다. 사용자별 kubeconfig 발급 목표는 [UR-01 설계](cluster-access.md)에 유지하며 현재 제품 기능은 아니다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침, docs/design/status.md, agent-transport-contract.md,
cpu-integration-preparation.md, implementation-contract.md,
quota-accounting-contract.md, identity-diagnostics-contract.md,
development-evidence.md, implementation-plan.md를 읽어라.
사용자는 설계 보완과 개발을 승인했다. 과거 handoff 구현 금지를 현재 지시로 취급하지 마라.
v0.6까지 API/CLI+PostgreSQL+quota/회계/권한/감사와 독립 로컬 agent 전송을 구현했다.
다음은 CPU profile/자연 완료 및 실제 Kubernetes Job adapter의 개발이다.
68개 시험과 Unknown 예약 보류·정수 회계·철회 fence·고정 agent binding을 보존하라.
현재 agent는 local-simulated이고 실제 CPU/GPU 실행·OIDC·독립 deadline·ETA·kubeconfig 발급은 없다.
실제 클러스터는 기존 첨부 test_cluster.yaml/local이다. 기본 kubeconfig를 쓰지 마라.
문서의 cluster 식별을 재확인하고 구체적인 namespace/RBAC/자원/시간/image/반환 조건을 채워라.
권한 조회 성공을 제한 SA 검증이나 리소스 생성/실행 완료로 보고하지 마라.
코드/시험/실제 부분 증거/미완료/인계를 함께 갱신하라.
```
