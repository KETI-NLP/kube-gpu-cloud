# 다음 세션 인계 상태 — v0.5 권한 관리·감사·진단

2026-09-17. 사용자는 설계 보완 후 별도 작업 디렉토리 생성·git init·개발 진행을 승인했고, 다음 단계 진행도 승인했다. 과거 handoff의 구현 금지 문구를 현재 지시로 해석하지 않는다.

## 저장소와 작성 원본

제품 Git 저장소: `/home/san/backup/gpu_platform/platform`, branch main. 이전 기반 commit은 `bdd6e6e`(v0.4)다. 이 단계의 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 수정 원본은 제품 저장소다. handoff Markdown 11개는 보존했다.

[제품 README](../../README.md) → [v0.3 구현 계약](implementation-contract.md) → [v0.4 quota·회계 계약](quota-accounting-contract.md) → [v0.5 권한·진단 계약](identity-diagnostics-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 전체 목표·267개 요구사항 행과 실제 부분 증거를 구분한다.

## 현재 실행 가능한 범위

- Python 3.12 uv workspace의 server/agent/client/CLI/training SDK와 PostgreSQL UoW/내구 outbox. UI 없이 로컬 API·독립 CLI·worker를 사용한다.
- 개발 신원/객체 권한, 제출 검증·멱등성·서명 cursor·ETag 취소·operation. 운영 profile은 시작 거절.
- tenant/principal(여러 프로젝트 합계)/billing team/project/pool/physical의 GPU·CPU·RAM quota, 작업 시간 상한. 모든 bucket을 정렬 잠금 후 reservation/grant/Authorize/감사를 원자 기록.
- `gpuctl quota show/set`, 별도 로컬 operator 정책 관리자, If-Match·멱등키·변경 사유 감사. physical cap은 관리 API로 변경 불가.
- Prepare → admission → Authorize → **Running(fake)** → 취소/시간 초과 → 전체 반환 확인 → 정산. 자연 완료와 실제 GPU 계산은 아직 없음.
- Held/Bound/Unknown/Released 예약. 관측 단절·불완전 Stop은 사용 quota를 유지한다. disabled 신원은 신규 승인 거절 및 기존 실행 Stop으로 정리한다.
- 모의 rank allocation 구간, 전체 attempt/rank의 시간 합집합과 각 자원시간 합계, UTC 월 분할 append-only ledger, 잠정/확정 usage·remaining·overrun. 조회 합계는 단일 MVCC snapshot.
- bounded 후보 순환·lease/retry/fencing·중복 정산 방지. agent 명령/ACK와 SDK 타입은 기존 범위이며 실제 전송 미구현.

- 기존 principal의 disabled/policy_admin, project membership의 active/role을 API·CLI로 관리한다. tenant policy_admin 전용이며 자기 principal 변경은 금지한다. reason/If-Match/멱등키/감사를 원자 기록한다.
- principal/membership revision과 append-only revocation fence로 disable→restore 사이 worker가 중단돼도 이전 작업의 재승인을 차단한다. worker가 최대 50개씩 Stop을 만든 뒤 반환 증거로 quota를 해제한다. 복구 후 새 제출은 허용한다.
- tenant/project 감사, workload 이벤트·진단 API/CLI. 관리자/manager/member 범위를 구분하고 페이지마다 인가를 재확인한다. cursor scope 서명, credential/hash·raw payload 미노출, recent commands 최대 20개.
- 운영 인증의 VerifiedIdentity/CredentialVerifier port와 계약만 추가했다. 실행 가능한 OIDC verifier는 없으며 production 시작 거절을 유지한다.

**아직 미구현:** 운영 OIDC·조직/팀 CRUD·신원 생성/token 회전·커스텀 역할, 실제 K8s/agent/GPU·독립 deadline·자연 완료/재개·보고/ETA/checkpoint·추론·AccessLease/kubeconfig·기간 예산·복원/혼합 버전·선택 UI. ETA/worker liveness는 unknown, `oidc/gpu_execution/kubernetes/offline_deadline` capability는 false다. 감사 목록은 현재 commit된 행의 keyset 조회이며 lossless stream/snapshot export는 아니다. T-03 전체 또는 P0 수용 완료로 표시하지 않는다.

전체 pytest **57 passed**(의존성 deprecation 경고 2개), ruff 58개 파일, mypy source 46개, OpenAPI snapshot과 문서/원본 보존 검증이 통과했다. 새 관리 API 13개 시험 사례, 구버전 upgrade의 정상/기존 비활성 신원/기존 비활성 membership 사례가 포함된다.

## 환경과 종료 상태

기존 Conda/시스템 환경은 변경하지 않았다. `.venv` exact lock 유지. 개발 DB는 pgserver 0.1.4 번들의 PostgreSQL 16.2, 소유자 전용 Unix socket이며 운영 버전 채택이 아니다. `.local` DB는 001/002 checksum을 보존하고 003까지 upgrade·재실행한 뒤 중지했다. 개발 DB 작업/원장/감사 기존 행은 각 0개였고, 데이터가 있는 upgrade는 임시 DB fixture로 검증했다. token/config는 Git 제외, API/worker 상주 프로세스 없음. 다음에 README의 local_postgres → init → api/worker 순서로 재개한다.

실제 대상은 사용자가 지정한 첨부 `test_cluster.yaml`의 **local context**다. credential을 저장소에 복사하지 않았다. 이번 단계는 실제 클러스터 조회·변경·GPU 실행을 하지 않았다. 마지막 관측은 2026-09-16T13:10:52Z(spark-6bd6 arm64/GB10 GPU1, workstation1 amd64/TITAN RTX GPU1, workstation2 cordoned/GPU 미표시)이며 현재 상태 보장이 아니다. 통합 직전에 재조회한다. fake capacity 2는 별도의 모의 설정이다.

## 다음 구현 묶음과 완료 기준

1. **T-07 agent 등록·실행/관측 경계:** 중앙 등록 신원, 명령/관측 schema, Execution ownership/epoch/fencing·snapshot/relist 계약을 개발 가능한 범위로 좁혀 구현한다. 실제 OIDC 제공자·issuer/audience/등록자 권한, 지정 클러스터 namespace/RBAC/저장·exact runtime 조합은 미확인 입력으로 유지한다. 먼저 로컬 adapter/프로토콜·장애 주입을 검증한다.
2. **T-07/08 실제 CPU 통합 준비:** 기존 test_cluster.yaml/local context를 재조회하고 설치할 namespace/서비스계정/권한/리소스와 정리 기준을 문서로 구체화한다. 로컬 개발 신원을 공유 클러스터에 배포하지 않는다. CPU Job의 create/cancel/관측/UID 기반 반환부터 검증하며 GPU 지원으로 보고하지 않는다.
3. **T-09~11 후속:** 실제 deadline·반환 증거 → 단일 GPU → 혼합 2노드 학습 → 보고/ETA/checkpoint/resume. 기간 예산·운영 restore·audit snapshot export/보존·대규모 fairness/SLO는 별도 검증한다. 연구용 SDK progress 타입을 실제 보고·ETA 구현으로 과장하지 않는다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침, docs/design/status.md, implementation-contract.md,
quota-accounting-contract.md, identity-diagnostics-contract.md,
development-evidence.md, implementation-plan.md를 읽어라.
사용자는 설계 보완과 개발을 승인했다. 기존 handoff의 구현 금지를 현재 지시로 취급하지 마라.
API/CLI+PostgreSQL+durable fake quota/시간/usage와 권한 관리·감사·진단까지 구현했다.
다음은 T-07 agent 등록/Execution 명령·관측/fencing의 로컬 구현과 T-08 CPU 통합 준비다.
운영 OIDC는 port만 있으며 아직 구현된 verifier가 없다.
6계층 예약/Unknown 보류/정수 회계/중복 방지와 내구 권한 철회 계약 및 57개 tests를 보존하라.
실제 GPU/멀티노드/ETA/kubeconfig 발급은 아직 없으며 완료로 보고하지 마라.
실제 클러스터는 기존 test_cluster.yaml/local이다. 기본 kubeconfig나 다른 context를 쓰지 마라.
설치/GPU 실행은 구체적인 변경·자원·시간·호환·종료/반환 조건을 확인하고 진행하라.
code/test/추적 증거/미완료/인계 상태를 함께 갱신하라.
```
