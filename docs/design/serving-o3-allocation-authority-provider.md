# v0.182 P1-O3 allocation authority wire·내구 provider

2026-09-23. [현재 상태](status.md),
[검증 기록](../evidence/serving-o3-allocation-authority-provider-2026-09-23.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 완료한 로컬 계약

`allocation-authority-v1`은 NRI 관측과 분리된 Ed25519 도메인으로 source/epoch/revision,
cluster/node/boot, device allow-list, authority binding을 서명한다. snapshot은 exact LWS
group/attempt/rank, allocation generation, Pod/container/device/resources, 시작/nullable 종료,
session sequence/previous hash를 포함한다. 입력은 언제나 `accounting_eligible=false`,
`release_verified=false`, `execution_enabled=false`여야 하며 이 flag는 source가 올릴 수 없다.

agent의 owner-private SQLite outbox는 canonical raw/envelope를 append-only로 보존하고 세션별
연속 hash tail만 허용한다. 중앙 receipt를 먼저 조회한 뒤 미수신분만 보내므로 중앙 commit 뒤
응답 유실에도 snapshot을 재생성하거나 효과를 중복하지 않는다. ACK도 불변이며 중앙 head가
local보다 앞서거나 갈라짐, receipt rollback, schema/registration 변경은 quarantine한다.

schema059 중앙 저장소는 current credential로 서명을 다시 검증하고 raw/envelope/receipt와
충돌 원문을 보존한다. 미래 sequence는 Gap이고 늦은 앞 sequence가 head를 전진시킬 수 있지만,
원래 Gap receipt를 Accepted로 고쳐 쓰지 않는다. 같은 envelope는 같은 receipt이고 다른
envelope의 같은 sequence는 Conflict로 남는다. source당 epoch별 session 256개와 raw 64MiB,
session sequence 10,000 상한을 적용한다.

`PostgresAllocationSnapshotProvider`는 current source epoch의 conflict/gap 없는 Accepted
현재 head만 반환한다. 실제 candidate 조립에서는 호출 중인 기존 report UoW의 source/session
행에 share lock을 잡아 철회·회전·head 변경과 candidate provenance/accounting commit 사이의
경쟁 창을 닫는다. 그 뒤 v0.181 adapter와 기존 `ServingMeteringService.report`가 서명,
sequence, reservation, 원장, Credit Unknown, 감사를 한 UoW에서 다시 검증한다. 별도 회계기나
Credit 경로는 없다.

## 실패 폐쇄와 비권한 범위

- 두 rank coverage나 current head가 없으면 provider는 부족한 snapshot만 반환하고 기존 exact
  validator가 candidate를 거부한다.
- source 회전/철회 후 과거 raw·receipt는 남지만 current provider에는 나타나지 않는다.
- receipt가 Gap/Conflict이거나 session maximum과 head가 다르면 사용 후보가 아니다.
- outbox ACK, 중앙 Accepted receipt, schema059 행은 allocation 사실의 입력일 뿐 launch fence,
  independent deadline, physical release, 실행 재개 또는 환급 증거가 아니다.
- API endpoint와 배포 transport/credential 발급은 추가하지 않았다. 로컬 agent-port adapter는
  `/tmp` PostgreSQL 시험용 조립이며 기본 서비스에 live provider가 설정되지 않는다.
- 합성/로컬 통과는 실제 cluster의 allocation 권한 승인이나 GPU 반환을 뜻하지 않는다.

## 검증과 다음 범위

핵심 16/16, allocation/observation/serving 관련 11파일 276/276, schema053→059·deployment/
upgrade 4파일 52/52를 새 `/tmp` PostgreSQL/SQLite에서 통과했다. 전체 4,672건은
`PYTHONPATH=.`로 수집만 했고 전체 suite 실행은 아니다. 정적 검사, 420 source mypy,
compileall, 설계 링크/원본11 hash, offline lock 57 package, 7 wheel과 wheel 내부 schema059를
확인했다.

다음은 이 allocation head와 독립된 launch-fence, deadline, physical-release의 서명 current
source 후보를 구현하고 기존 settlement challenge→attest→decide에만 연결하는 작업이다.
그 전까지 P1-O3 release/live authority와 P1-V1/V2는 미수용이다.
