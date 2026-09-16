# 다음 세션 인계 상태 — v0.3 개발 착수

2026-09-16. 사용자가 **설계를 개발 가능한 수준으로 보완한 뒤 별도 작업 디렉토리 생성·git init·개발 진행**을 승인했다. 이 지시가 이전 문서의 ‘사용자 검토 전/구현 금지’ 상태를 대체한다. 허용된 로컬 개발을 다시 승인 요청하지 않는다.

## 저장소와 작성 원본

제품 저장소는 `/home/san/backup/gpu_platform/platform`, Git 초기 브랜치는 main이다. 상위 workspace의 `.git` placeholder를 변경하지 않았다. docs를 이 저장소로 가져와 코드와 함께 관리한다. 상위 docs는 과거 인계 이력이며 이후 수정은 제품 저장소에서 한다. 원본 handoff Markdown 11개는 보존한다.

[구현 계약](implementation-contract.md), [ADR-007](../adr/007-first-implementation-contract.md), [제품 README](../../README.md), [개발 증거](development-evidence.md)를 먼저 읽는다. SA-01 명령 key, SA-02 lock/isolation, SA-03 port/UoW/import 경계를 확정해 적용했다. SA-04~08은 단계별 계약과 실제 검증 gate를 나눴고 SA-09 실제 deadline/반환 공급자는 미확인이다.

## 현재 구현

- Python 3.12 uv workspace: server/agent/client/CLI/training SDK, exact lock, lint/type/시험 CI 정의.
- PostgreSQL checksum migration, tenant/project/principal/member, workload/attempt/operation/idempotency/outbox/audit, 초기 ledger table.
- 개발 전용 Bearer 신원, 객체 권한, 제출 검증/멱등 제출/서명 cursor 조회/ETag 취소/operation/미할당 usage API와 CLI.
- 독립 worker의 SKIP LOCKED/lease/CAS/retry/reconcile, 별도 schema의 내구 fake prepare/cancel, 높은 세대 취소 tombstone.
- 반환 불명확 시 Stopping/Unknown과 미완료 operation 유지. 실제 할당이 없으므로 사용량은 0이며 evidence=not_allocated.
- agent 명령 효과 key/연속 ACK 및 SDK progress 값 타입. 실제 agent/SDK 전송은 아직 없다.

**아직 미구현:** quota/grant·실제 할당/누적시간 원장·ETA/checkpoint·OIDC·K8s adapter·멀티노드 학습·serving·AccessLease/kubeconfig·UI·운영 복원. 현재 Preparing은 계산 실행이 아니며 API capabilities의 false를 유지한다. T-02~06 전체 완료 또는 P0 완료로 표시하지 않는다.

## 환경과 검증 경계

개발 호스트의 기존 Conda/시스템 패키지는 변경하지 않았다. `.venv`와 `.local` 안에 개발 도구/DB를 격리했다. 개발 PostgreSQL은 pgserver 0.1.4 번들의 16.2이며 외부 TCP 없는 Unix socket이다. 운영 DB 버전의 채택이 아니다. Docker daemon은 조사 시 접근 제한이 있었고 이번에는 사용하지 않았다. 실행 가능한 검사와 결과는 development-evidence에 있다. 원격 CI는 아직 실행되지 않았다.

실제 개발 대상은 사용자가 지정한 첨부 test_cluster.yaml의 **local context**로 유지한다. 파일과 token은 제품 저장소에 복사하지 않는다. 다른 기본 KUBECONFIG를 사용하지 않는다. 마지막 원격 관측은 2026-09-16T13:10:52Z: spark-6bd6 arm64/GB10 Ready GPU1, workstation1 amd64/TITAN RTX Ready GPU1, workstation2 cordoned/GPU 미표시. 이번 구현 세션에서는 클러스터를 조회·변경하거나 GPU 작업을 실행하지 않았다. 현재 상태를 보장하는 snapshot이 아니므로 통합 전에 재조회한다.

## 다음 작업

1. T-02/09: quota bucket·Reservation/Grant·Allocation/UsageInterval을 추가하고 1GPU cap에 50 concurrent admission, 권한 철회 경합, attempt 구간 union과 GPU시간 sum, Unknown 반환 보류를 PostgreSQL/fake에서 검증한다. fake Prepare를 실제 Running으로 표기하지 않는다.
2. T-03~06 보강: 역할/정책 writer, 운영 OIDC port, audit reason/read 경로, 관측·상태 이벤트·운영 진단과 호환 fixture. 로컬 신원을 공유 클러스터에 배포하지 않는다.
3. T-07 이후: namespace/실제 manifest/RBAC·설치 범위·저장·GPU시간 입력과 exact runtime 조합을 정리한 뒤 지정 클러스터의 CPU→단일 GPU→혼합 2노드 통합을 진행한다. 실 deadline/반환 증거 gate 유지. raw kubeconfig 관리자 token 재배포 금지.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform가 제품 Git 저장소다.
저장소 지침과 docs/design/status.md, implementation-contract.md,
development-evidence.md, implementation-plan.md를 읽고 개발을 이어가라.
사용자는 설계 보완 후 개발을 승인했다. 기존 v0.2 검토 기록을 새로운 구현 금지로 해석하지 마라.
현재 API/CLI+PostgreSQL+durable fake prepare/cancel만 실행 가능하다.
우선 T-02/09의 quota/grant/할당·시간·원장을 추가하고 실제 PostgreSQL 경합/복구를 시험하라.
capabilities를 실제 구현·시험 범위와 맞추고 code/test/evidence/미완료를 갱신하라.
실제 클러스터는 기존 test_cluster.yaml/local이며 다른 기본 context를 쓰지 마라.
클러스터 설치와 GPU 실행은 구체적인 변경·자원·시간·호환·반환 조건을 확인한 뒤 진행하라.
```
