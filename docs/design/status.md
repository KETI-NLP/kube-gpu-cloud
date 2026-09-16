# 다음 세션 인계 상태 — v0.4 quota·시간·회계

2026-09-17. 사용자는 설계 보완 후 별도 작업 디렉토리 생성·git init·개발 진행을 승인했고, 다음 단계 진행도 승인했다. 과거 handoff의 구현 금지 문구를 현재 지시로 해석하지 않는다.

## 저장소와 작성 원본

제품 Git 저장소: `/home/san/backup/gpu_platform/platform`, branch main. 이전 기반 commit은 `0a24991`이다. 이 단계의 commit은 `git log -1`로 확인한다. 상위 docs는 과거 이력이며 수정 원본은 제품 저장소다. handoff Markdown 11개는 보존했다.

[제품 README](../../README.md) → [v0.3 구현 계약](implementation-contract.md) → [v0.4 quota·회계 계약](quota-accounting-contract.md) → [개발 증거](development-evidence.md)를 읽는다. 전체 목표·267개 요구사항 행과 실제 부분 증거를 구분한다.

## 현재 실행 가능한 범위

- Python 3.12 uv workspace의 server/agent/client/CLI/training SDK와 PostgreSQL UoW/내구 outbox. UI 없이 로컬 API·독립 CLI·worker를 사용한다.
- 개발 신원/객체 권한, 제출 검증·멱등성·서명 cursor·ETag 취소·operation. 운영 profile은 시작 거절.
- tenant/principal(여러 프로젝트 합계)/billing team/project/pool/physical의 GPU·CPU·RAM quota, 작업 시간 상한. 모든 bucket을 정렬 잠금 후 reservation/grant/Authorize/감사를 원자 기록.
- `gpuctl quota show/set`, 별도 로컬 operator 정책 관리자, If-Match·멱등키·변경 사유 감사. physical cap은 관리 API로 변경 불가.
- Prepare → admission → Authorize → **Running(fake)** → 취소/시간 초과 → 전체 반환 확인 → 정산. 자연 완료와 실제 GPU 계산은 아직 없음.
- Held/Bound/Unknown/Released 예약. 관측 단절·불완전 Stop은 사용 quota를 유지한다. disabled 신원은 신규 승인 거절 및 기존 실행 Stop으로 정리한다.
- 모의 rank allocation 구간, 전체 attempt/rank의 시간 합집합과 각 자원시간 합계, UTC 월 분할 append-only ledger, 잠정/확정 usage·remaining·overrun. 조회 합계는 단일 MVCC snapshot.
- bounded 후보 순환·lease/retry/fencing·중복 정산 방지. agent 명령/ACK와 SDK 타입은 기존 범위이며 실제 전송 미구현.

**아직 미구현:** 운영 OIDC·조직/역할/멤버십 관리 API·감사 조회, 실제 K8s/agent/GPU·독립 deadline enforcer·학습 자연 완료/재개·ETA/checkpoint·추론·AccessLease/kubeconfig·가격/기간 예산·복원/업그레이드 공존·선택 UI. 현재 grant는 attempt당 하나, epoch/revision=1이며 갱신·재개 API는 없다. `gpu_execution/kubernetes/offline_deadline/period_budget` capability는 false다. T-02/09 전체 또는 P0 완료로 표시하지 않는다.

전체 pytest **42 passed**(의존성 deprecation 경고 2개), ruff/mypy/OpenAPI snapshot·문서 링크/267행/원본 11개 hash 검증이 통과했다. 상세 명령과 범위는 개발 증거를 따른다.

## 환경과 종료 상태

기존 Conda/시스템 환경은 변경하지 않았다. `.venv` exact lock 유지. 개발 DB는 pgserver 0.1.4 번들의 PostgreSQL 16.2, 소유자 전용 Unix socket이며 운영 버전 채택이 아니다. `.local` DB는 001→002 upgrade와 init 재실행을 확인하고 중지했다. token/config는 Git 제외, API/worker 상주 프로세스 없음. 다음에 README의 local_postgres → init → api/worker 순서로 재개한다.

실제 대상은 사용자가 지정한 첨부 `test_cluster.yaml`의 **local context**다. credential을 저장소에 복사하지 않았다. 이번 단계는 실제 클러스터 조회·변경·GPU 실행을 하지 않았다. 마지막 관측은 2026-09-16T13:10:52Z(spark-6bd6 arm64/GB10 GPU1, workstation1 amd64/TITAN RTX GPU1, workstation2 cordoned/GPU 미표시)이며 현재 상태 보장이 아니다. 통합 직전에 재조회한다. fake capacity 2는 별도의 모의 설정이다.

## 다음 구현 묶음과 완료 기준

1. **T-03/04/06 신원·정책 관리와 진단:** 역할/멤버십 비활성·복구 writer, 정책 관리자 범위, 감사/event 조회 API/CLI, 운영 OIDC port 계약을 구체화한다. 실제 writer와 admission의 경합에서 철회 전/후 결과, 타 tenant 차단, reason/감사 원자성, 장기 대기 원인 조회를 시험한다. 직접 SQL로만 수행하던 철회 시험을 공인 관리 경로로 옮긴다.
2. **T-09 후속:** 다른 attempt/재개·grant 갱신, 가격/기간 예산·회계 정정은 별도 계약과 시험으로 추가한다. 현재 unit union 시험을 실제 resume 완료 증거로 쓰지 않는다. 대규모 fairness/부하·보존 계획을 검증한다.
3. **T-07 이후 실제 통합 준비:** 첨부 context 재조회 → namespace/RBAC/등록 신원·exact image/런타임·저장·네트워크·GPU/시간 범위를 구체화 → CPU adapter 검증 → 단일 GPU → 혼합 2노드 학습/추론 순서. 공유 클러스터에는 개발 인증을 배포하지 않는다. 실제 fencing·독립 deadline·반환 증거와 kubeconfig 권한 제한 gate를 유지한다.

## 다음 세션 프롬프트

```text
/home/san/backup/gpu_platform/platform에서 이어가라.
저장소 지침, docs/design/status.md, implementation-contract.md,
quota-accounting-contract.md, development-evidence.md, implementation-plan.md를 읽어라.
사용자는 설계 보완과 개발을 승인했다. 기존 handoff의 구현 금지를 현재 지시로 취급하지 마라.
API/CLI+PostgreSQL+durable fake quota/시간/usage까지 구현되어 있다.
다음으로 T-03/04/06의 권한 관리 writer·감사/상태 진단 경로를 좁은 단위로 구현·검증하라.
현재 6계층 예약/Unknown 보류/정수 회계/중복 방지 계약과 tests를 보존하라.
실제 GPU/멀티노드/ETA/kubeconfig 발급은 아직 없으며 완료로 보고하지 마라.
실제 클러스터는 기존 test_cluster.yaml/local이다. 기본 kubeconfig나 다른 context를 쓰지 마라.
설치/GPU 실행은 구체적인 변경·자원·시간·호환·종료/반환 조건을 확인하고 진행하라.
code/test/추적 증거/미완료/인계 상태를 함께 갱신하라.
```
