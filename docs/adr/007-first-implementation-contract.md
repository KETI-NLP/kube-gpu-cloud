# ADR-007 — v0.3 설계 보완과 첫 로컬 구현

2026-09-16. 상태: 사용자 개발 진행 승인에 따라 첫 슬라이스 적용.

제품은 상위 workspace의 `platform/` 하위 독립 Git 저장소에 둔다. 기존 docs를 처음 한 번 가져왔으며 이후 이 저장소의 docs가 작성 원본이다. 상위 docs는 이전 인계 이력으로 남긴다. 원본 handoff의 내용과 hash는 유지한다.

[구현 계약](../design/implementation-contract.md)에 SA-01 명령 전송/효과 키, SA-02 READ COMMITTED+공유 guard/배타 소비 lock, SA-03 port/UoW/import 경계를 채택했다. agent spool/부하/버전/gateway는 단계별 구현 계약을 정했고 실제 공급자·성능 목표는 통합 gate로 유지한다.

첫 DB adapter는 psycopg 3와 매개변수 SQL을 사용한다. SQLAlchemy/Alembic 후보 대신 checksum/단일 runner lock/transaction을 갖춘 forward SQL migration으로 시작한다. 새 migration을 추가하며 이미 적용된 파일을 수정하지 않는다. DB 복원·운영 역할 분리·확장 후 축소 migration의 실제 운영 검증은 후속이다.

짧은 동기 use case는 FastAPI 동기 route에서 실행한다. sync DB 호출을 async event loop에 넣지 않는다. API pool 8/worker pool 4, 연결 대기·SQL timeout을 둔다. [FastAPI 동시성](https://fastapi.tiangolo.com/async/), [psycopg 동시성](https://www.psycopg.org/psycopg3/docs/advanced/async.html).

개발 DB는 pgserver wheel의 PostgreSQL 16.2를 외부 TCP 없이 격리 Unix socket으로 실행한다. 기존 Docker 접근 제한을 해결하기 위해 호스트 daemon 권한이나 클러스터를 바꾸지 않는다. 이 개발 바이너리는 운영 버전 채택이 아니다. 의존성은 uv workspace/lock으로 고정하고 별도 가상환경으로 독립 CLI/SDK를 시험한다. [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/), [pgserver 원본](https://github.com/orm011/pgserver).

현재 runtime은 별도 schema에 저장하는 durable fake prepare/cancel이다. GPU 할당·시간·quota·학습을 구현했다고 표시하지 않는다. 실제 release 증거가 없는 결과를 완료 처리하지 않는 worker 규칙은 지금부터 적용한다. fake의 저장소 격리는 코드/트랜잭션 경계이며 동일 PostgreSQL 장애 영역을 가진다. 실제 agent/DB 권한 분리의 증거로 사용하지 않는다.
