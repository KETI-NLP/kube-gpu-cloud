# v0.186 P1-O3 authority→기존 정산 bridge receipt

2026-09-23 KST. [현재 상태](status.md),
[검증 기록](../evidence/serving-o3-settlement-bridge-2026-09-23.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 경계

`gpu-platform-serving-settlement-bridge`는 회계 write API가 아니다. v0.185 authority relay receipt와
schema061 중앙 DB의 exact user LWS group/attempt/settlement를 한 `run_id`로 묶고, 이미 끝난 기존
`ServingMeteringService.report/validate_release/settle` 결과만 `SERIALIZABLE READ ONLY` snapshot에서
재검증한다. usage report, settlement decision, reservation/Credit release, source 상태를 새로 만들거나
수정하지 않는다.

입력 spec은 tenant/project/group/attempt/settlement UUID와 owner-private authority receipt 경로·SHA-256을
고정한다. authority receipt의 공용 strict validator는 evidence package에 두고 agent의 재시작 reader와
server bridge가 같은 계약을 사용한다. DB credential, 입력 경로, raw envelope, token은 결과에 기록하지
않는다.

## exact 연결과 현재성

최종 release candidate의 provenance는 직전 usage candidate의 runtime 2개·allocation 2개와 독립
launch-fence/deadline/physical-release 6개를 포함해야 한다. bridge는 그중 authority 8개가 receipt의
source ID/epoch/revision/registration digest/session/head와 정확히 일치하는지 확인한다. 각 중앙 source는
현재 tenant/project custody, cluster/authority binding/node scope, 비철회 상태이며 session은 Conflict/Gap
없이 receipt head와 같아야 한다.

runtime source/link/head는 기존 `ServingObservations.release_candidate_sources_current` 검사를 read-only
snapshot 모드로 재사용한다. usage/release publisher, requester, decider도 현재 비활성화되지 않았고 두
reviewer는 현재 policy admin이어야 하며 기존 역할 분리가 유지돼야 한다. 이 currentness는 receipt의
`database_snapshot_at` 시점에 대한 주장이지 이후 철회되지 않는다는 보장은 아니다.

group은 `Settled`, attempt는 `Finished/Healthy/ReleaseVerified`, reservation과 Credit hold는 `Released`여야
한다. 해당 attempt의 닫힌 usage interval을 기존 `month_segments`로 다시 분할해 기존 ledger와 exact
대조하고, Charge 합계와 hold finalized 금액도 비교한다. 기존 restore audit의 전체 ledger/Credit
reconciliation도 같은 snapshot에서 재사용한다. report/challenge/attest/decide 감사 행이 모두 있어야
한다.

## 실패·재시작·receipt

- authority receipt hash/run/source/session/head가 다르거나 source/reviewer가 철회되면 출력 전 실패한다.
- candidate hash/provenance, settlement 상태, reservation/Credit, ledger 또는 audit가 불일치하면 실패한다.
- DB transaction은 read-only이며 정상 실행 전후 ledger/Credit 행이 동일함을 시험한다.
- 출력은 owner-private directory 아래 O_EXCL, mode 0600, file/parent fsync로 기록한다. 같은 이름의 동시
  writer는 한 명만 성공한다.
- 다른 출력 이름으로 재시작하면 current snapshot을 다시 읽고 candidate/authority/ledger digest가 같은지
  재확인한다. snapshot 시간과 receipt SHA-256은 실행마다 달라질 수 있다.

## 수용 상태와 다음 gate

새 로컬 fixture는 실제 PostgreSQL/API와 내구 allocation/release source, 두 rank NRI link, 기존
usage→challenge→attest→decide→ledger/Credit 경로를 끝까지 실행한다. 하지만 source·LWS·GPU는 합성/local
fixture다. receipt의 `user_lws_execution_verified`, `physical_gpu_release_claimed`, `p1_o3_live_accepted`,
`p1_v1_live_accepted`는 모두 false다.

다음 gate는 별도 기능 추가가 아니라 전용 격리 namespace/node와 좁은 host/source 권한, schema061
managed DB/API/CA·credential이 갖춰진 target에서 real authority relay receipt와 동일 run의 user LWS를
실행하고 이 bridge receipt를 얻는 것이다. 정상·rank 장애·worker 재시작·관측 응답 유실마다 실제
원문/head/ACK, 전체 반환/fence, 기존 ledger/Credit 결과를 독립 대조해야 P1-O3 live/P1-V1을 수용할 수
있다.
