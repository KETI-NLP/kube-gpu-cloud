# 사용자 LWS 관측 source 연결과 내구 원문 현재성 — v0.94

## v0.829 후속: 일관된 관측 조회 / 클러스터 관리 배치와 독립

[검증](../evidence/observation-read-snapshot-2026-10-28.json). 목록·원문 export·assessment는 인증 첫 SELECT 전에 기존 `CreditManagement.read_snapshot()`의 REPEATABLE READ를 적용한다. source/link·session/head·그룹/graph를 같은 DB 스냅샷으로 읽어 원자 철회 전후를 혼합하지 않는다. 새 요청/새 service는 새 스냅샷이며 현재 인증 row-lock 경쟁은 기존 `Database.run`의 serialization retry 뒤 철회된 principal을 거절한다. 오래된 스냅샷을 실행/회계 권한으로 캐시하지 않는다.

공통 snapshot은 SQL READ ONLY가 아니다(기존 인증 FOR SHARE 필요). 이 조회는 UoW 기본 rollback을 유지하며 링크/Raw/head·원장/Credit·감사/멱등성 이력에 쓰지 않는다. 평가 wall clock과 물리 GPU 현재성까지 한 시각으로 증명하는 계약도 아니다. 실제 NRI/클러스터 호환성·allocation/fence/정산 수용은 별도다. Rancher의 특정 노드 배치/이동을 이 계약의 전제로 삼지 않는다. 아래 v0.94의 당시 설치/미수용 설명은 이력이며 최신 status를 우선한다.

## 최초 계약 이력

2026-09-21, 기반 `e3c6277`, schema054. P1-O1의 source 결정을 고정하고 P1-O2의 독립적인
로컬 구현을 완료한 계약이다. [기존 중앙 관측](observation-retention-contract.md),
[현재성/보존](observation-review-contract.md), [사용자 추론 정산](user-serving-metering.md)을
재사용한다. 이번 변경은 실제 host observer 설치나 allocation/release/fence 수용이 아니다.

## O1 source 결정

| source | 신원·wire·보존 | 주장할 수 있는 사실 | 주장할 수 없는 사실 | 이번 선택 |
| --- | --- | --- | --- | --- |
| NRI 0.11 projection | source ID/epoch/revision/key/build, cluster/node UID·boot; 서명된 session/sequence/hash chain; sanitised projection 최대32KiB | allowlist Pod/container의 Configure/Sync/Create/Start/Stop/Remove callback 또는 reconcile snapshot | GPU 예약 시작/끝, 단절 중 callback, 실행 성공, 모든 container generation, future launch fence, 물리 반환 | user LWS runtime 관측 source. `runtime_events`만 유지 |
| CRI node journal | node UID·boot/context와 제한 CRI 조회의 서명 원문 | 조회 시점의 runtime 상태·container identity 진단 | kubelet GPU allocation 경계, 누락 없는 이력, future launch 차단 | 보조 조사. 링크의 authority로 승격하지 않음 |
| PodResources | node/Pod/container/device의 현재 snapshot | 조회 시점 장치 매핑 | 시작/종료 시각, 단절 중 전이, 반환/fence | 보조 대조만 |
| kubelet device checkpoint | checkpoint checksum과 Pod UID/device 현재 매핑 | 보존 파일 시점의 UID/device 관계 | event 시각, runtime 종료, 미래 재사용 차단 | 보조 대조만 |
| boundary fixture/NRI fixture capability | 합성 allocation/fence/release event와 reducer | 순수 모델·실패 규칙 | 실제 클러스터 권한이나 물리 사실 | 시험 전용; live profile로 재사용 금지 |
| serving usage/release journal | group별 별도 owner/key의 누적 사용량·challenge/승인 | 계약을 통과한 중앙 정산 입력과 불변 승인 이력 | 서명자 선언 자체의 물리 진실 | 그대로 유지. observation 링크가 자동 발행하지 않음 |

따라서 v1 연결은 NRI projection을 **runtime observation**으로만 채택한다. `PROFILE_CAPS`의
`nri-observation-v2 = runtime_events`를 변경하지 않는다. CRI/PodResources/checkpoint를 조합해도
allocation authority, independent deadline, launch fence, physical release, accounting publish는 모두 false다.
청구 기준도 allocation 시간에서 container runtime 시간으로 바꾸지 않는다.

실제 설치는 [기존 설치 검토](allocation-source-install-review.md)의 S1이 여전히 NotReadyForApproval이다.
이번 변경은 image/manifest/RBAC/hostPath를 추가하지 않았고 NRI socket에 연결하지 않았다. 향후 canary는
exact multi-arch digest, `/run/nri/nri.sock`, 전용 spool/key, allowlist projection, 느린 callback/재접속 영향,
UID 조건부 rollback을 준비한 뒤 별도 영향 검토가 필요하다. 기존 Volcano/LWS 설치 승인은 이 host-level
변경의 승인으로 확대하지 않는다.

## O2 저장·API 계약

schema054는 `serving_observation_links`와 별도 철회 이력만 추가한다. 링크는 다음을 불변으로 고정한다.

- tenant/project/deployment/group/workload/attempt와 LWS UID, manifest/context hash.
- rank와 승인 node UID, 실제 Pod UID/container/sandbox/runtime handler, namespace.
- source ID/epoch/revision/profile/build/authority binding/capability와 cluster/node UID·boot.
- session/sequence, batch/envelope/registration hash, 연결 당시 contiguous head, projection assessment.

링크 생성은 현재 policy admin, deployment revision, user-lws Submitted group, 현재 source/session을 잠근 뒤
tenant/project, cluster/node/rank, 최신 전체 UID graph, 보존 projection의 Pod/container를 원자 대조한다.
한 rank·Pod·container의 활성 링크는 하나뿐이며 교체하려면 먼저 별도 철회 이력을 남긴다. 원본은 기존
`observation_batches` 또는 검증된 archive를 참조하며 schema054에 복제하지 않는다.

API/Python/CLI는 다음을 제공한다.

- `POST/GET /api/v1/serving-deployments/{id}/observation-links`
- `GET /api/v1/serving-deployments/{id}/observation-links/{link_id}`: sanitised projection·서명 envelope·receipt export
- `POST /api/v1/serving-deployments/{id}/observation-links/{link_id}:revoke`
- `GET /api/v1/serving-deployments/{id}/observation-assessment`: O3 진입 전 missing rank/capability/currentness 판정
- `gpuctl serving observation-link-create/list/evidence/revoke`
- `gpuctl serving observation-assessment`

private signing key와 source credential은 응답하지 않는다. NRI wire는 이미 args/env/labels/annotation/device
원문을 버린 allowlist projection이므로 `wire_preserved=false`를 유지한다. 이 자료를 전체 NRI RPC raw라고
표시하지 않는다.

## 저장, ACK, 재전송과 현재성

새 전송기를 만들지 않는다. 기존 `ObservationOutbox`가 SQLite FULL synchronous journal에 서명 envelope를
먼저 저장한 뒤 callback ACK를 허용한다. 중앙은 source credential·서명 domain·registration revision,
`(session, sequence)`, previous hash, 최대 크기를 검사해 raw/envelope/receipt/head를 한 PostgreSQL
transaction에 저장한다. 동일 bytes는 같은 receipt, 다른 bytes는 불변 Conflict다. HTTP ACK 유실은 receipt
조회 후 같은 envelope/hash를 재사용하며 callback이나 외부 효과를 다시 만들지 않는다. 중앙보다 오래된
로컬 snapshot, 중앙 receipt rollback/head divergence는 outbox를 quarantine한다.

링크 조회 때마다 source 철회/epoch·revision 교체, approver 권한, link 철회, group context/state, 전체 UID
graph와 session decision을 다시 계산한다. `RecentReceipt`만 현재 연결이다. Gap/Conflict/SyncIncomplete/
ClockUncertain/StaleReceipt, boot를 포함한 새 epoch, 세 번째 Pod는 권한을 복구하지 않는다. 늦은 자료는 기존
investigator `RetainedUntrusted` 경로로 보존할 수 있으나 현재 링크나 정산 적격으로 승격되지 않는다.

모든 response는 `accounting_eligible=false`, `execution_enabled=false`, `release_verified=false`다.
링크 transaction은 `usage_intervals`, ledger, Credit hold/posting, reservation/quota, serving usage/release에
쓰지 않는다. 기존 중앙 `Accounting.record`와 `CreditExecution.sync`는 P1-O3에서 적격 authority/fence가
검증된 자료에만 사용하며 두 번째 회계기를 만들지 않는다.

### P1-O3 안전 guard

후속으로 추가한 `user-serving-observation-bridge-v1` assessment는 현재 활성 rank link의 source/session/head와
Pod/container provenance를 읽고 rank 누락, 비현재 상태, allocation generation 및
`allocation_authority/launch_fence/independent_deadline/physical_release/accounting_publish` capability 누락을
reason code로 반환한다. NRI `runtime_events` 링크에는 항상 `state=Ineligible`, `usage_projection=null`,
`release_projection=null`, `accounting_eligible=false`, `release_verified=false`다. API/Python/CLI 조회는
read-only이며 기존 usage/release endpoint를 호출하거나 원장·Credit을 쓰지 않는다.

이 guard는 적격 source port나 live fence를 구현한 것이 아니므로 P1-O3 완료가 아니다. 향후 적격 원문을
받더라도 별도 validator가 정확한 allocation generation/resource/start/end와 challenge 이후 head 불변을
검증한 뒤 기존 serving metering 서비스로만 전달해야 한다. 현재 assessment의 false/null을 true/report로
바꾸는 것으로 O3를 구현하지 않는다.

## 검증 범위와 남은 gate

[통합 시험](../../tests/test_user_serving_observations.py)은 새 `/tmp` PostgreSQL에서 API/Python/실제 loopback
CLI, 동일 link20동시 replay, source revoke/epoch·boot 교체, stale/Gap, UID graph 교체, 승인자/링크 철회,
타 scope·미보존 Pod/container 거절, 생성/철회 audit 실패 rollback, runtime-only assessment의 null projection과
회계 테이블 불변을 검증한다. 기존 ingest/outbox 시험이 동일
sequence20회, ACK 유실·agent 재생성·로컬/중앙 rollback·oversize/redaction을 검증한다. schema053의
의미 있는 draft/OIDC/billing 자료가054 뒤 보존되는 업그레이드 시험도 포함한다.

이는 합성 NRI projection과 Kubernetes graph를 사용한 로컬 수용이다. 실제 callback0, cluster/host 변경0,
GPU 작업0이다. P1-O1과 O2의 로컬 gate는 닫지만 P1 전체는 열려 있다. 다음 P1-O3는 실제 authority와
독립 fence/release가 제공하는 원문만 기존 serving usage/release로 투영하고, 현재 NRI-only 링크에는
`Ineligible/Unknown`을 반환해야 한다. 그 뒤 별도 승인된 P1-V1/V2 실제 CPU/GPU 수용을 수행한다.
