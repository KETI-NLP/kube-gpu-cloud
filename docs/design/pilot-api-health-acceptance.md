# v0.113 pilot API health acceptance 계약

2026-09-22. v0.112의 current service reconcile receipt를 실제 HTTPS liveness/readiness probe에 연결하는
P2-D1 로컬 구현 묶음이다. [검증 기록](../evidence/pilot-api-health-acceptance-2026-09-22.json)과
[현재 상태](status.md)를 함께 본다. localhost TLS adapter 시험은 수행했지만 실제 pilot host의 systemd/API를
기동하거나 수용한 기록은 아니다.

## 입력·신원 결합

host materialization intent/receipt v2는 source pilot config SHA를 보존한다. v0.112의 로컬 v1 fixture를 조용히
확장하지 않고 명시적으로 version을 올렸으며 실제 host v1 설치 이력은 없다. health acceptance는 같은 host-install
directory lock에서 account/unit/credential bytes, current materialization receipt와 current successful service receipt를
다시 검증한다. 다음 값 전체를 operation request SHA와 owner-private intent에 고정한다.

- deployment/schema, materialized bundle과 materialization receipt SHA
- exact service receipt bytes SHA와 expected-current health CAS
- source config SHA, pinned PEM SHA와 leaf DER SHA
- configured listen host/port와 operation UUID

source config bytes가 materialization 때의 SHA와 다르거나 service reconcile이 pending/failed/stale이면 probe 전에
거부한다. plan/status는 network에 접촉하지 않으며 path, DSN, private key나 credential을 출력하지 않는다.

## pinned HTTPS probe와 의미

real adapter는 TLS 1.2 이상, 5초 timeout, 최대64KiB response를 사용한다. config가 pin한 regular certificate bytes에서
leaf DER SHA를 계산하고 TLS handshake 직후 request bytes를 보내기 전에 peer leaf와 exact 비교한다. 그 뒤에만
`GET /health/live`, `GET /health/ready`를 각각 새 연결로 보내 HTTP/1.1 200, 단일 Content-Length,
`application/json`과 exact pilot response를 확인한다.

성공 receipt의 `api_readiness_validated=true`는 해당 시점에 process liveness와 DB exact-schema readiness endpoint가
같은 pinned API identity에서 응답했다는 뜻이다. worker source/dispatch, cluster/GPU, allocation/fence/release와 원장·
Credit 의미는 검사하지 않는다. 그래서 `cluster_readiness_validated=false`,
`gpu_physical_return_validated=false`를 명시한다. 404, service 종료 또는 health 누락으로 물리 반환이나 Unknown 해제를
추정하지 않는다.

## 내구 intent·실패·재시작

별도 append-only hash-chain event와 success/failure receipt를 둔다. intent, live probe, success receipt/event,
failure receipt/event 직후 중단을 복구한다. probe는 read-only GET이므로 terminal event 전 중단은 current binding을
재검사한 뒤 둘 다 다시 probe한다. terminal success는 probe를 반복하지 않고 current receipt를 검증해 intent만 정리한다.
terminal failure는 실패를 보존한다.

8 concurrent writer 중 current CAS를 통과한 한 operation만 성공한다. 같은 operation/request의 current success replay는
멱등이고 다른 request 재사용은 거부한다. 새 service reconcile receipt가 생기면 과거 health receipt는 자동으로 stale이
되어 readiness를 주장하지 못한다. health 실패는 service를 임의 stop/restart하거나 migration, 재전송, accounting,
reservation/Credit/slot/Unknown release를 수행하지 않는다.

## 로컬 검증과 남은 D1

신규 12개는 성공 binding, 네 success 중단 경계, 두 failure 중단 경계, 잘못된 body, retry, 8 writer CAS,
operation replay, service/config/receipt drift, CLI real-root gate와 실제 localhost TLS handshake/leaf pin 변경 거부를
검증한다. 확대 관련 119개는 새 `/tmp` PostgreSQL, 격리 filesystem, fake service manager와 localhost TLS만 사용한다.

실제 host account/credential 접근 격리, real systemd start 뒤 실제 제품 API probe, worker restart/drain, journal
redaction·retention·disk-full, DB/archive backup 책임과 real rollback은 남는다. real CLI mutation은 target `/`와 명시
`--execute`만 허용하지만 이 작업에서는 실행하지 않았다.
