# 로컬 개발 — 구현·검증 증거

2026-09-17 / v0.5. 제품 저장소 `platform/`, Python 3.12.10/Linux amd64. 실제 cluster와 GPU는 사용하지 않았다. 아래는 quota·시간·모의 회계 및 권한 관리·감사·진단까지의 부분 증거이며 전체 요구사항 수용 완료가 아니다. v0.4 기반 commit은 `bdd6e6e`, 이 단계 commit은 Git 이력에 있다.

## 실제 수행 결과

| 검사 | 결과 / 범위 |
|---|---|
| pytest 전체 | **57 passed, 2 dependency deprecation warnings, 46.52초** |
| DB | 임시 **실제 PostgreSQL 16.2**; 테스트별 DB 생성·migration·삭제, suite 끝 server 종료 |
| API 동시성 | 같은 key 20개 병렬 제출 → workload/attempt/operation/outbox/audit/idempotency 각각 1개; 다른 payload 409 |
| 인가 | 다른 프로젝트 workload/operation/usage/list 404, 계정 비활성 후 멱등 cache도 401 |
| transaction | migration 재실행·checksum 변조 거절, 중간 실패 rollback, 복합 tenant FK 거절, 공유 guard 병행·철회 배타 lock |
| cancel | If-Match 428/412, 동일 key 재시도 성공, 취소 먼저 적용 후 늦은 Prepare는 Superseded |
| 장애 | 외부 효과 후 crash 주입·lease 재claim·늦은 worker ACK·DeadLetter/reconcile에서 중복 효과 없음 |
| 반환 불확실 | Stopping/Unknown/ReleaseUnknown 유지, cancel operation 미완료·재시도 |
| CLI 실제 연결 | loopback API subprocess + 별도 worker subprocess + CLI subprocess로 제출·상태·취소·usage·exit code·wait timeout 검증 |
| 명령/ACK | 반복 checkpoint와 grant revision별 효과 key, 연속 ACK hole 보존 |
| 입력/계약 | unknown field·과대 body·미지원 capability·bool-as-integer 거절, validate에 workload 쓰기 없음 |
| ruff | 58 Python 파일 포맷 확인, lint 통과 |
| mypy | 선택한 package source 46개 파일 통과; check_untyped_defs 기준, 전체 strict typing 완료를 뜻하지 않음 |
| OpenAPI | 생성 snapshot 일치; 실행 중 DB/credential 없이 생성 가능 |
| 독립 설치 | 별도 venv에서 CLI/client에 server/Kubernetes 없음; SDK에 server/Kubernetes/torch 없음 |
| uv | 47개 package lock 확인, 개발 환경 frozen sync; 기존 Conda 환경 변경 없음 |
| 원격 CI | workflow 정의만 추가, 실제 CI 서비스 실행·배포 없음 |

pytest 경고 2개는 고정한 Starlette TestClient의 httpx/AnyIO deprecated 경로에서 발생했다. 시험 실패는 아니며 이후 의존성 갱신 시 해소 여부를 확인한다. 경고를 숨기지 않았다.

주요 고정 버전: FastAPI 0.141.1, Pydantic 2.13.5, psycopg 3.3.5/pool 3.3.1, Uvicorn 0.53.0, httpx 0.28.1, Typer 0.27.2, pytest 9.1.1, uv 0.12.15. 전체 전이 의존성과 hash는 [uv.lock](../../uv.lock)에 있다. pgserver 0.1.4의 PostgreSQL 16.2는 개발 전용 바이너리이며 테스트 클러스터나 운영 DB 버전과 무관하다.

## v0.4 추가 증거와 한계

| 검증 | 결과와 해당 시험 |
|---|---|
| 계층 quota | 1GPU physical cap에 50개 병렬 승인 → 1개만 승인; 같은 attempt 50개 재승인 → 추가 예약 없음. 사용자 다중 프로젝트 합계와 pool alias의 physical cap 공유 |
| GPU/CPU/RAM·시간 | cap 초과 요청 거절, 할당 전 대기는 시간 제외. 정책 admin/If-Match/멱등성·감사 reason, cap 축소 중 기존 예약 유지, physical 수정 거절 |
| Unknown | runtime 관측 단절과 미확인 Stop에 예약 유지/operation 미완료; 재연결·전체 반환 증거 후 정산·예약 차감 |
| 시간·fencing | timeout 뒤 2초 반환 지연을 overrun으로 기록. 시작 window 지난 Authorize 거절 후 Stop 전까지 예약 유지. Stop 먼저/늦은 Authorize는 할당 생성 없음 |
| crash/재시작 | Authorize 외부 commit 후 crash → lease 회수 → 동일 allocation/deadline, ledger 1행. Preparing에서 철회 시 승인 거절, Running에서 철회 시 cleanup 가능 |
| 회계 | 여러 rank/attempt 구간의 union 100초와 GPU-time sum 150GPU초 산술 시험. UTC 월/연 경계, 중복 종료, 과거 open snapshot 재도착, 관측 high-water, rollback, ledger UPDATE/DELETE 거절 |
| bounded scan | 작은 batch를 연속 조회해 오래 대기한 앞 항목만 반복 선택하지 않음. 프로젝트 가중 fairness나 처리량 SLO 검증은 아님 |
| HTTP/CLI | 별도 API/worker/CLI 프로세스로 quota show → operator set → submit → Running(fake) → cancel → 양의 settled usage·예약 0 |
| upgrade | 001 checksum 유지·002 확장. 데이터가 있는 구버전 fixture의 workload/billing team backfill·기존 token/ledger 보존·새 admission 시험. `.local` 실제 개발 DB(기존 작업 0개)도 001→002 적용 및 init 재실행 확인 |

추가 코드: [scheduler](../../packages/server/src/gpu_platform/application/scheduler.py), [migration 002](../../packages/server/src/gpu_platform/adapters/postgres/migrations/002_quota_accounting.sql), [upgrade 시험](../../tests/test_upgrade.py). 계약은 [quota·시간·회계](quota-accounting-contract.md)에 있다.

이 테스트는 DB와 모의 allocation의 일관성을 입증한다. GPU 계산·멀티노드 성능/학습 성공·독립 offline deadline·실제 OIDC·kubeconfig 발급을 입증하지 않는다. v0.4 신원 철회는 test DB writer로 시험했다. 아래 v0.5에서 공인 관리 API와 admission의 경합으로 검증을 확장했다. 새 attempt/재개는 산술 함수의 입력으로만 시험했다. worker 전체 중단 시 종료가 보장되지 않고, 실제 cleanup 지연은 과금 가능한 할당 시간으로 남는다. startup migration은 API/worker 중지 후 forward-only이며 old/new 동시 실행·운영 restore·프로젝트 fairness/지속 부하 시험은 남았다.

## v0.5 추가 증거와 한계

| 검증 | 결과 |
|---|---|
| 관리 API | tenant admin 전용 principal/membership 변경, 타 tenant 404, 자기 principal 변경 409, stale revision 412, key conflict 409, reason/ETag·멱등 결과 보존 |
| 현재 인가 | 관리자 역할 하향 뒤 cached mutation 재전송도 403. membership role 하향 즉시 project 감사 차단; 비활성 신원 401, 타 project 진단/이벤트 404 |
| 철회·복구 | principal/membership 각각 disable→restore 동안 worker가 미실행이어도 old workload는 Stop/반환, 새 제출은 승인. 대기 작업도 재승인 거절. revocation DELETE 거절 |
| 실제 writer 경합 | admin API writer 먼저→admission 거절, admission 먼저→기존 예약 유지 후 Stop. 두 순서를 PostgreSQL guard와 thread 동기화로 재현 |
| 원자성 | 감사 insert 직후 오류 주입 시 신원 revision·철회 fence·admin idempotency·감사 전체 rollback, 동일 key 정상 재시도 |
| 감사/진단 | signed cursor 변조/교차 actor·project·target·endpoint 거절, 역할 변경 후 페이지 거절. workload 사건과 QuotaUnavailable/ReleaseUnknown 사실, raw credential/hash/payload 비노출 |
| CLI E2E | 별도 API/worker/CLI 프로세스로 principal list/show/set·membership list/set·audit list·events/diagnostics 및 이전 submit/cancel/usage 여정 |
| migration | 001/002 checksum 유지. 003의 workload 권한 snapshot·tenant 감사·관리 command·revocation fence. populated legacy fixture의 정상/disabled principal/inactive membership 3개 경우와 복구 후 old workload 차단. 실제 `.local` 빈 개발 DB도 002→003 및 재실행 후 종료 |

구현: [관리 use case](../../packages/server/src/gpu_platform/application/administration.py), [신원 repository](../../packages/server/src/gpu_platform/adapters/postgres/identity.py), [관리 DTO/route](../../packages/server/src/gpu_platform/transport/administration.py), [migration 003](../../packages/server/src/gpu_platform/adapters/postgres/migrations/003_identity_diagnostics.sql), [관리 시험](../../tests/test_administration.py). 계약은 [v0.5](identity-diagnostics-contract.md)에 있다. T-03/04/06 및 FR-02/AT-01·AT-13·AT-17의 부분 증거로 연결하며 기존 267행의 수용 조건은 낮추지 않는다.

운영 인증은 [verifier port](../../packages/server/src/gpu_platform/modules/identity/authentication.py)만 있다. 실제 IdP/JWT 검증·로그인/token exchange를 구현하거나 시험한 것이 아니다. 새로운 신원/credential 생성, 커스텀 역할/팀 위임, 전체 runtime 이벤트 stream, 안정적인 audit snapshot export, 외부 저장/retention은 남아 있다. worker liveness와 ETA는 unknown이다. 관리 쓰기는 tenant guard로 직렬화하므로 대규모 관리 트래픽 처리량/SLO를 보장하지 않는다. 실행 중인 외부 명령의 독립 즉시 철회는 실제 agent 통합 gate다.

## 실제 파일 연결

| 티켓·요구 연결 | 구현 / 실행한 시험 | 아직 남은 범위 |
|---|---|---|
| T-01 / 모듈·headless 기반 | [workspace](../../pyproject.toml), [import/명령 검사](../../tests/test_boundaries_protocol.py), [CI 정의](../../.github/workflows/checks.yml) | remote CI 실행, 실제 agent arm64 image |
| T-02 / NFR-01·AT-17 일부 | [migration/UoW](../../packages/server/src/gpu_platform/adapters/postgres/database.py), [DB/API 시험](../../tests/test_api_transactions.py) | 운영 upgrade 공존/복원, 실제 agent 다중 attempt 연계 |
| T-03 / FR-02·AT-01 일부 | [identity repository](../../packages/server/src/gpu_platform/adapters/postgres/identity.py), 동일 DB/API 시험 | 운영 OIDC verifier·신원 발급/만료·팀 위임·공유 cluster 신원 |
| T-04 / FR-34·AT-17 일부 | [API](../../packages/server/src/gpu_platform/transport/api.py), [생성 계약](../../api/openapi.json), 동일 DB/API 시험 | 전체 관리 API·events/attempts·완성 WorkloadView·release 호환 fixture |
| T-05 / AT-17 일부 | [worker](../../packages/server/src/gpu_platform/application/worker.py), [복구 시험](../../tests/test_worker_recovery.py) | 실제 agent 명령/관측·운영 dead-letter 진단/인가된 재처리·지속 부하 시험 |
| T-06 / FR-34·AT-13 일부 | [CLI](../../packages/cli/src/gpu_platform_cli/main.py), [HTTP/프로세스 E2E](../../tests/test_cli_http.py) | 실제 runtime·자연 완료/재개·전체 대표 사용자 여정 |
| SA-01·03·04 일부 | [agent 명령 타입](../../packages/agent/src/gpu_platform_agent/commands.py), import/명령 검사 | Authorize/Checkpoint runtime 구현과 PVC journal 내구성/HA |
| T-09 / FR-07·시간·회계 일부 | [정책/예약](../../packages/server/src/gpu_platform/adapters/postgres/policy.py), [회계](../../packages/server/src/gpu_platform/adapters/postgres/accounting.py), [quota·복구 시험](../../tests/test_quota_accounting.py), [구간 산술](../../tests/test_accounting_math.py) | 실제 GPU 증거·독립 deadline·재개·기간 예산·회계 정정 미구현 |
| T-07~11, R-01~07, UR-01 | 설계와 후속 gate 유지 | 실제 K8s/GPU·ETA/checkpoint·추론·kubeconfig 발급·운영 복원·UI 미구현 |

기존 traceability 267행의 수용 조건은 그대로다. 위 부분 시험만으로 FR/AT 전체 행을 완료 처리하지 않는다. `tests/acceptance/...`는 여전히 미래 경로이며 현재 시험 경로는 위 표가 작성 원본이다.

## SA 처리 상태

- SA-01: 본 명령 계약 수정, action별 key 타입/시험 적용. fake Authorize 적용. 실제 Checkpoint/Authorize 실행은 후속.
- SA-02: READ COMMITTED와 guard mode·retry 계약 반영, 공유 guard/철회 경합 시험. 계층 quota bucket 정렬 잠금 및 50개 승인 경합 시험 적용.
- SA-03: package/port/UoW/import 경계 적용·독립 설치 확인. 모든 후속 모듈과 full strict typing 검증 완료는 아님.
- SA-04: single writer/PVC journal·ACK 규칙 확정, ACK 순서 타입 시험. 실제 journal 저장/재배치/HA 미검증.
- SA-05: bounded DB pool/claim·aging/retry/body/page 제한 적용. 프로젝트별 fairness·spool/stream 용량·운영 retention/부하 시험은 후속.
- SA-06: protocol 1.0/0.1 개발 릴리스·OpenAPI·checksum migration 적용. 직전 minor가 없으며 혼재 버전·장기 backlog 시험은 후속.
- SA-07: gateway 책임/구현 순서 확정, capability=false. 보안/프로토콜 구현·시험 미착수.
- SA-08: 개발 profile 제안 확정. 20 concurrent submit과 50 concurrent admission 외 1,000 pending/replica 비교·운영 SLO 측정은 미수행.
- SA-09: 독립 deadline·실제 반환 공급자 미정, 실제 GPU 통합/운영 gate 유지.

## 재현과 종료 상태

[제품 README](../../README.md)의 frozen sync·검사·로컬 실행 명령으로 재현한다. 테스트가 생성한 임시 DB/HTTP 프로세스는 종료·삭제했다. 개발용 `.local` 데이터는 Git에서 제외하고 보존하며 이번 세션 종료 전에 로컬 개발 PostgreSQL도 중지한다. API/worker 상주 프로세스는 남기지 않는다. 다음 세션은 `scripts/local_postgres.py`와 server init/api/worker로 다시 시작한다.
