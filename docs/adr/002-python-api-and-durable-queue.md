# ADR-002 — Python 모듈형 제어 계층과 지속 큐

날짜: 2026-09-16. 상태: 구현 기본안 채택, 버전/규모 검증 전.

사용자 Python 선호와 기존 유지관리 방향을 반영해 FastAPI API, 별도 지속 worker, cluster Python agent, 독립 client/CLI/training SDK를 사용한다. 모듈형 monorepo+PostgreSQL 하나로 정책/의도/원장/outbox를 원자 기록한다. GPU 연산은 별도 workload에서 실행한다.

초기 큐는 PostgreSQL outbox/lease/CAS/reconcile. Redis/Celery 도입은 추가 운영 의존성과 DB-발행 불일치가 남으므로 현재 보류한다. 메모리 큐/BackgroundTasks는 핵심 업무 내구성을 만족하지 않는다. DB queue lag/lock wait가 합의 목표를 넘거나 재시도/운영 복잡도가 커지면 broker를 추가하되 outbox/멱등 계약을 유지한다.

API는 짧은 async I/O, DB session은 요청/작업마다 분리. agent의 동기 Kubernetes 호출은 bounded pool과 독립 watch/deadline 루프로 처리한다. 성능 검증 전 언어 재작성은 하지 않는다. Go controller는 Python의 실측 한계나 전용 controller 필요가 확인되면 해당 경계만 재평가한다.

07의 4장은 Pydantic/route metadata→OpenAPI snapshot, 11장은 YAML 원본을 동시에 제안해 충돌한다. 최신 Python 방향인 **Pydantic DTO+route metadata를 유일 작성 원본**, 생성 OpenAPI snapshot을 검토/배포 계약으로 선택한다. 현재 Markdown은 의미 설계이고 실행 OpenAPI 원본이 아니다. T-02/04에서 생성 snapshot 재현·breaking diff·client 왕복 검사를 추가한다. YAML과 코드를 수동 이중 관리하지 않는다.

후속 v0.3: [ADR-007](007-first-implementation-contract.md)에서 첫 슬라이스의 동기 FastAPI route+bounded psycopg pool, SQL migration을 채택했다. 초기 실행 모델은 이 후속 결정을 따른다.
