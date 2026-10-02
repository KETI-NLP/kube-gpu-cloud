# v0.245 — 승인된 actual source·빈 scope 정리·현재062 격리 복원

2026-10-02 KST. 기준 commit `21c55fe`. source의 복원 감사 보정은 v0.245이며 실제 pilot image는 여전히 v0.244/schema062다.
[현재 상태](status.md) · [검증 증거](../evidence/release-pilot-approved-recovery-source-v0245-2026-10-02.json).

## 승인과 현재성

직전 기록의 세 구체 범위를 사용자가 승인해 작업을 재개했다. source signing private key의 전용 system Secret 전달과
reviewed7 객체/NRI socket lease·독립 same-inode 복원, **새 빈 admin** scope
`7d0cf8c4-e32b-4472-b027-4be4867be7d2`의 known11 UID 정리, 현재 schema062 전체 민감 DB의
`/tmp/gpu-platform-v0244-current-restore.Nti3wF/current-schema062.dump`(0600/parent0700) 반출·격리 복원이다.
자동 안전 검토도 이 정확한 작업을 허용했다. 과거 실행 Unknown 예약·Credit 해제나 임의 SQL은 포함하지 않았다.

owner `user-25cp2`, cluster/system·product namespace UID, workstation1 UID/boot/Ready와 helper UID/image/read-only
node-root mount를 재검사했다. **현재 소켓은 dev26/inode3089194/root:root0755**이며 과거 inode2076240을 재사용하지 않았다.
fresh OIDC는 public-only JWKS를 기존 Secret UID/CAS로 바꾸고 알려진 issuer Pod UID만 교체했다. signing private key는
cluster에 전달하지 않았다. source signing key와 OIDC key는 서로 다른 목적/경계다. NRI owner credential의 자동 만료는
검증되지 않았으며 lifecycle은 각 작업에서 current subject/access를 재검사한다. observer projected token은 별도다.

## 새 빈 scope — 실제 완료

공개 API·중앙 READ ONLY에서 이 scope의 group/reservation0·Pod/LWS0과 정확한11 UID를 확인했다. 동일 scope worker의
UID/full-spec/RV CAS로 replicas0 뒤 **worker Pod0 barrier**를 관측하고 새 공개 Delete revision/idempotency key를 사용했다.
이 barrier는 command 경쟁 방지용이지 사용자 GPU 반환 증거가 아니다. 기존 owner-mediated exact operator의 prepare/
execute만 사용해11개 known UID를 정리했고 scope는 `Absent/revision68`이다. worker는 finally CAS 복귀해 generation27/
Available1이며 최종 independent GET에서11객체 부재를 다시 확인했다. 중앙 usage/release·원장·Credit 경로를 우회하지 않았다.

cleanup receipt SHA `1fc3cc18cf1fe0e900a1df2327748c546e2bbec641c7b9688cc5d667c264ef99`.
기존 실행은 여전히 ExecutionUnknown/revision6·group ApiAbsent·예약 활성·namespace UID 보존이며 hold/reservation Unknown1이다.
이 빈 관리 scope 정리를 기존 실행 Unknown 정산 완료로 세지 않는다.

## fresh CPU 두 노드와 실제 NRI 원문 — 부분 진척, source 수용 실패

기존 bounded 진단은 workstation1(amd64)·spark-6bd6(arm64)에서 Volcano/LWS 실제 두 rank를 실행해 모두 sum20을 냈다.
fresh LWS/Pod UID와 source identity/epoch/binding을 연결했고 끝에 diagnostic10객체와 namespace/Queue를 known UID로 정리했다.
공개 user admission·Credit 정산은 false이고 GPU 요청0이다. 이 진단은 실패한 제품 reserve를 우회한 사용자 여정이나
GPU allocation/fence/물리 반환 시험이 아니다.

source `d5331b75-fdb4-49fd-9c69-f1dbb9eda5df`, epoch `be169a70-fcb4-41bc-8225-d1ed4744f8e3`,
session `aeba844a-3ce2-4e90-9b34-fd726c3b9235`를 exact7-object lifecycle journal/head CAS로 실행했다.
stage는 실제 exit0/restart0으로 수용됐다. observer는 실제 Configure/final Synchronize 후 내구 ready receipt를 썼고
terminal Succeeded/exit0/restart0·sequence16/head `6829fdcc9e17f7c571d8c4a8f3cd3a4732dc0b2da355995e0ca709ffe58f2ae3`다.
coordinator는 ReadyObserved/restoreReported true이고 ready receipt SHA가 observer와 일치한다. coordinator restart2는
관측값이며 실패의 단독 원인으로 단정하지 않는다.

**lifecycle session accepted=false**다. retained SQLite의 마지막 원문은 `Gap`/`LocalClose`이며 서명·연속 head가 일치한다.
직접 확인한 계약 불일치: `nri_canary.observe`는 duration 만료 시 `session.close()`하고 `NriObserverSession.close`는
내구 Gap/LocalClose를 저장한다. 그러나 `observe_session` 검증은 정확한10필드의 `Closed`/gap_reason null만 수용한다.
transport EOF라고 추측하지 않으며 Gap을 삭제하거나 Closed로 덮어쓰지 않았다. 기존 canary 시험도 bounded LocalClose를 기대한다.

coordinator 최종 restore receipt 뒤 helper의 별도 read-only host probe에서 dev26/inode3089194/0:0/0755 원복을 확인했다.
기존 journal/attempt로 reverse7 known UID cleanup 및 stage Job-owned child 부재를 완료했다. 최초 private driver는 완료 후
잘못된 snapshot key 조회에서 KeyError가 났고, 같은 journal의 정리 단계만 재개했다. 실패 harness를 성공으로 기록하지 않는다.
최종 API cleanup complete=true지만 strict lifecycle runtime_synchronized_verified/socket_restore_verified는 false이며,
**독립 host 원복 증거와 lifecycle 수용을 구분**한다. 노드 protected source/key/journal/outbox는 forensic 보존 중이고
host_source_cleanup_verified=false다. broad host 삭제나 원문 손실은 없다.

retained SQLite를 exact path·pinned read-only helper로 private0600에 복사해 기존 retained inspector로 검증했다.
16건/head16·ACK prefix0·receipt0·archive witness0·head decision 없음이다. 실제 central upload/head/ACK/retry/currentness는
아직 수용하지 않았다. 원문/key/Secret payload/token은 저장소나 stdout에 넣지 않는다. API absence는 물리 반환 근거가 아니다.

## 현재 schema062 민감 backup — 실제 archive의 local restore 완료

actual READ ONLY/REPEATABLE READ exported snapshot의143 base table을 bounded COPY stream으로 canonical row SHA에 누적하고
같은 exported snapshot으로 pg_dump했다. 기존 복원 감사의 ledger/Credit/graph/risk 함수를 재사용했다. 새 회계기는 없다.
유효 archive는 pg_dump terminal exit0·62,959,263 bytes이며 SHA는
`7bc468b11e01ca5d906791d44d5ef2e7af2f2a23aa07e95f0f0876fcd7edc958`다. 민감 원문은 승인된 private 경로에만 남긴다.

앞선 연결 실패2회와 pg_dump exit1 불완전 archive1회가 있었다. 불완전본은 `attempt3-incomplete.dump`로 보존했고 유효
backup으로 수용하지 않는다. 성공한 dump의 terminal exit0 후 exporter connection도 EOF로 끊겨 harness 후속 검사가
실패했다. archive를 다시 생성하거나 실패를 숨기지 않고 completed dump 기록/bytes/SHA/TOC를 확인해 local 단계만 재개했다.
source sequence6은 별도 READ ONLY로 다시 대조했다. 정확한 recovery point·운영 RPO는 확정하지 않았다.

새 `/tmp` UDS PostgreSQL16.2에 `pg_restore --exit-on-error --no-owner --no-privileges` exit0(22.36초), 기존 migrator062→062
멱등 재실행을 완료했다. 비migration142테이블/4,158,902행·sequence6·migration62 checksum·전체 row/회계/위험 해시가 같았다.
source/restored snapshot SHA는 모두 `7d5dfe7d9dcedd29df6cf4ccc6c021188933a187d2c8f7e06b0645e70af4fe32`,
receipt SHA는 `8aafc218fcf44ec28f497c25d9eee9f8690af9a05bdebf780f528b2ea06fef29`다.
Unknown hold/reservation1·unknown execution 위험2를 보존했고 pending/issued command0·usage/ledger0·rate1/hold5/balance1이다.
비영 청구·전체 operational graph·role/ACL/managed/off-host custody·운영 RPO/RTO의 수용은 아니다. local63.4초를 RTO로 쓰지 않는다.
복원 API/worker/issuer 미기동, normal start/dispatch/credential issue/Unknown release 불허, fixture 종료/정리 완료다.
보존35DB나 legacy061 backup은 변경하지 않았다.

## local 제품 보정과 다음 필수 gate

live DB UTC와 bundled local Asia/Seoul 세션의 timestamp JSON 표현이 같지 않아 첫 복원 대조2회는 SHA 불일치로 실패했다.
원본 count/sequence/migrations는 같았으며 audit 트랜잭션 내부 UTC 정규화 뒤 모든 SHA가 일치했다.
제품 `restore_database_audit._audit`도 READ ONLY/REPEATABLE READ 뒤 `SET LOCAL TimeZone='UTC'`를 적용한다.
사용자 session default나 데이터/회계는 변경하지 않는다. UTC/Asia/Seoul/America/New_York 세 경우의 fingerprint 동일성,
default 보존·quarantine/dispatch/Unknown release 차단을 새 회귀3건으로 검증했다. pilot image에는 이 보정이 아직 없다.
이 감사 보정 단계의17파일 관련173/173(376.84초, terminal exit0·실패/오류/건너뜀0·경고2)을 통과했고 중복 감사10건은 더하지
않는다. 당시276파일5,321건은 수집뿐이며 아래 NRI 보정 전의 결과다. 과거5318 전수 통과를 변경 후 전수 통과로 쓰지 않는다.

확인한 NRI 종료 계약도 **로컬 구현**했다. `observe`는 Synchronize 완료/부분 frame 없음과 deadline 만료를 확인한 후 기존
Gap/LocalClose를 내구 저장한다. sequence 증가·sink 불확실성 없음·exact retained head lookup을 확인한 경우에만 보고서의
`observation_end=DurationElapsed`와 `duration_seconds`를 쓴다. sink 실패는 성공 보고 없이 거절한다. 불시 Shutdown은
Unplanned이고 EOF/partial frame/interrupt도 planned 완료가 아니다. 기존 raw wire/domain/Gap/서명·계정 권한은 바꾸지 않는다.

새 lifecycle은 exact12필드·pinned 계획 duration30·Gap/LocalClose·sequence≥3, observer exit0/restart0·image/current target,
coordinator 최종 restore receipt/일치 ready SHA를 함께 검사한다. 이것은 **bounded capture의 API terminal 수용**일 뿐
stream continuity/currentness·독립 socket restoration·allocation/fence/회계 권한이 아니다. 해당 권한 플래그는 모두 false다.
legacy10필드 Closed/null Gap는 읽기 호환을 유지하지만 legacy Gap에는 marker를 소급 추가하거나 수용하지 않는다.
불변 journal에 새 종료 metadata를 보존하며 재개 후 동일 snapshot·stale head CAS 거절·중복 terminal 관측 차단을 검증한다.
계획 종료 성공1종과 marker/duration/terminal/ready/restart/extra field 거절, 합성 SIGTERM exit143·RuntimeShutdown, 원문 저장
실패/interrupt/부분 frame/Sync 전 만료의 신규19건을 추가했다. 앞의 실제16건은 **보정 이전 image**에서 나온 미수용 이력이다.
로컬 보정을 과거 실제 source 수용으로 소급하지 않는다. 최신 시험 결과는 연결된 증거를 따른다.
19파일의 protocol/canary/lifecycle/render/stage/lease/outbox/archive/ingest/review/복원·serving 회계 관련422/422
(488.98초·terminal exit0·실패/오류/건너뜀0·경고2)을 완료했다. 이 cohort는 마지막 typing guard·추가 SIGTERM/Shutdown2건 전에
수집/실행을 시작했다. 최종 보정과 신규19건을 포함한 source 집중81/81(36.95초·exit0·실패/오류/건너뜀0·경고2),
현재 전체276파일 수집5,340을 확인했다. 이 관련/cohort/집중 집합들은 중복이며 합산하지 않는다.
첫 집중 invocation은 pytest 실행 경로의 scripts import 오류로 수집 단계에서 실패했으며 python -m pytest로 재실행했다.
추가 후보 파일명을 잘못 지정한 collect-only도0건이었고 성공 실행에 합산하지 않는다. 정적 mypy의 None narrowing8오류는
명시 dict guard로 보정했고 제품+변경script439파일의 최종 검사는 통과했다. 실행하지 않은 전체5340 통과를 주장하지 않는다.
Ruff/format826·compileall/OpenAPI/두 proto·design268요구/원본11hash/3,022링크·handoff links/diff 검사도 통과했다.
baseline.json의 동결45 hash도 exact 대조했다. 최종 fresh `/tmp` 시험/복원 child directory와 PostgreSQL/kubectl·이번 API/DB
listener 잔존0이다. 민감 backup/private receipt와 노드 protected source/key/journal/outbox는 보존하며 원문 소실을 만들지 않는다.

다음은 **P1-O1/O2 보정 image의 fresh actual**이다. offline build/import/ref-content/CPU0 smoke와 현재 node boot/socket inode/
owner·fresh source identity를 재확인해 reviewed7 수명/독립 복원/knownUID cleanup을 검증한다. 그 뒤 기존 durable archive→
head/ACK→응답유실/재전송/currentness를 수용한다. capture 수용을 allocation/fence/회계 권한으로 승격하지 않는다.
새 source는 과거 누락 이력을 소급 증명하지 않는다.

그 뒤 P1-O3의 동일 attempt/current allocation·독립 fence/history·현재 중앙 reviewer·멱등 atomic usage/release/원장/Credit,
P1-V1/V2의 제품 API/CLI 실제 사용자 CPU 및 지원 GPU 학습/추론·진척/ETA·drain/정산, P2 제한 credential의 issue/거절/철회,
P3 실제 managed role/TLS·민감 custody/외부 source/key/epoch·quarantine·독립 복구 승인/RPO/RTO 수용을 따른다.
H200만을 요구하지 않는다. 선택 기능·새 회계기·새 웹 UI를 추가하지 않는다. 완료 날짜/비율은 증거 없이 선언하지 않는다.
