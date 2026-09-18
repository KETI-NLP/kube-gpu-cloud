# v0.6 로컬 agent 등록·명령·관측 계약

2026-09-17. T-07의 로컬 통신/내구 프로토콜 구현이다. agent는 독립 Python 프로세스, 중앙은 PostgreSQL, agent journal은 owner-only SQLite WAL/FULL이다. 실제 Kubernetes backend/CRD/CPU Job·GPU는 실행하지 않으며 runtime=local-simulated만 지원한다.


후속 v0.7의 [CPU Job 계약](cpu-job-contract.md)은 별도 runtime `kubernetes-cpu-experimental`, outcome/CPU0 관측과 backend 식별을 추가한다. 아래 local-simulated 계약을 실제 Kubernetes 효과의 원자성으로 확대 해석하지 않는다. 기존 v0.6 spool의 outcome 없는 관측도 원래 hash로 재전송한다.

## 신원과 배치 고정

agent init은 256-bit token과 agent/source UUID를 로컬 파일에 생성한다. tenant policy_admin이 project/cluster_uid/namespace/source_id와 token SHA-256 digest를 등록한다. 등록 API/감사/조회 응답은 raw token을 저장·출력하지 않는다. 하나의 project에 agent 하나, cluster_uid/namespace 쌍에 writer 하나다. cluster_uid는 이 단계에서 등록자가 제시한 식별값이며 원격 소유권 검증을 대신하지 않는다. 운영 mTLS/TokenReview/OIDC agent 등록은 후속 gate다.

등록 이후 생성된 attempt만 agent에 고정된다. 이전 attempt는 기존 내장 fake runtime에 남는다. agent 비활성 시 신규 제출을 거절하고 기존 작업을 다른 runtime으로 자동 이전하지 않는다. 등록/변경은 tenant guard 아래 reason/If-Match/멱등키/감사를 따른다. 비활성은 실제 실행 종료가 아니며 반환 불확실 시 quota를 유지한다. 이번 단계에서는 source 재설정·token 회전·writer 교체 API를 제공하지 않는다.

## 전달과 증거

중앙 outbox의 command_id를 동일하게 사용하여 agent_commands를 immutable 저장한다. schema_version=1, agent/cluster/workload/attempt/epoch/generation/action/payload/hash를 대조한다. Prepare/Authorize/Stop을 지원하며 단일 attempt epoch=1, grant revision=1 범위다. Stop은 먼저 저장되면 늦은 Prepare/Authorize를 영구 fencing한다. prepare/stop 논리 효과 key와 Authorize grant revision key를 보존한다.

worker의 명령 대기는 실패 재시도와 다르다. observation이 없으면 Ready로 짧게 defer하고 retries를 소비하지 않는다. HTTP poll은 Applied ACK가 아니다. 중앙 outbox가 Done이 될 때까지 같은 command를 재전송하고 Stop을 먼저 전달한다. 관측 수신 ACK만으로 전달을 중지하지 않는다. agent는 명령 효과/관측을 같은 journal transaction에 commit한 뒤 전송한다. 중앙은 등록 source_id와 seq/payload hash, command 소유권을 검증하고 PostgreSQL에 저장한 뒤 연속 ACK를 반환한다. ACK는 관측 내구 저장 의미이며 workload 적용/정산 완료를 뜻하지 않는다. 구멍 너머 seq는 runtime snapshot으로 사용하지 않는다. 동일 seq 다른 payload는 Conflict, 너무 큰 gap은 거절한다.

agent는 ACK된 spool만 제거하며 command hash/Stop tombstone/execution 상태는 보존한다. source_id와 단조 seq는 process 재시작에도 유지한다. journal 분실 시 같은 신원을 새 journal로 재생성하지 않는다. 명시적인 별도 init/재등록·조사 절차가 필요하다. 로컬 파일 lock은 단일 writer만 허용한다. 논리 spool byte 상한 초과는 신규 외부 전송 의도를 기록하지 못하면 해당 transaction을 rollback한다. 이 상한은 논리 spool 크기이며 WAL/명령 이력/DB 전체 크기 제한이 아니다. 가득 차면 모의 deadline 관측 transaction도 rollback되어 독립 종료를 보장하지 않는다. 실제 agent CSI/PVC 내구성과 긴급 종료용 용량 reserve는 별도 검증 대상이다.

관측 result의 interval은 전체 snapshot이다. 최신 연속 ACK 범위의 command 결과를 기존 중앙 worker/회계 경로로 적용한다. generation/lease CAS와 예약 범위 검사, 반환 proof 검증을 재사용한다. 마지막 관측 수신이 30초보다 오래되면 Unknown을 유지한다. agent loop는 모의 deadline과 실제 polling 지연의 overrun을 기록하지만 agent 전체 중단 중 독립 종료 보장은 없다.

## 보안·지원 범위

로컬 agent HTTP client는 loopback HTTP만 지원하고 proxy/redirect를 사용하지 않는다. credentials는 파일로만 받는다. URL/토큰을 오류 로그에 출력하지 않는다. 중앙 사용자 token으로 agent endpoint를 호출하거나 다른 agent의 command를 보고할 수 없다. 사용자 HTTP body는 grant/사용량 증거를 직접 만들 수 없다. 운영 profile은 시작 거절한다.

snapshot refresh는 active execution을 순환 cursor로 최대 50개씩 선택한 전체 상태 재보고이며 Kubernetes watch/relist 지원을 의미하지 않는다. 자연 완료/checkpoint/resume·API/DB restore dispatch epoch·멀티 replica·원격 agent TLS/운영 신원은 후속이다. 실제 CPU 통합은 지정 context의 식별·namespace/RBAC·image/보관·종료 조건을 별도로 확인하고 진행한다.


## API·데이터와 경계

| API | 인가·결과 |
|---|---|
| POST `/api/v1/agents` | tenant policy_admin, Idempotency-Key/reason, 201 AgentView; 한 project의 중복 binding은 409 |
| GET `/api/v1/agents/{id}` | 같은 tenant policy_admin만; token/hash 제외, revision/연속 ack_seq/last_seen_at |
| PATCH `/api/v1/agents/{id}` | policy_admin, If-Match/Idempotency-Key/reason, disabled 변경과 감사 원자 기록 |
| GET `/api/v1/agents/{id}/commands` | 해당 agent credential, 최대 50건, 명령 body/hash와 source_id/ack_seq |
| POST `/api/v1/agents/{id}/observations` | 해당 agent credential, version/source/seq/command_id/result, 저장 seq와 연속 ACK 반환 |

명령의 workload/attempt/epoch/generation/action/payload는 중앙 outbox에서 생성한다. wire DTO는 [OpenAPI](../../api/openapi.json), local simulator 계약은 [journal](../../packages/agent/src/gpu_platform_agent/journal.py), application과 repository port는 서버의 별도 agents module로 분리한다. production verifier나 Kubernetes library를 client/CLI/SDK 의존성에 넣지 않는다.

migration 004는 agents, immutable agent_commands, append-only agent_observations와 attempt의 고정 agent_id를 추가한다. attempt/project/agent 및 observation/command/agent 복합 FK로 교차 소유 관계를 거절한다. 기존 001~003과 populated legacy upgrade를 보존한다. agent journal은 metadata(source/head/ack/binding/cursor), command hashes/effect key, execution snapshot/Stop fence, 미ACK spool로 나뉜다.

관측은 신뢰된 로컬 simulator가 보고한 증거다. 등록자가 주는 cluster_uid와 `evidence=local-simulated` 문자열은 실제 원격 실행/물리 반환의 증명이 아니다. 서버가 grant 범위/interval/lease/generation을 검사해도 악성 실행 agent의 진위를 검증한 것은 아니다. 실제 CPU adapter의 별도 gate는 [CPU 통합 준비](cpu-integration-preparation.md)를 따른다.


## v0.33 개발용 TLS 연결

agent `run --url https://127.0.0.1:PORT --ca-file /absolute/path/to/gateway-ca.pem`은 명시 CA 검증을 요구한다. 기존 HTTP loopback도 유지하지만 HTTP에 CA를 지정하거나 HTTPS에서 CA를 생략하면 시작 설정 오류다. 환경 proxy/redirect를 사용하지 않는다. [실제 접근 수용 계약](gateway-live-contract.md)에 새 중앙 inventory·CPU 실행·Credit·게이트웨이 여정을 기록한다. 이 변경은 원격 agent/mTLS/운영 인증서 회전 지원을 의미하지 않는다.
