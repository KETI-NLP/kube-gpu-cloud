# v0.189 최신 소스 전체 로컬 회귀와 archive surface 수정

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/local-full-regression-v0189-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위

외부 P1 수용 입력이 없는 동안 독립적으로 가능한 P3-RC 로컬 회귀를 최신 v0.188 소스에서 실행했다.
수집된 237개 테스트 파일·4,706건을 파일별 case 수 내림차순으로 정렬하고, 당시 누적 case 수가 가장 작은
shard에 차례로 배치해 1,177·1,177·1,176·1,176건의 비중복 네 shard를 만들었다. 각 pytest 프로세스는
자기 새 `/tmp` PostgreSQL fixture를 사용했다. 보존35DB, 실제 cluster/host/managed DB/GPU와 production
accounting에는 접촉하지 않았다.

## 최초 실패와 수정

최초 실행은 shard 1·2·4가 모두 통과하고 shard 3에서 1건이 실패해 합계 4,705통과·1실패였다.
`test_current_first_party_archive_reference_inventory_is_reviewed`가 `allocation_outbox.py`의
`__import__("json")` 동적 호출을 새 archive surface로 정확히 탐지했다. 대응 release outbox는 이미 정적
`import json`을 사용하고 있었고 allocation outbox도 동적 로딩이 필요하지 않았다.

승인 inventory에 동적 호출을 추가하지 않고 allocation outbox를 정적 `import json`/`json.loads`로 바꿨다.
wire, SQLite schema, raw/head/ACK, retry, accounting eligibility에는 변화가 없다. archive scanner와
allocation outbox/provider/authority acceptance 집중 시험 24/24 통과 뒤 네 shard 전체를 동일 수정 소스에서
다시 실행했다.

## 최종 결과와 경계

수정 후 재실행은 shard별 1,177·1,177·1,176·1,176건, 합계 **4,706/4,706 통과**, 실패·오류·건너뜀 0이다.
각 shard는 같은 deprecation 경고 2개를 보고했다. ruff, format 745파일, mypy 431 source, compileall,
design check, PodResources/NRI proto, offline lock 57 packages와 wheel 7개도 통과했다. agent wheel에는 정적
`import json`이 있고 `__import__`는 없다.

이는 최신 소스의 clean 로컬 회귀 근거이며 P3-RC 운영 수용은 아니다. 전용 target/RBAC, schema061 managed
DB/private authority custody가 없으므로 P1-O3/P1-V1/V2, P2 live, P3 live/restore는 계속 미수용이다.
