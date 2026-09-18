# v0.46 — 합성 할당 경계 이벤트·내구 의도·응답 복구

2026-09-18. R-04c2b2b2-event의 **Python 기반 합성 이벤트 저장·재생 경로**를 구현했다. [상위 설계](allocation-boundary-contract.md)의 실제 물리 authority, 독립 fence, 중앙 수신/ACK는 후속이다. [시험](../../tests/test_boundary_events.py)과 [검증 기록](../evidence/boundary-events-2026-09-18.json)을 함께 읽는다.

## 모듈과 신뢰 경계

- [boundary_events.py](../../packages/evidence/src/gpu_platform_evidence/boundary_events.py): SourceScope/Allocation/Intent/EffectReceipt/BoundaryEvent 타입, 엄격한 JSON shape·서명·순서·시간 검증, 순수 replay/admission. DB·Kubernetes 의존성이 없다.
- [boundary_journal.py](../../packages/agent/src/gpu_platform_agent/boundary_journal.py): owner-only SQLite와 단일 writer lock, intent/dispatch/receipt의 원자 저장, AllocationBoundarySource Protocol 및 apply/lookup 조정.
- [boundary_cli.py](../../packages/agent/src/gpu_platform_agent/boundary_cli.py): headless fixture 전용 init/request/drive-fixture/abandon/gap/revoke-source/show/export/verify. 외부 명령이나 실제 provider를 동적으로 로드하지 않는다.

허용 profile은 `synthetic-boundary-v1` 하나다. 모든 레코드와 결과의 `accounting_eligible`, `release_verified`, `execution_enabled`는 항상 false다. 반환 상태 Closed는 **합성 저장소의 장치 예약**만 해제한다. 중앙 quota/Credit, 기존 Unknown, 공개 serving, 실제 GPU 접근권은 변경하지 않는다. 제품 런타임은 Python이며 새로운 Python 의존성은 없다.

세 Ed25519 키는 서로 달라야 한다. journal·effect·fence domain은 각각 `gpu-platform:boundary-journal-fixture:v1`, `gpu-platform:boundary-effect-fixture:v1`, `gpu-platform:boundary-fence-fixture:v1` 뒤 NUL이다. 기존 runtime/device/checkpoint 관측이나 usage/release 서명과 교환할 수 없다. 세 키 분리는 합성 계약 시험이며 실제 운영자/호스트/권한의 독립성을 증명하지 않는다.

## API·데이터 모델

| 구조 | 고정 필드와 의미 |
|---|---|
| SourceScope | profile, source_id/source_epoch, cluster_uid/node_uid/boot_id, authority_binding SHA256, provider_public_key/witness_public_key, full GPU UUID allowlist(최대256) |
| Allocation | allocation_id, group_id/attempt_id/rank, pod_uid, containerd ID, generation, device_uuid; 이름만으로 연결하지 않음 |
| Intent | operation_id, Open 또는 Revoke, scope_hash, Allocation 전체; 같은 operation_id·같은 의도는 멱등, 다른 의도는 거절 |
| BoundaryEvent | sequence/previous_hash/scope_hash, observed_ns, kind/operation_id, payload/payload_sha256, false gate 세 개; 이 body와 signature 전체의 SHA256이 event ID/head |
| EffectReceipt | provider가 서명한 effect와 별도 witness; effect는 intent_hash, source_sequence, event_time_ns/monotonic_ns, clock=synthetic, outcome, witness_hash |
| witness | 별도 키로 서명한 intent_hash/source_sequence/event_time_ns/monotonic_ns/result=SyntheticFenced; Revoke 응답과 정확히 연결 |

journal의 연속 순서와 source의 효과 순서를 분리한다. source_sequence는 해당 source epoch에서 1부터 시작하는 전체 합성 효과 스트림이다. 늦게 받은 응답도 원래 source 시각/순서를 유지한다. journal observed_ns는 수신 시각이며 청구 시작/끝으로 쓰지 않는다. source wall time은 순서상 비감소, monotonic은 엄격히 증가하며 수신 시각 이후의 효과는 거절한다. clock=synthetic은 실시간 시계 attestation이 아니다.

별도 causal_parent 필드를 중복 저장하지 않는다. operation_id와 불변 intent hash로 응답을 의도에 연결하고, 동일 Allocation의 open/revoke operation 관계와 source 순서를 replay로 검사한다. 이벤트 참조는 서명 envelope의 digest다. raw_ref는 해당 record이고 payload_sha256으로 내용 대조가 가능하다. 이 fixture에서는 build가 profile 버전에 고정되고 key ID는 공개키 자체다. 운영 build attestation·등록·key rotation은 구현하지 않았다.

`AllocationBoundarySource`는 고정 `scope`, `apply(Intent) -> EffectReceipt | None`, `lookup(Intent) -> EffectReceipt | None`를 제공한다. 이번 CLI 구현체는 owner-only JSON의 `receipts[operation_id]`를 읽는 FixtureSource뿐이다. 서버 API/OpenAPI/schema031에 endpoint나 테이블을 추가하지 않았다.

## 상태와 예약 규칙

| 사건 | 상태·재시도·예약 처리 |
|---|---|
| Prepare | 허용 UUID의 로컬 예약 생성, Prepared. 같은 디렉터리의 미반환 예약과 충돌하면 거절 |
| Dispatch 저장/commit | apply **전에** durable 기록. Open/Revoke 모두 효과 확인 전 Unknown |
| 유효 Granted | 해당 source 순서까지 연속이면 Open. source 공백이 있으면 Unknown |
| Revoke intent | 이미 발행한 Open에만 허용. 동일 allocation·새 operation_id, Revoking. 원래 Open 응답이 없어도 회수 의도는 보존 가능 |
| Revoked + 독립 witness | Open 원본과 더 이른 source 순서, 해당 구간까지 연속인 스트림, 미격리 source가 모두 있어야 Closed |
| Close 응답이 먼저 도착 | 원본 Open을 기다리며 Unknown/예약 유지. 늦은 원본이 채워지면 같은 source 시각으로 검증 |
| Unresolved | timeout/OSError/None을 구분해 기록, 재개 시 lookup만 수행. 재apply하지 않음 |
| Abandon | Dispatch 전 Prepared에만 허용. 실제 반환 이벤트나 비용 정산을 만들지 않음 |
| Gap/SourceRevoked | sticky 격리. 새 의도·외부 호출을 차단하고 미확정 예약 유지. 뒤늦은 유효 응답을 보존해도 Closed로 전환하지 않음 |

source 순서 공백이 있는 동안 새 Open 의도/발행을 차단한다. 기존 발행의 lookup과 Revoke는 가능하다. 명시 Gap이나 source 철회는 새 epoch로 자동 해제하지 않는다. 이미 Closed였던 과거의 합성 상태는 이력으로 남고 새로운 효과만 차단한다.

이 예약은 해당 source journal의 로컬 full-device 경쟁 제어다. 중앙 사용자/팀/프로젝트 quota·Credit 예약과 이중 원장을 만들지 않는다. tenant 권한·가격·기간 예산·시간 제한의 기존 API/정수 회계 규칙은 유지한다. 다중 디렉터리/호스트 간 단일 source 소유권과 분산 중복 실행 억제는 중앙 등록/ACK·실제 fencing 후속의 수용 조건이다.

## 저장·복구·원본 보존

디렉터리0700, DB/lock/export0600, 소유자 검사, symlink 거절. Linux flock 단일 writer를 사용하고 SQLite DELETE journal/synchronous=EXTRA로 commit한다. identity/record UPDATE·DELETE는 trigger로 차단한다. [SQLite 원본 문서](https://www.sqlite.org/pragma.html#pragma_synchronous)에 따라 rollback journal 삭제 뒤 디렉터리 동기화까지 요청한다. 실제 전원 차단 시험을 수행한 것은 아니며 저장 장치/VFS의 fsync 보장이 전제다. append 전에 기존 전체 chain과 새 전이를 검증하고, 하나의 서명 레코드 안에 intent 또는 원본 receipt JSON을 원자 저장한다. 별도 mutable head/index를 신뢰하지 않는다.

이 단계의 raw는 수신한 **canonical JSON receipt**다. JSON 공백/전송 framing bytes의 보존을 주장하지 않는다. receipt 한도16KiB, journal 10,000 records/64MiB다. 잘못된 응답은 Gap에 canonical 원문과 hash를 보존하며, 16KiB 초과 응답은 hash만 보존한다. 서명되지 않은 미확인 오류 문구를 출력하지 않는다. 원본 export에는 민감한 출처 자료가 포함될 수 있어 같은 owner-only 규칙을 적용한다.

프로세스 종료/응답 유실/receipt 저장 실패 뒤 Dispatch가 남아 있으면 apply 여부를 추정하지 않고 lookup한다. Dispatch commit 직후 실제 apply 전 종료라도 자동 재발행하지 않는다. source가 “없음”을 반환하면 Unknown이 남는다. 효과와 DB의 분산 원자 commit이나 exactly-once 실행을 보장한다고 주장하지 않는다. 저장 한도/실패/로컬 시계 역행으로 Dispatch commit이 안 되면 외부 호출을 하지 않는다. 이미 효과가 난 뒤 저장 실패는 응답 재조회로 복구한다.

export는 fsync 후 hardlink로 새 파일에만 발행하고 덮어쓰지 않는다. verify는 **외부에서 신뢰한 scope·journal 공개키·expected head**를 필수로 받는다. chain 중간 변조·역순·중복·tail 제거를 검사한다. 로컬 재개방만으로 DB 전체를 과거의 유효 snapshot으로 바꾼 rollback까지 발견하지는 못한다. 외부 head 보존/중앙 ACK, root 위협 방어, 키 교체·복수 세대 병합·GC는 후속이다. ACK/GC 명령은 아직 없다.

재생 검증은 매번 전체 이력을 확인하는 보수적 초기 구현이다. 큰 이력의 처리율 최적화·운영 크기 벤치마크는 별도 수행해야 한다. 서명된 검증 checkpoint 없이 mutable 요약만 믿는 방식으로 최적화하지 않는다.

## CLI 운영 경로

`gpu-platform-boundary --help` 또는 `python -m gpu_platform_agent.boundary_cli --help`로 사용한다. 모든 명령은 `--scope SCOPE_JSON`을 받고, 로컬 명령에는 `--directory JOURNAL_DIR --key JOURNAL_PRIVATE_KEY_FILE`을 추가한다. 입력 파일은 미리 owner-only로 준비해야 한다.

| 명령 | 추가 입력 |
|---|---|
| init | 새 journal 디렉터리 생성; 기존 디렉터리 거절 |
| request | `--input INTENT_JSON`; action Open/Revoke로 구분 |
| drive-fixture | `--operation-id UUID --input FIXTURE_JSON` |
| abandon | `--operation-id UUID`; 미발행 예약만 해제 |
| gap / revoke-source | 운영자가 선언한 sticky 격리 |
| show | 원문·키를 출력하지 않고 상태/head 요약 |
| export | `--output NEW_FILE`; 기존 파일 덮어쓰기 거절 |
| verify | `--input EXPORT --public-key TRUSTED_HEX --expected-head TRUSTED_HEAD`; 개인키/DB 불필요 |

fixture는 `{"profile":"synthetic-boundary-v1","scope":{...},"receipts":{"operation-uuid":{"effect":{...},"witness":null}}}` 형태다. keygen·서명 fixture 구성은 기존 evidence 유틸을 사용하며 재현 예시는 [시험의 CLI 여정](../../tests/test_boundary_events.py)에 있다. 실제 source를 활성화하는 옵션은 없다. 명령 성공 exit0은 저장/검증 성공이며 Closed/실행 수용을 뜻하지 않는다. Unknown/tainted/source_gap_count를 함께 확인한다.

## 요구사항 추적과 검증 기준

| 요구·티켓 | 이번 증거 | 남은 수용 |
|---|---|---|
| FR-02/03/05, NFR-03 | 3종 키/domain, scope/epoch/boot 불일치와 tamper 거절, owner-only CLI | 중앙 신원/철회·운영 권한·실제 source attestation |
| FR-07/14/15/26, NFR-01 | 내구 Dispatch, subprocess 종료 전후, 응답 유실·저장 실패·lookup, 역순/공백 | 실제 node 효과·fence·독립 deadline·장애 복구 |
| FR-16, UR-02 | 같은 장치의 프로세스 경쟁, 미확정 hold, 모든 accounting gate false | 실제 경계의 quota/Credit 사용 구간·중앙 ACK/정산 |
| FR-49/50/87 | group/attempt/rank/Pod/container 세대 고정, API와 독립된 Python port | 실제 다노드 모델·rank 실패/복구·serving invocation |
| R-04c2b2b2-event | 타입·immutable 원본/chain·CLI·합성 실패 시험 구현 | 실제 allocation authority의 완료로 계산하지 않음 |

시험은 정상 Open→Revoke→Closed, 같은 응답 멱등, conflicting operation, reverse receipt/sequence gap, source time/monotonic regression, witness 오류, source/boot 변경(호출 전후), process crash의 세 지점, SQLite rollback/용량 한도, raw 변조/외부 head, symlink/권한/동시 writer·장치 경쟁, 독립 CLI process 여정을 포함한다. 실제 GPU/네트워크 장치에는 접근하지 않는다. 원본268개 요구의 전체 완료 판정은 유지한다.

## 다음 구현 묶음

1. **R-04c2b2b3-source-review**: 현재 RKE2/device manager/NVIDIA 경로에서 UID·장치 접근권·정확한 시작/반환 시각을 함께 통제할 실제 source와 독립 fence를 조사한다. 권한·source 데이터·기존 workload 영향·설치/rollback·실패 모드를 구체 검토서로 작성한다. 기존 Volcano/LWS 승인과 새 privileged provider/kubelet 변경을 구분한다.
2. **R-04c2b2b3-central**: 실제 authority 계약이 정해지면 중앙 registration/epoch/revocation/freshness/raw/head/ACK를 durable transaction으로 연결한다. 검증된 실제 경계만 v0.42 사용량/독립 정산 검토로 발행한다. fixture domain은 운영용으로 변환하지 않는다.
3. 실제2GPU 모델 수용과 invocation/독립 deadline·OIDC/HA/mandatory 보고는 [현재 인계](status.md)의 gate를 따른다. 이번 구현을 이유로 과거 Unknown을 환급하지 않는다.
