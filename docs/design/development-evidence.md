# 첫 로컬 개발 슬라이스 — 구현·검증 증거

2026-09-16 / v0.3. 제품 저장소 `platform/`, Python 3.12.10/Linux amd64. 실제 cluster와 GPU는 사용하지 않았다. 아래는 전체 요구사항 수용 완료가 아니라 첫 prepare/cancel 경로의 부분 증거다.

## 실제 수행 결과

| 검사 | 결과 / 범위 |
|---|---|
| pytest 전체 | **19 passed, 2 dependency deprecation warnings, 11.14초** |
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
| ruff | 43 Python 파일 포맷 확인, lint 통과 |
| mypy | 선택한 package source 35개 파일 통과; check_untyped_defs 기준, 전체 strict typing 완료를 뜻하지 않음 |
| OpenAPI | 생성 snapshot 일치; 실행 중 DB/credential 없이 생성 가능 |
| 독립 설치 | 별도 venv에서 CLI/client에 server/Kubernetes 없음; SDK에 server/Kubernetes/torch 없음 |
| uv | 47개 package lock 확인, 개발 환경 frozen sync; 기존 Conda 환경 변경 없음 |
| 원격 CI | workflow 정의만 추가, 실제 CI 서비스 실행·배포 없음 |

pytest 경고 2개는 고정한 Starlette TestClient의 httpx/AnyIO deprecated 경로에서 발생했다. 시험 실패는 아니며 이후 의존성 갱신 시 해소 여부를 확인한다. 경고를 숨기지 않았다.

주요 고정 버전: FastAPI 0.141.1, Pydantic 2.13.5, psycopg 3.3.5/pool 3.3.1, Uvicorn 0.53.0, httpx 0.28.1, Typer 0.27.2, pytest 9.1.1, uv 0.12.15. 전체 전이 의존성과 hash는 [uv.lock](../../uv.lock)에 있다. pgserver 0.1.4의 PostgreSQL 16.2는 개발 전용 바이너리이며 테스트 클러스터나 운영 DB 버전과 무관하다.

## 실제 파일 연결

| 티켓·요구 연결 | 구현 / 실행한 시험 | 아직 남은 범위 |
|---|---|---|
| T-01 / 모듈·headless 기반 | [workspace](../../pyproject.toml), [import/명령 검사](../../tests/test_boundaries_protocol.py), [CI 정의](../../.github/workflows/checks.yml) | remote CI 실행, 실제 agent arm64 image |
| T-02 / NFR-01·AT-17 일부 | [migration/UoW](../../packages/server/src/gpu_platform/adapters/postgres/database.py), [DB/API 시험](../../tests/test_api_transactions.py) | Grant/Reservation/UsageInterval·정책 모델, upgrade 공존/운영 복구 |
| T-03 / FR-02·AT-01 일부 | [identity repository](../../packages/server/src/gpu_platform/adapters/postgres/repositories.py), 동일 DB/API 시험 | 운영 OIDC·팀 위임·만료·정책 writer·공유 cluster 신원 |
| T-04 / FR-34·AT-17 일부 | [API](../../packages/server/src/gpu_platform/transport/api.py), [생성 계약](../../api/openapi.json), 동일 DB/API 시험 | 전체 관리 API·events/attempts·완성 WorkloadView·release 호환 fixture |
| T-05 / AT-17 일부 | [worker](../../packages/server/src/gpu_platform/application/worker.py), [복구 시험](../../tests/test_worker_recovery.py) | 실제 agent 명령/관측·운영 dead-letter 진단/인가된 재처리·지속 부하 시험 |
| T-06 / FR-34·AT-13 일부 | [CLI](../../packages/cli/src/gpu_platform_cli/main.py), [HTTP/프로세스 E2E](../../tests/test_cli_http.py) | fake 실제 할당/완료·시간·usage 경로; 전체 대표 사용자 여정 |
| SA-01·03·04 일부 | [agent 명령 타입](../../packages/agent/src/gpu_platform_agent/commands.py), import/명령 검사 | Authorize/Checkpoint runtime 구현과 PVC journal 내구성/HA |
| T-09 / FR-07·시간·회계 | ledger 저장 구조와 미할당 조회만 있음 | **admission·quota·누적시간/GPU-time 정산 미착수**, 50개 경합 시험 미수행 |
| T-07~11, R-01~07, UR-01 | 설계와 후속 gate 유지 | 실제 K8s/GPU·ETA/checkpoint·추론·kubeconfig 발급·운영 복원·UI 미구현 |

기존 traceability 267행의 수용 조건은 그대로다. 위 부분 시험만으로 FR/AT 전체 행을 완료 처리하지 않는다. `tests/acceptance/...`는 여전히 미래 경로이며 현재 시험 경로는 위 표가 작성 원본이다.

## SA 처리 상태

- SA-01: 본 명령 계약 수정, action별 key 타입/시험 적용. 실제 Checkpoint/Authorize 실행은 후속.
- SA-02: READ COMMITTED와 guard mode·retry 계약 반영, 공유 guard/철회 경합 시험. 계층 quota bucket은 T-09 전.
- SA-03: package/port/UoW/import 경계 적용·독립 설치 확인. 모든 후속 모듈과 full strict typing 검증 완료는 아님.
- SA-04: single writer/PVC journal·ACK 규칙 확정, ACK 순서 타입 시험. 실제 journal 저장/재배치/HA 미검증.
- SA-05: bounded DB pool/claim·aging/retry/body/page 제한 적용. 프로젝트별 fairness·spool/stream 용량·운영 retention/부하 시험은 후속.
- SA-06: protocol 1.0/0.1 개발 릴리스·OpenAPI·checksum migration 적용. 직전 minor가 없으며 혼재 버전·장기 backlog 시험은 후속.
- SA-07: gateway 책임/구현 순서 확정, capability=false. 보안/프로토콜 구현·시험 미착수.
- SA-08: 개발 profile 제안 확정. 20 concurrent submit 외 1,000 pending/replica 비교·운영 SLO 측정은 미수행.
- SA-09: 독립 deadline·실제 반환 공급자 미정, 실제 GPU 통합/운영 gate 유지.

## 재현과 종료 상태

[제품 README](../../README.md)의 frozen sync·검사·로컬 실행 명령으로 재현한다. 테스트가 생성한 임시 DB/HTTP 프로세스는 종료·삭제했다. 개발용 `.local` 데이터는 Git에서 제외하고 보존하며 이번 세션 종료 전에 로컬 개발 PostgreSQL도 중지한다. API/worker 상주 프로세스는 남기지 않는다. 다음 세션은 `scripts/local_postgres.py`와 server init/api/worker로 다시 시작한다.
