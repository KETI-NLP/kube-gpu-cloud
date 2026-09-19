# v0.62 — 호출 철회·결과 삭제·복원 계약

후속 v0.65: [독립 종료 증거 복구](invocation-recovery-contract.md)를 추가했다. withdrawal 자체는 계속 종료 증거가 아니며, 별도 receipt가 수용된 경우에만 `group_blocked_by_invocation=false`를 반영한다. 원래 Withheld/withdrawal/erasure는 유지한다. 아래는 당시 이력이다.

후속 v0.63: [backend 등록/회수·전용 호출 credential](serving-backends-contract.md)의 local 계약을 추가했다. 전용 토큰도 현재 caller의 철회/삭제 경로에 사용하며 잠금 대기 후 회수 여부를 재검사한다. 아래는 v0.62 구현 당시 기록이다.

2026-09-19, 기반 `2f3af72`. R-04c3b1은 [v0.61 호출](serving-invocations-contract.md)의 caller 소유 철회와 결과 보존 경계를 추가한다. backend 등록·실제 생성 취소·Unknown 해소는 이 구현에 포함되지 않는다. 기본 backend 비활성·공개 serving=false를 유지한다. 실제 GPU 추론은 [workstation1 건강/재등록 gate](workstation1-rebuild-handoff.md)를 먼저 충족해야 한다.

## API·Python·CLI

기준 경로는 `/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}`다. 아래 세 경로는 현재 local credential·project submit 권한과 원래 caller를 매번 검사한다. 관리자나 같은 프로젝트의 다른 사용자에게 결과 접근 우회 권한을 주지 않는다. 그룹 중지/기한 종료 후에도 현재 권한이 있는 원래 caller는 철회·삭제할 수 있다. 오류 응답을 포함하여 no-store를 적용한다.

| 메서드·접미 경로 | Python client | CLI `gpuctl serving` |
|---|---|---|
| GET `/disposition` | `serving_invocation_disposition(dep, request)` | `invocation-disposition DEP REQUEST` |
| POST `/withdraw` | `withdraw_serving_invocation(dep, request)` | `withdraw-invocation DEP REQUEST` |
| DELETE `/output` | `erase_serving_invocation_output(dep, request)` | `erase-invocation-output DEP REQUEST` |

변경 입력 body나 새로운 idempotency key는 없다. 대상 요청 UUID별 단일 불변 철회/삭제 기록이 있으므로 같은 동작을 반복해도 중복 audit·삭제가 발생하지 않는다. 원래 completion key/입력 hash는 계속 보존한다. 같은 key를 재요청해도 새로운 추론을 실행하지 않으며 다른 입력은 계속409다.

disposition은 `stored_state`, `withdrawn_at`, `response_erased_at`, `response_sha256`, `output_retained`, `output_deliverable`, `group_blocked_by_invocation`을 반환한다. `automatic_resend_allowed`, `engine_cancellation_verified`, `allocation_release_verified`는 모두 false다. 이 응답에는 생성 텍스트가 없다.

## 철회·삭제·보존 규칙

| 철회 시 DB 상태 | 처리 | 그룹의 새 호출 |
|---|---|---|
| Issued | 철회 기록과 Withheld/CallerWithdrawn을 같은 transaction으로 확정; 뒤늦은 성공 저장 금지 | 계속 차단 |
| Unknown 또는 Withheld | 원래 실행 결과를 바꾸지 않고 별도 철회 기록 추가 | 계속 차단 |
| Succeeded | 성공 사실을 유지하면서 이후 출력 전달 차단; withdraw만으로 DB 출력은 지우지 않음 | 이미 확정된 성공이므로 허용 |

기존 completion replay/GET은 철회된 요청을 `state=Withheld,response=null,reason=CallerWithdrawn`으로 표시한다. 결과 삭제 후에는 `reason=ResponseErased`다. 이것은 전달 상태이며 원래 실행 사실은 disposition의 `stored_state`로 조회한다. 전송 이력, key/digest, witness, 기한과 완료 시각을 변경하지 않는다.

DELETE `/output`은 먼저 철회하고, 성공 출력이 있으면 삭제 tombstone과 함께 DB response를 NULL로 바꾼다. 출력이 없거나 이미 삭제됐으면 안전하게 현재 disposition을 반환한다. 실행 중 DELETE도 즉시 철회를 확정해 미래 출력을 저장하지 못하게 하며, 존재하지 않았던 출력의 삭제 hash를 만들지 않는다.

보존 profile은 **`caller-managed-v1`**이다. 성공 출력은 원래 caller가 명시적으로 삭제할 때까지 DB에 보존하며 그룹 종료나 철회만으로 자동 삭제하지 않는다. 프롬프트 원문은 기존처럼 DB에 저장하지 않는다. 요청·철회·삭제 receipt는 불변 감사 이력으로 계속 남는다. TTL/운영 hold/자동 GC·독립 backup 삭제 정책은 후속이며 이 profile을 자동 만료가 구현된 것으로 표시하지 않는다.

삭제는 현재 DB의 논리적 제거다. PostgreSQL WAL/이전 backup/이미 전달된 HTTP 응답·CLI 출력의 물리적 완전 삭제를 보장하지 않는다. 삭제 전 backup으로 DB를 되돌리면 삭제 상태도 과거로 돌아갈 수 있으므로 독립 삭제 이력 대조 없이 운영 API를 다시 열면 안 된다. 이번 복원 수용은 **철회·삭제가 포함된 snapshot**에 한정한다. 구형 v0.61 API binary는 철회 필터가 없어 혼합 배포하지 않는다. 모든 API reader/writer를 정지하고 migration039와 지원 binary를 함께 적용해야 하며 downgrade는 미지원이다.

## 데이터·잠금·장애 복구

migration039는 이전001~038을 그대로 두고 withdrawal/erasure 테이블2개와 nullable `response_erased_at`을 추가한다. 기존 행은 출력·상태·witness를 보존하고 새 필드는 NULL이다. 삭제 receipt의 SHA256은 PostgreSQL이 저장된 `jsonb::text`의 UTF-8 bytes에서 계산한다. 원래 엔진 응답 bytes의 hash나 서명은 아니다. caller가 임의 hash를 제출하는 API는 없다.

DB guard는 caller 결합·이력 불변·요청 삭제 금지·terminal 결과 변경 금지를 유지한다. 유일한 출력 제거 예외는 같은 caller의 withdrawal과 일치하는 hash/timestamp를 가진 erasure가 있는 성공 행이다. 삭제 receipt 생성과 response 제거는 trigger로 원자 적용하며, 임의 NULL 처리·출력 복구·다른 상태/intent 변경은 거절한다. DB 관리자에 의한 trigger 비활성화까지 방어한다고 주장하지 않는다.

API는 기존 순서인 tenant Credit guard→deployment→invocation row 잠금을 사용한다. 성공 결과 확정도 같은 deployment 잠금을 사용하므로 먼저 commit한 철회가 후속 결과 저장을 차단한다. 엔진 I/O는 transaction 밖에서 진행한다. 철회는 이미 Issued된 엔진 호출을 중단시킨다는 보장이 없고, 철회 직전 시작된 HTTP 응답을 회수하지도 못한다. 이 이유로 Issued/Unknown/Withheld 슬롯과 quota/Credit·할당 증거를 임의 해제하지 않는다.

audit 저장 실패 시 철회·삭제·출력 제거가 모두 rollback한다. commit 후 응답 유실은 같은 UUID 재시도로 불변 기록을 읽는다. 프로세스 재시작·삭제 후 pg_dump/pg_restore에서도 같은 completion key는 철회/삭제 상태를 조회하며 backend를 재호출하지 않는다. 출력 삭제를 Unknown 해결·물리 GPU 반환·과금 종료로 사용하지 않는다.

## 검증·요구 추적

최종 수치는 [검증 JSON](../evidence/serving-invocation-disposition-2026-09-19.json)에 기록한다. [철회/삭제 경합 시험](../../tests/test_serving_invocation_disposition.py), [실제 dump/restore](../../tests/test_serving_invocation_restore.py), [CLI/HTTP](../../tests/test_serving_invocations_cli.py), [populated037/038 업그레이드](../../tests/test_serving_invocations_upgrade.py)를 사용한다. 임시 PostgreSQL·loopback HTTP/TLS와 모의 엔진 시험이며 GPU 엔진 수용이 아니다.

| 요구·티켓 | 검증 기준 | 남은 사항 |
|---|---|---|
| FR-02/03/05/26·UR-02 / R-04c3b1 | 본인 결과만 GET/철회/삭제, 현재 membership·disabled 반영, API/Python/CLI·no-store·불변 audit | OIDC·독립 invocation audience |
| FR-49/50/87 / R-04c3b1 | 실행 중 철회 이후 성공·오류·프로세스 종료에도 출력 차단, 성공 사실과 전달 상태 분리 | 실제 backend 등록/회수·생성 취소/독립 종료 |
| FR-07/14/15/16 | 기한 연장0, Credit·원장·예약·group 변경0, Unknown의 slot 유지 | 독립 반환/정산 근거 |
| NFR-01/03 | 동시 철회·삭제16요청 단일 receipt, 실패 rollback, upgrade·restore·중복 재실행0 | 운영 HA/부하·삭제 이력 독립 보관·자동 보존 정책 |

다음 R-04c3b2는 운영 backend 등록 상태/회수·전용 audience·신뢰 witness 결합이다. 실측 profile이 없는 등록을 활성화하지 않고 local 계약부터 구현한다. Unknown/Withheld 해소는 독립 중단/종료 증거를 가진 별도 복구 프로토콜로 수행해야 하며 reset API로 대체하지 않는다. 노드 복구 후 R-04b-GPU 실제 두 노드 수용과 연결한다.
