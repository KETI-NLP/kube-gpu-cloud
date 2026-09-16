# v0.4 quota·시간·회계 구현 계약

2026-09-17. T-02/09의 PostgreSQL+fake 구현 범위다. 실제 GPU·Kubernetes·오프라인 deadline capability는 false를 유지한다. v0.3 prepare/cancel에 자동 admission→모의 할당→취소/시간 초과→정산을 추가한다.

## 원자 승인과 정책

GPU units/CPU millicores/memory bytes를 tenant, principal(tenant 전체), billing team, project, pool view, physical domain의 모든 quota bucket에 예약한다. alias pool도 동일 physical bucket을 참조한다. 같은 bucket은 ID 순서대로 FOR UPDATE한다. 조회용 tenant/principal/team/project guard는 FOR SHARE, 변경자는 같은 guard에 FOR UPDATE를 사용한다. guard→workload→bucket→reservation/interval→outbox 완료 순서다. claim transaction은 별도로 짧게 끝낸다. [PostgreSQL 행 잠금](https://www.postgresql.org/docs/16/explicit-locking.html), [READ COMMITTED](https://www.postgresql.org/docs/16/transaction-iso.html).

admission 시 최신 신원/멤버십과 desired/generation/attempt를 확인한다. 모든 요청 자원과 max_allocated_ms가 개별 cap을 넘으면 제출/검증 단계에서 422, 동시 소비로 부족하면 대기한다. schema/정책 bucket 누락은 승인 거절이다. Reservation+immutable Grant+Authorize outbox+감사는 동일 UoW다. attempt당 reservation은 하나, grant revision은 1부터 시작한다. 할당 관측은 예약의 Bound 전환이며 예약을 다시 더하지 않는다.

Reservation은 Held/Bound/Unknown/Released다. 시간 만료·관측 단절·Stop ACK만으로 해제하지 않는다. 전체 interval의 종료와 runtime fencing/반환 증거를 확인한 같은 transaction에서 원장 기록 및 모든 bucket 차감을 수행한다. 사용자 cancel과 타임아웃은 같은 workload lock을 사용한다. 최초 종료 사유가 보존되며 terminal workload를 재승인하지 않는다.

quota 조회 API는 현재 project 권한과 본인 principal 범위만 제공한다. 정책 변경은 별도 개발 운영 신원에게만 허용하고 If-Match/멱등키·감사를 적용한다. physical cap 변경은 이 API에 노출하지 않는다. cap 축소는 기존 예약을 지우지 않으며 신규 승인부터 적용한다. 시험 기본값은 로컬 시뮬레이션 설정으로 실제 클러스터 정책이 아니다.

## 시간과 원장

관측은 신뢰한 runtime port에서만 받는다. 사용자가 usage/할당 증거를 HTTP로 제출하는 API는 제공하지 않는다. 단일 attempt/epoch=1 범위에서 allocation UID, attempt, resource envelope와 start/end를 대조하고 같은 UID의 다른 시작·수량·종료 증거는 Conflict다. 중복 종료는 새 원장을 만들지 않는다.

workload 시간은 모든 attempt/rank의 할당 반개구간 합집합 길이(ms), GPU 시간은 각 구간 길이×GPU 수량의 합이다. CPU/memory도 독립 단위로 합산한다. datetime은 UTC aware이고 자원시간은 정수/numeric이다. 음수·end<start를 0으로 숨기지 않는다. 열린 구간은 provisional 조회로 계산하며 확정 ledger와 중복 합산하지 않는다. 폐쇄 구간은 UTC 월 경계로 segment를 나누고 `(interval,segment start)` 유일키의 append-only 원장으로 정산한다. 이번 로컬 정산 timezone은 UTC 고정이며 다른 조직 timezone/가격/마감 후 조정·기간 예산은 후속이다.

시간 소비는 allocation 시작부터이며 Held 대기는 제외한다. runtime의 start window는 30초이고 지난 미시작 grant는 시작 금지 후 Stop/fence를 통해 정리한다. 최초 할당 시 누적 잔여시간으로 deadline을 고정하며 재전송/worker 재시작은 이를 늘리지 않는다. time limit 후 cleanup 지연도 할당 사용량/overrun으로 계산한다. 영속 관측 시각의 high-water를 보존한다. 조회의 provisional은 현재 DB 시각과 high-water 중 큰 값으로 계산하지만, 관측 사이 시계 역행이나 최종 종료 증거 도착으로 이전 잠정 표시값이 낮아질 수 있다. 확정 ledger는 수정하지 않는다. clock rollback에서 실제 강제 종료를 보장하는 기능은 아직 false다.

## worker와 fake

Prepare Applied 뒤 scheduler가 대기 항목을 순회해 admission을 수행한다. active/대기 각각 50개씩 마지막 조회가 오래된 항목부터 순환하며, 후보 선택은 짧은 별도 transaction에서 완료한다. 이는 장기 미승인 항목 뒤의 영구 기아를 피하는 구현이며 프로젝트 가중 공정성·대규모 처리량 보장은 아니다. Authorize는 grant/resource hash/start window를 확인하고 rank별 모의 allocation을 내구 저장한다. runtime snapshot은 CPU/GPU 연산을 실행하지 않는 시뮬레이션 증거다. deadline은 worker의 주기적인 runtime 관측에서 집행하며 worker 전체 중단 시 독립 종료를 보장하지 않는다. 실제 runtime deadline/enforcer는 T-07 이후 gate다.

늦은 Authorize의 allocation도 회계 증거로 수집하되 최신 desired를 덮지 않는다. Stop이 먼저 적용된 tombstone은 새 allocation 생성을 막는다. runtime 장애/반환 증거 누락은 reservation Unknown·Stopping/Unknown으로 유지한다. 여러 worker가 같은 snapshot을 처리해도 workload lock과 event/ledger key로 중복 정산하지 않는다.

## 필수 검증

1 GPU cap에 50 concurrent admission→1개 승인, 나머지 대기; 동일 attempt 중복 승인→한 예약; 개인별 다중 프로젝트 합계와 alias physical cap; GPU/CPU/RAM cap과 시간 상한; 권한 철회/승인 경합과 cap 변경 revision; Unknown·grant expiry·늦은 create에서 조기 해제 없음; 여러 rank/attempt 구간 union 대 GPU-time sum; 월 경계·중복/역순 관측·시계 역행; timeout 중단·overrun·재시작; 실제 HTTP/CLI quota→submit→Running(fake)→cancel/timeout→usage 조회.


## API·CLI·업그레이드 계약

- `GET /api/v1/quotas?project_id=...&pool_id=...`: 해당 프로젝트와 요청자에 적용되는 6개 bucket/cap/예약/revision. `gpuctl quota show PROJECT [--pool ID]`.
- `PATCH /api/v1/quota-buckets/{id}`: project_id, gpu_cap, cpu_cap, memory_cap, max_elapsed_ms, reason. If-Match와 Idempotency-Key 필수. 로컬 policy_admin만 허용. 403 권한 없음, 404 타 tenant/physical, 412 revision 변경, 409 key 내용 충돌. `gpuctl quota set`과 독립 Python client에 동일 기능.
- workload 조회: 기존 상태 + stop_reason, time(consumed_ms/remaining_ms/overrun_ms/provisional). usage: 확정/잠정 자원시간은 큰 정수 문자열, 예약 GPU/CPU는 정수, memory는 문자열. 모든 합계는 한 MVCC snapshot으로 읽는다.
- migration 001 checksum은 보존하고 002로 확장한다. 기존 project마다 기본 billing team을 만들고 workload의 정산 소속을 backfill한다. 개발 신원 seed는 현재 cap/비활성 상태를 덮지 않는다. 이 단계는 API/worker를 중지한 forward-only upgrade이며 혼합 binary·down migration은 검증 범위 밖이다.
- 자연 완료·새 attempt/재개·grant 갱신·보고/ETA·금액 청구·월 예산은 별도 단계다. 이번 T-02/09 부분 완료를 전체 P0 수용으로 해석하지 않는다.
