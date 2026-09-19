# v0.65 — 독립 요청 종료 증거와 미확정 호출 복구

2026-09-19, 기반 `e089dc2`, R-04c3c의 중앙 계약·서명 검증 adapter·API/Python/CLI·DB 복구 경로를 구현했다. [호출](serving-invocations-contract.md), [철회/삭제](serving-invocation-disposition-contract.md), [backend 등록](serving-backends-contract.md), [수용 catalog](serving-catalog-contract.md)를 이어간다. **실제 엔진 취소/내구 조회/재실행 차단 provider는 없다.** 기본 `termination_verifier=None`이며 실제 GPU 복구는 활성화하지 않는다.

## 확인된 기능과 남은 신뢰 경계

저장소의 `CompletionBackend`는 witness/complete, `PinnedCompletionBackend`는 고정 `/v1/completions` POST만 제공한다. durable request lookup/cancel receipt/fence 메서드는 구현되지 않았다. 외부 엔진의 현재 버전이나 지원 여부를 추정하지 않는다. 클러스터에 접속하거나 취소/삭제 요청을 보내지 않았다.

복구에서 중요한 것은 **늦게 도착한 원래 요청도 실행되지 않는가**다. API timeout, caller withdrawal, HTTP cancel 성공, registry/token 회수, Pod Ready/404, 서명되지 않은 `done=true`만으로는 이 조건을 증명할 수 없다. `durable-request-fence-v1` 관측기는 다음을 실측 수용해야 한다.

1. 플랫폼 invocation UUID를 엔진 요청 신원으로 사용하고, 현재 generation이 전 rank에서 끝났거나 거절됐는지 독립적으로 확인한다.
2. 해당 요청 ID를 영구 거절하는 내구 fence/tombstone을 설치·관측한다. fence 이후의 지연 전송, 재시작, 재시도, credential 회전과 worker 복구에서도 원래 요청이 다시 실행되지 않아야 한다.
3. 전체 owner UID graph·원래 두 Pod·backend/credential epoch를 구분하고, 조회 불가/단절/일부 rank 불명확이면 종료 증거를 발행하지 않는다. HTTP 404만으로 `Rejected`라고 증언하지 않는다.
4. 독립 key로 scope와 순서가 결합된 보고서에 서명하며 원본과 fence 기록을 보존한다. 새 프로세스가 원래 request ID를 모르는 상태는 수용 실패다.

서명은 신뢰한 관측자의 증언이다. 중앙 검증기가 GPU 연산 종료나 tombstone의 실제 지속성을 직접 실측한 것은 아니다. 실제 provider·수용 자료가 없는 현재는 테스트에서만 폐기되는 서명 key와 합성 fence 엔진을 사용한다. signed JSON의 true 값이나 capability hash만으로 운영 provider를 등록하는 API/파일 loader는 제공하지 않는다.

## 권한·API·상태

경로는 `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/recovery`다.

| 동작 | 권한·동작 |
|---|---|
| GET | 현재 관리 credential의 tenant policy_admin 또는 현재 submit 권한을 가진 원래 caller; 전용 invocation token은 자기 요청만 조회 |
| POST | 현재 tenant policy_admin의 **관리 credential** + `Idempotency-Key`; 독립 서명 envelope를 검증·원자 수용 |
| 기본 비활성 | verifier 없음 또는 과거 요청의 backend binding 없음이면 신규 수용503; 임의 slot reset 없음 |

policy_admin인 사용자의 전용 `gpi_` token도 타인의 recovery 조회나 POST에는 사용할 수 없다. 다른 tenant/배포/요청은 현재 권한 경계를 적용한다. POST에서 기존 caller가 철회/disabled되어도 관리자는 독립 증거를 수용할 수 있다. 중지된 group/회수된 과거 backend의 종료 증거도 원래 binding으로 대조한다. 이 처리가 backend나 caller 권한을 재활성화하지는 않는다.

GET/POST 응답은 invocation/deployment/group/backend ID, 원래 stored_state, context SHA256, termination_verified, 해당 호출의 차단 여부와 공개 receipt 요약을 제공한다. prompt/output·서명 원문·private key는 노출하지 않는다. `automatic_resend_allowed=false`, `allocation_release_verified=false`를 유지하며 `Cache-Control: no-store`다. 기존 disposition의 `group_blocked_by_invocation`도 수용된 receipt를 반영한다. 기존 cancellation 필드는 실제 취소 API 실행을 증명하지 않아 false를 유지한다.

| 이전 기록 | 수용 가능성 | 수용 후 |
|---|---|---|
| Unknown | 유효한 원래 backend binding·종료/fence 증거 필요 | Unknown 기록 그대로, receipt 추가, 그 요청의 slot만 해제 |
| Withheld | 같은 독립 증거 필요; caller withdrawal 자체는 증거 아님 | Withheld/withdrawal/erasure 유지, receipt 추가, slot만 해제 |
| Issued·원래 deadline 경과 | 유효한 독립 증거가 먼저 필요 | 동일 transaction에서 Unknown/ResponseDeadlineElapsed 확정 후 receipt·slot 해제 |
| Issued·기한 전 |409; 실행 중 intent를 추측으로 정리하지 않음 | 변화 없음 |
| Succeeded |409; 복구 대상 아님 | 결과/삭제 기록 유지 |

같은 request key는 복구 후에도 원래 Unknown/Withheld를 반환하며 엔진으로 재전송하지 않는다. **새 key의 새 요청만** 현재 backend·caller 권한·그룹/기한·witness·slot 검사를 통과해 생성할 수 있다. backend 회수·그룹 중지·기한 만료라면 복구 후에도 새 생성은 거절한다. 수용 도중 돌아온 옛 응답은 원래 terminal 상태를 성공으로 바꾸거나 출력할 수 없다.

## 서명·데이터 모델

별도 domain `gpu-platform:invocation-termination:v1` 뒤 NUL과 evidence 패키지의 canonical JSON으로 Ed25519 서명을 검증한다. release/usage/acceptance 서명을 재사용하지 않는다. envelope는 body와 128자리 signature hex, 최대16KiB다. HTTP transport는 서명된 UUID·timestamp 문자열을 먼저 정규화하지 않고 그대로 전달한다. domain 모델은 알려지지 않은 필드, 비정규 UUID, naive timestamp, bool을 이용한 sequence, 숫자1을 이용한 true를 거절한다.

| body 필드 | 검증 |
|---|---|
| contract | `invocation-termination-v1` |
| source_id, epoch | 현재 독립 관측자 및 key/capability 세대 UUID |
| backend_id, invocation_id, group_id | 원래 내구 intent와 불변 backend binding |
| context_sha256 | invocation/tenant/deployment/group ID, request digest·UTC 정규화 created/deadline·원래 engine witness, backend ID·전체 descriptor를 canonical hash로 결합 |
| credential_epoch, pod_uids | 원래 backend의 credential 세대, 원래 witness의 서로 다른 두 Pod UID |
| sequence, previous_sha256 | backend/source/epoch별1부터 연속 증가, 직전 수용 body hash; 최초는0 hash |
| terminal_at, observed_at | created_at ≤ terminal_at ≤ observed_at ≤ DB현재시각, 관측 최근60초; 이전 관측 시각보다 역행 금지 |
| outcome | Completed/Cancelled/Rejected; 결과 내용이나 과금 판정이 아님 |
| fence_id | backend 안에서 다른 요청에 재사용 불가한 UUID |
| future_execution_fenced, no_active_generation | 명시 boolean true; 실제 수용된 관측기 책임 |

`TerminationAuthority`는 source/epoch/tenant/backend ID, 원래 backend descriptor SHA256, 공개키, capability=`durable-request-fence-v1`, 별도 capability 수용 digest, valid_until을 묶는다. `SignedTerminationVerifier(current)`의 `current()`는 **신뢰한 서버 composition이 제공하는 로컬·부작용 없는 provider**다. 현재 수용된 authority만 반환하고 철회/미확인이면 실패해야 한다. 사용자 key나 임의 JSON을 이 provider에 연결해서는 안 된다. 기본 서버에는 이 provider를 연결하지 않는다.

capability 수용 digest는 이미 독립적으로 수용된 provider를 지칭하는 metadata다. 이 adapter가 그 digest로 물리 capability를 실증했다고 주장하지 않는다. provider 수용·등록·외부 key/epoch 관리와 실환경 설치는 후속 gate다. verifier 호출은 DB transaction 안의 로컬 검증이며 원격 lookup/cancel/fence 작업은 이 API에서 수행하지 않는다.

현재 authority를 수용 전과 commit 직전에 다시 확인한다. 검증 중 철회/설정 변경·기한 경과면 receipt·slot·audit·멱등 기록을 rollback한다. 동일 source/epoch의 공개키나 capability metadata를 바꿔 chain을 이어갈 수 없고 새 epoch가 필요하다. source epoch별 sequence는 **중앙 수용 chain**이며 물리 노드 journal 순서의 자동 증명은 아니다. 누락된 앞선 증거·역순은409로 남기고 임의로 건너뛰지 않는다.

같은 envelope 재전송은 같은 receipt를 반환한다. 같은 key·다른 입력은409, 같은 invocation·다른 envelope도409다. 다른 key로 동일 증거를 재전송해도 audit/receipt/slot 해제는 한 번이다. 이미 수용한 과거 receipt의 조회·동일 재전송은 현재 관리 권한을 확인한 뒤 반환하며, 이후 source 철회로 그 과거 사실을 삭제하지 않는다.

## SQL·경합·복구

migration041은 `serving_invocation_terminations`와 `serving_invocation_slots` 두 테이블을 추가한다. 기존 invocation의 열·과거 outcome·request key는 변경하지 않는다. schema038의 unresolved partial unique index는 원래 outcome을 보존한 채 다음 요청을 허용할 수 없으므로 **group PK인 별도 slot**으로 대체한다. 먼저 invocation 테이블의 writer lock을 확보하고, 기존 Issued/Unknown/Withheld를 backfill한 뒤 index/trigger 교체까지 같은 migration transaction에서 commit한다.

invocation INSERT의 AFTER trigger가 slot을 원자 생성하며 group당1개 PK로 raw 동시 INSERT도 막는다. Succeeded 확정만 해당 slot을 삭제한다. Unknown/Withheld·단순 withdrawal은 slot을 유지한다. 별도 signed termination receipt INSERT가 원래 요청의 slot을 해제한다. unresolved slot의 수동 삭제/변경, receipt UPDATE/DELETE, 원래 terminal outcome 변경을 guard가 거절한다.

receipt는 invocation PK, backend/source/epoch/sequence unique, backend/fence ID unique다. 서명 envelope·authority snapshot·body/envelope digest·수용자·시각을 불변 보존한다. DB는 tenant/admin·원래 backend binding·대상 상태·현재 slot·source/epoch·연속 sequence/hash·시각을 검사한다. **Ed25519와 capability 검증은 application trust boundary**이며 DB guard가 DB owner의 악의적 위조나 superuser를 차단한다고 주장하지 않는다.

잠금 순서는 기존 tenant exclusive → Credit guard → deployment → invocation이며 source chain의 backend row도 DB guard에서 잠근다. 모든 사용자 API 쓰기는 기존 잠금과 함께 동작한다. 외부 엔진 I/O는 잠금 밖이고 이 recovery API는 외부 I/O를 하지 않는다. 동시 동일 수용은 하나의 receipt/audit로 합쳐지며 audit 실패 시 slot 해제도 rollback한다.

schema037/038/039/040 업그레이드,040의 Issued/Unknown/Withheld backfill, 실제 pg_dump/pg_restore 전후의 차단/receipt/멱등 조회를 검증한다. 지원 binary와 migration041을 함께 배포하며 구형 API와 혼합 운영하지 않는다. 이번에는 새 임시 DB에서만 시험했고 보존 DB23개는 시작/migrate하지 않았다.

**과거 backup으로 rollback하면 새 receipt·sequence·원래 intent가 사라질 수 있다.** 복구된 서버의 호출을 중지한 상태로 외부 source journal·최신 epoch·fence/tombstone·등록 이력을 대조해야 한다. 이번 restore 시험은 백업에 포함된 상태의 보존을 검증하며 외부 rollback 탐지/복원 orchestration 수용을 대신하지 않는다. source key 회수나 DB restore로 fence 보존기간을 줄이지 않는다.

## Python·CLI·검증 기준

```python
state = user.serving_invocation_recovery(deployment_id, invocation_id)
receipt = operator.recover_serving_invocation(deployment_id, invocation_id, signed_envelope, "receipt-001")
```

```bash
gpuctl serving invocation-recovery DEP INVOCATION
gpuctl serving recover-invocation DEP INVOCATION signed-termination.json --key receipt-001
```

CLI는16KiB를 넘는 증거나 잘못된 JSON을 API 전송 전에 거절하고 파일 내용을 오류에 출력하지 않는다. private observer key를 받거나 서명을 대신 만들지 않는다. 운영 예시는 provider가 독립 수용된 뒤의 계약이며 현재 기본 서버의 신규 수용은503이다.

| 요구 | 구현/수용 기준 | 남은 검증 |
|---|---|---|
| FR-02/03/05/26·UR-02 | admin 관리 credential만 POST, caller scope GET, admin의 전용 token도 타인 조회 불가, API/Python/실제 CLI | 운영 OIDC·source 등록/철회 운영 |
| FR-49/50/87 | 원래 request/backend/Pod/epoch 결합, 다른 signature domain·위조·stale·재사용 fence 거절, late sender/response 시험 | 실제 durable lookup/cancel/fence engine·전체 rank 관측 |
| FR-07/14/15/16 | 요청 slot만 해제, 원래 outcome/같은 key 보존, quota/Credit/ledger/reservation/group 불변 | GPU allocation 반환·독립 deadline/fencing·정산 |
| NFR-01/03 | 동시 수용/감사 rollback/commit 전 source 변경, SQL guard, populated upgrade·dump/restore·sequence chain | 외부 journal rollback 대조·HA·부하 |

[수용/권한 시험](../../tests/test_invocation_recovery.py), [지연 전송·복원·CLI 시험](../../tests/test_invocation_recovery_boundaries.py), [업그레이드 시험](../../tests/test_serving_invocations_upgrade.py), [최종 검증 JSON](../evidence/invocation-recovery-2026-09-19.json)을 따른다. 증거 자체는 합성 fixture이며 실제 GPU 수용 건수0이다.

다음 큰 작업은 R-04c3b4 독립 live witness 및 request fence capability의 운영 수용 경로다. 아직 확인되지 않은 엔진 capability를 설정 boolean으로 활성화하지 않는다. 실제 클러스터 작업은 [workstation1 건강·새 UID gate](workstation1-rebuild-handoff.md) 이후 재개한다. allocation 반환/서명 정산 경로와 이번 요청별 복구는 별도로 수용한다.
