# v0.105 populated DB 복원·회계 재대조 계약

2026-09-21. [v0.104 복구 격리 계약](restore-quarantine-contract.md)의 다음 P3-V2 로컬 묶음이다.
[검증 기록](../evidence/restore-database-audit-2026-09-21.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다. 새 `/tmp` PostgreSQL만 사용한
합성 populated graph 실복원이며 운영 DB·클러스터·서비스의 복구 수용은 아니다.

## 읽기 전용 snapshot과 exact state

`gpu-platform-deploy restore-database-snapshot`은 owner-private DSN 파일만 읽고 repeatable-read/read-only
transaction에서 정확한 SQL001..057 이름·checksum을 확인한다. `control`, `fake_runtime`, `public`의 모든 base table
행을 canonical JSON으로 정렬해 표별 행 수와 SHA-256을 기록하고 identity sequence의 현재값·증가폭·상한·cycle/cache도
별도 지문으로 고정한다. 출력은 O_EXCL owner-private 파일이며 CLI 응답에는 DSN·경로·행 원문을 넣지 않는다.

`--require-populated-graph`는 다음 범주가 각각 한 건 이상인 경우에만 drill snapshot을 만든다.

- OIDC 외부 신원 mapping과 사용자 workload spec
- pending/issued command, 종료·미종료 usage interval, Unknown Credit hold
- placement/backend generation과 unresolved invocation slot
- access lease, observer raw batch/head/receipt, checkpoint lineage

이는 행이 실제 운영 authority라는 뜻이 아니다. observer fixture, synthetic engine, local access scope와 같은 증거는
그 의미를 그대로 유지하며 allocation/fence 또는 물리 반환 권한으로 승격하지 않는다.

## 기존 원장·Credit 경로의 독립 재계산

별도 회계 테이블이나 해제기를 추가하지 않는다. 종료 usage interval은 제품의 기존 `month_segments`로 UTC 월 경계를
다시 나누고 ledger의 interval/segment key, end, event key, GPU/CPU/memory resource-time을 대조한다. published rate는
기존 `Rate`, `rate_digest`, `selected_rates`, `price_usage`, `rounded`로 다시 계산해 priced usage의 exact fraction,
rounding group, Charge/Grant posting과 hold finalized 합계를 대조한다. account/period별 grant, charge, held,
provisional, Unknown 합계를 읽어 balance digest를 만든다.

검사는 read-only라 행을 보정하지 않는다. legacy/중복/누락/수량·가격 불일치는 integrity blocker이며 timeout이나
임의 SQL로 reservation, Credit hold, invocation slot을 해제하지 않는다. open interval과 provisional charge,
Unknown 상태는 그대로 snapshot/restore한다.

## 실제 dump/restore와 복원 격리

시험은 source snapshot 뒤 pgserver의 실제 `pg_dump --format=custom`과 새 DB의
`pg_restore --no-owner --no-privileges`를 실행한다. 복원 DB에서 같은 snapshot을 재계산해 전체 table/sequence 지문,
원장·Credit·balance, graph, 위험 집합이 byte-exact하게 일치해야 한다. snapshot SHA와 내부 state SHA를 모두 pin하며
snapshot 또는 DB 한 행이라도 바뀌면 검증을 거부한다. observation raw, ledger, 외부 신원, checkpoint 이력의
append-only trigger도 복원 뒤 다시 확인한다.

복원된 access/invocation credential, 승인 lease, 미완료 command, unresolved slot, Unknown reservation/hold/execution은
제거·재사용하지 않고 blocker 목록으로 남긴다. 결과는 항상 다음을 선언한다.

- `restore_quarantined=true`, `database_read_only=true`
- `normal_process_start_allowed=false`
- `credential_issuance_allowed=false`, `execution_dispatch_allowed=false`
- `unknown_state_release_authorized=false`
- `cluster_contacted=false`, `host_changed=false`, `support_accepted=false`

따라서 동일 DB 검증 성공은 process 시작·자격 재발급·과거 Create/invoke 재전송 권한이 아니다. v0.104의 외부 artifact와
현재 cluster/epoch/revocation 대조, 운영 승인 receipt가 별도로 필요하다.

## 이번 증거와 남은 V2

합성 populated graph의 current-schema dump/restore, 불변 이력, 원장·Credit·balance 재계산, Unknown 보존과 CLI
비밀 비노출을 로컬에서 시험했다. 기존 보존 DB와 실제 cluster/host/service에는 접촉하지 않았다.

아직 구버전 backup을 schema057로 올리는 migration drill, 외부 journal/archive/key 복원, 현재 cluster의 owner
UID/epoch/allocation·철회 대조, restored credential의 실제 회전/폐기, systemd restore 전용 gate와 두 단계 운영 승인,
process 재개 후 중복 dispatch0 검증은 남는다. API404·Pod 종료·관측 누락만으로 반환 또는 재실행 차단을 확정하지 않는다.
