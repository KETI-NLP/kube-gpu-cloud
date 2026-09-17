# v0.9 관측 오류 격리·미확정 사용량 조사 계약

2026-09-17 / T-08d-1·T-08d-2 첫 구현. [v0.8 실제 실패](cpu-cluster-validation.md)를 근거로 한다. [Credit 설계](credit-budget.md)의 Unknown 예산 보존과 연결한다.

## 경계와 상태

잘못된 수량·시각·중복 allocation·서로 다른 동일 UID·예약 범위 초과·반환 뒤 새 allocation은 해당 attempt의 관측 오류다. application은 회계 transaction 전체를 먼저 rollback하고 별도 UoW로 workload→quota bucket→reservation→investigation→outbox 순서의 잠금 아래 Unknown·조사 사건·감사를 저장한다. worker가 소유한 lease가 이미 넘어갔으면 늦은 worker는 사건/상태를 쓰지 않는다. DB 장애/프로그래밍 오류를 모두 성공 처리하는 포괄 catch를 추가하지 않는다.

agent snapshot의 schema decode 실패는 명시적 InvalidRuntimeObservation으로 변환한다. 수신 DTO 자체가 잘못된 요청은 기존 API에서 거절한다. semantic 시각/수량 불일치는 worker 격리 대상으로 남기며 agent ACK·내구 observation 원본을 삭제하지 않는다. 오류 메시지/credential/raw payload는 조사 기록에 복사하지 않고 고정 error code와 가능한 경우 result digest만 기록한다.

조사는 attempt당 한 개다. `Open → Recovered`는 정상 runtime의 전체 반환 증거를 기존 accounting 검증에 통과시켜 예약을 반환하는 transaction에서만 일어난다. 다시 오류가 생기면 같은 사건을 재개할 수 있다. 동일한 Open/error_code 반복은 새 event/audit를 만들지 않는다. 잘못된 snapshot이 전체 worker를 종료시키지 않으며 다른 프로젝트의 명령은 계속 처리한다. 같은 attempt의 Stop·재관측·기존 내구 재시도는 유지한다. 새로운 allocation/재배치를 허용하는 격리 해제 API를 만들지 않는다.

`Recovered`는 이번 runtime 증거 검증으로 자원·기존 사용 구간을 정리했다는 뜻이다. 운영자 note나 단순404/빈 Pod 목록/namespace 삭제로 이 상태가 되지 않는다. 관측이 다시 Running으로 유효해져도 release proof가 없으면 사건은 Open 이력으로 유지한다.

## 데이터·권한·API

006 migration은 `investigations`(attempt 유일키,tenant/project/workload/attempt 복합 FK,state,error_code,revision,opened_at,updated_at)와 append-only `investigation_events`(case+revision 유일키,kind,actor,error_code,reason,evidence_ref/evidence_sha256,result_digest)를 추가한다. 사건 요약은 projection이며 각 변경을 event로 기록한다. 기존 Unknown/ReleaseUnknown 중 미반환 attempt를 LegacyReleaseUnknown 사건으로 backfill하고 예약/interval/원장을 수정하지 않는다.

project member는 자기 프로젝트의 사건·이력 조회가 가능하다. local policy_admin은 tenant 범위의 사건 개설/검토 기록을 할 수 있다. 운영 profile에서는 investigation.review를 독립 권한으로 분리할 후속 gate를 유지한다. API 권한은 idempotency cache 반환 전에도 다시 확인한다. operator review에 If-Match,Idempotency-Key,reason을 요구하며 임의 release/end time/금액 입력은 거절한다.

| 경로(`/api/v1`) | 의미 |
|---|---|
| GET /investigations?project_id=… | 프로젝트 사건 목록, limit≤200/after_id |
| GET /workloads/{id}/investigation | 현재 attempt 사건과 revision/ETag |
| POST /workloads/{id}/investigation | Unknown 작업의 명시적 조사 개설, reason/key; 원장·자원 변화 없음 |
| GET /workloads/{id}/investigation/events | after_revision/limit≤200 이력 페이지, 현재 권한 재검사 |
| POST /workloads/{id}/investigation/reviews | RecordEvidence 또는 EvidenceUnavailable, reason·선택 근거 reference/SHA-256. 사건 revision 증가·감사·멱등 응답 원자 기록 |

reference는 외부 자료의 식별자이며 서버가 URL/파일을 읽거나 업로드하지 않는다. RecordEvidence는 reference와 SHA-256 둘 다 요구한다. EvidenceUnavailable에는 누락 사유만 저장할 수 있다. hash/reference 등록은 자료의 진위·물리 종료를 인증한 것이 아니다. review는 종료 시각을 추정하거나 원장을 상쇄하지 않는다. project를 바꾼 pagination도 권한을 검사하며 event 순번은 사건 revision에 결합한다.

SDK/CLI는 동일 API만 호출한다. `investigation list/show/open/events/review`를 제공하고 작업 diagnostics에 사건 요약을 추가한다. CPU diagnostics의 execution_mode를 실제 workload 값으로 표시한다.

## 정정의 다음 경계

이번 구현은 미확정 자료를 내구 사건으로 만들고 근거·판단을 남기는 조사 경로다. **운영자 강제 자원 반환·종료 시각 입력·사용량/Credit 금액 정정은 미구현**이다. 자동 runtime 반환과 관리자의 회계 조정을 분리하지 않은 채 하나의 resolve 버튼으로 만들지 않는다.

후속 correction은 (1) independently verified resource-release attestation, (2) 누락 사용량의 증거 기반 correction 또는 명시적인 disputed/unbillable disposition, (3) requester/approver·사유·참조 원본·append-only reversal/adjustment·현재 budget 영향의 검증을 분리한다. 근거가 없는 end time은 추가할 수 없다. Credit 취소/환급이 GPU/CPU 물리 반환을 의미하지 않으며 그 반대도 같다. v0.8의 실제 Unknown 예약은 이번 단계에서도 남긴다.

## 검증

시각 역전/미래 종료·수량 오류·중복/다른 UID 증거·예약 초과의 부분 원장 insert까지 rollback, worker 계속 실행·다른 project 처리, stale lease 쓰기 차단, 유효한 후속 증거의 한 번 정산/회복, 동일 오류 event 폭증 방지, 외부 runtime decode 오류를 검사한다. API는 타 project/tenant404, 일반 사용자 쓰기403, 멱등 재전송·내용 충돌·stale revision·권한 철회·append-only/FK·감사 실패 rollback을 검사한다. 기존 v0.8 DB upgrade 시 Unknown 예약과 기존 ledger/credential checksum을 보존한다.

## 이번 검증·다음 경계

100 tests와 실제 v0.8 실패 DB의006 upgrade/API·CLI 검토 기록을 통과했다. [upgrade 결과](../evidence/investigations-upgrade-2026-09-17.json)의 사건은 Open/revision2이고 원장·예약·credential이 유지된다. 이번 cluster 호출/CPU·GPU 실행은 없다. 정상 완료/취소 시 자동 Recovered, 수동 증거 등록, Unknown 보존이 첫 구현이며 독립 물리 종료 attestations·금액 정정 승인·Credit 집행은 아직 없다.

목록은 id/revision 기반 bounded live pagination이며 일관된 과거 snapshot export가 아니다. 자동 사건의 actor_id는 기존 worker/audit 규칙처럼 workload 제출자를 참조하고 kind/error_code로 자동 처리를 구분한다. 이는 사용자가 직접 개설했다는 서명이 아니다. 동일 Open/error_code 반복은 이력을 새로 쓰지 않으므로 result_digest는 해당 상태 변경에서 확보한 증거만 가리킨다. agent 원본 observation 보존 규칙은 유지된다.

새로 받은 관측이 이미 검증·반환된 예약과 충돌하면 조사만 열고 그 예약을 임의 재개하지 않는다. 운영적인 pool 격리·독립 노드 확인은 후속 대응 기능이다. 외부 시스템의 절대 clock 오차 범위 검증과 운영 독립 종료/과금 상한은 별도 gate로 남는다.
