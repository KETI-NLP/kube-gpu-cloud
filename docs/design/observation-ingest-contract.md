# M-04 관측 projection·원본·중앙 ACK 계약

v0.59 후속: [C-OBS-03a 구현 계약](observation-review-contract.md)에 현재 receipt 최근성/Gap, 중앙 Pod/rank 연결, RetainedUntrusted와 보존/hold를 구현했다. 실제 node freshness·v2 allocation generation·authority raw·물리 GC는 별도 후속이다.

2026-09-19 v0.58 갱신: C-OBS-01/02의 실제 route·저장·내구 outbox와 제한은 [구현 계약](observation-retention-contract.md)을 따른다. 아래 v0.49의 “미구현/제안”은 당시 이력이다. Duplicate는 원래 receipt의 재반환으로 표현하며 RetainedUntrusted·authority raw·freshness/v2 binding·GC는 C-OBS-03 이후다.

2026-09-18 / v0.49. **설계 고정 단계다. 아래 서버 route·테이블·서명 전송·내구 collector는 미구현이다.** [NRI transport](nri-observer-protocol-contract.md)는 개발용 sink port와 sanitised projection을 제공한다. [v2 모델](allocation-lifecycle-v2-contract.md) 및 기존 v1 wire는 유지한다.

## 데이터·출처

| 객체 | 계약 |
|---|---|
| ObservationSource | 기존 SourceRegistration의 source_id/epoch/revision·node UID/boot·key·빌드/profile·capability 상한. 현재 등록과 보존 등록을 별도로 조회 |
| ObservationSession | source epoch 아래 UUID, connection/reconnect 이유, 완료 sync head, 승인 allowlist revision, 마지막 durable batch sequence/head, Gap/Closed 상태 |
| ProjectionBatch | canonical sanitised 본문 bytes·hash, session_id/batch_sequence/previous_hash/rpc_stream, kind/origin·보존된 UID/컨테이너 필드, projection profile/version; 원본 wire 없음 표시 |
| SourceEnvelope | `gpu-platform:observation-projection:v1\0` 전용 Ed25519 signature domain, source 등록 digest/revision, session 및 batch hash. projection을 실제 allocation 증거 domain으로 재서명하지 않음 |
| RetainedAuthorityRaw | authority가 실제 보존한 원본은 별도 kind/profile/content hash로 저장. hash만으로 원문 보존을 주장하지 않음 |
| ObservationReceipt | source/epoch/session/sequence/head/body hash·수용 당시 registration revision·decision(Accepted/Duplicate/RetainedUntrusted/Conflict/Gap)·receipt ID |
| CurrentDecision | 현재 등록/철회/boot·freshness·head 및 조사 상태를 다시 계산. 과거 ACK를 재사용한 실행 승인 금지 |

NRI batch sequence는 raw callback sequence가 아니다. 하나의 sync는 여러 chunk를 합친다. Configure/필터된 빈 callback도 projection batch에 나타날 수 있다. 중앙은 이를 container별 v2 sequence로 그대로 복사하지 않는다. 승인된 group/attempt/rank↔Pod UID/container name↔node/boot↔allocation identity를 대조한 뒤 binding별 순서를 투영한다. allocation generation이나 재시작 generation을 관측 횟수에서 만들어내지 않는다. sync에서 처음 본 실행은 RecoveredUnproven이며 누락 callback을 복원하지 않는다.

## 제안 API·저장 transaction

외부 사용자 API와 다른 source 전용 신원을 사용한다. 다음 route는 계약 이름이며 기존 OpenAPI에 추가하지 않았다.

| 제안 route | 권한·결과 |
|---|---|
| `POST /internal/v1/observation-batches` | 등록된 observation source + 정확한 node/scope, envelope/raw body 수용 및 receipt 반환 |
| `GET /internal/v1/observation-sessions/{id}/receipts/{sequence}` | 동일 source 또는 조사 권한 관리자, 응답 유실 결과 조회 |
| `GET /api/v1/observation-sessions/{id}` | project/scope 조회 권한 검사 후 sanitised 상태·Gap·receipt 요약, 다른 tenant cursor/원문 접근 금지 |

제안 Python client는 source 전용 `ObservationSourceClient.append_batch/get_receipt`, 사용자 전용 `ObservationClient.get_session`으로 분리한다. 제안 CLI는 `gpuctl observation session show SESSION_ID` 및 조사 권한의 receipt 조회다. source 업로드는 agent outbox가 담당하며 사용자 CLI에 관측/반환 증거 생성이나 capability 상향 기능을 넣지 않는다. client/CLI도 아직 미구현이다.

원본 body를 signature와 hash로 대조한 뒤 source/session head row를 잠근다. `(source_id,epoch,session_id,sequence)` UNIQUE를 둔다. 동일 key/hash/body면 기존 receipt를 그대로 반환하고 head를 재전진시키지 않는다. 같은 key에 다른 body는 불변 Conflict로 격리한다. 역순은 missing range/Gap으로 보관하며 앞 구간이 충족되기 전 current head를 승인하지 않는다. raw bytes·서명 근거·receipt·head/등록 revision 대조는 한 DB transaction이다. raw 없는 hash는 Accepted가 아니다. commit 응답 유실은 receipt 조회로 해결하며 새로운 callback/효과를 재발행하지 않는다.

수신한 원본의 보관 가능성과 현재 실행 적격성을 나눈다. 철회/새 boot의 늦은 유효 envelope는 인증된 조사 경로에서 RetainedUntrusted로 보관할 수 있으나 현 source 등록/배치 승인을 복구하지 않는다. 권한 철회 후 이전 node credential로 임의 업로드를 계속 허용하지 않으며 독립 조사 주체의 수집 경로가 필요하다. ACK 어떤 종류도 사용량·quota/Credit 원장을 갱신하지 않는다.

## 로컬 내구 저장·복구·GC

collector가 성공을 응답하기 전 projection intent/raw/hash를 내구 저장해야 한다. NRI 성공 ACK는 로컬 관측 보존만 의미한다. local append 결과가 불명확하면 동일 event_id/hash에 대한 lookup으로 조사하며 같은 sequence에 다른 Gap을 append하지 않는다. provider absence/reconnect는 새 session과 gap을 남기며 이전 미확정 구간을 닫지 않는다.

중앙 ACK head보다 오래된 local snapshot 복원은 rollback 충돌이다. 로컬 tail이 중앙보다 길면 동일 body를 재전송한다. 중앙이 raw를 가진 중복은 receipt 재조회로 끝내며 local GC 후 전송이 필요한 원문을 hash로 대신하지 않는다. central receipt·정책 보존 기간·조사 hold 세 조건 전에는 GC를 하지 않는다. key rotation·revision 갱신은 소유/신뢰 이동을 명시하고 이전 source의 증거/미확정 예산을 남긴다.

## 다음 구현 수용 기준

C-OBS-01: 원본/등록/session/receipt repository와 원자 UNIQUE·head 갱신, 실제 임시 PostgreSQL 동시성·응답 유실·tail rollback 시험.

C-OBS-02: source 전용 API/client 및 로컬 내구 projection sink/outbox. raw 없는 hash·위조 signature/domain·부정 revision/node/boot·타 scope 업로드·대용량/민감 필드 거절.20동시 재전송에서도 receipt1개·head1회 전진.

C-OBS-03: current freshness/Gap/철회 조회·승인된 v2 binding projection·보존/GC. ACK 후에도 기존 quota/Credit hold 불변, 한 generation 누락·reconcile-only·source 단절 시 사용량 발행0. 실제 allocation authority·독립 fence/release 수용은 별도 선행이다.

FR-02/03/05/07/14/15/16/26·NFR-01/03·UR-02 추적을 유지하며 이번 문서 작성을 해당 운영 요구 완료로 계산하지 않는다.
