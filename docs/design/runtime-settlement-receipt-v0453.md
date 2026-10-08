# v0.453 중앙 수용 receipt의 원래 실행 바인딩·비변경 reader

기준 `00402a1a92f7635bbd80c4aaba088b46f539c6a4`/schema062.
[검증](../evidence/runtime-settlement-receipt-v0453-2026-10-08.json)을 따른다.
이번 묶음은 P1-O3의 정상 claim lifecycle에 필요한 중앙 읽기 계약/API/agent reader다.
S1의 claim-release intent/result·GPU claim CAS 제거는 **아직 구현하지 않았다**. reader 성공은 claim 해제나 실제 pilot 수용이 아니다.

## 기존 중앙 경로 재사용

`POST /internal/v1/runtime-settlement:read`는 원래 `intent-v2` RuntimeTarget/reference·custody SHA와 settlement UUID/새 nonce만 받는다.
사용자/member/source ingest bearer로는 읽지 못한다. 기존 operator/admin·tenant/project cancel 권한·원래 binding/attempt/rank/
cluster/node·user program intent를 재검사한다. 생성과 구분되는 Owned/state 읽기이며 새 admission/기한 연장/현재 user submit 권한을 만들지 않는다.
같은 REPEATABLE READ UoW/기존 tenant→deployment→group→workload 잠금 순서를 사용하고 commit/이력/회계 쓰기를 하지 않는다.
이 API 거래는 row/advisory 잠금이 있는 **비변경 읽기**이지 SQL READ ONLY 거래라고 표시하지 않는다.

이미 Approved인 같은 정산의 release candidate를 먼저 읽는다. Pending/EvidenceReady/Rejected 또는
독립 candidate 없는 legacy Approved는 거절한다. 두 rank의 allocation/fence/deadline/physical 8개 원래 source provenance를 고정한다.
기존 serving settlement bridge의 검증 본문을 `snapshot_connection`으로 추출해 **같은 함수**를 사용한다.
원래 bridge CLI의 SERIALIZABLE READ ONLY·credential/파일/O_EXCL receipt 조건은 보존했다. 새 회계기/DB/schema/원장 없음이다.
기존 source/epoch/revision/head/max/conflict·runtime source/link·reviewer/관측자·terminal execution·reservation/
기존 usage/ledger/Credit 재계산·감사 검증을 그대로 수행한다. Approved라는 문자열이나 head/ACK만으로 통과하지 않는다.

`AllocationAuthority.current()`의 기존 signed raw/envelope/receipt 검증도 같은 UoW에 적용한다.
두 원래 allocation과 pinned provenance가 일치해야 하고, 선택 rank의 ID/generation/group/attempt/node/boot/Pod/container/
device/resources·intent SHA가 caller의 원래 target과 같아야 한다. caller의 resource/raw/time/provider bit는 받지 않는다.
`custody_sha256`는 server가 echo/binding하는 caller의 로컬 신원이다. server가 native custody를 증명한 것으로 승격하지 않는다.

## 닫힌 응답·현재성·권위 경계

응답은 request digest/nonce·target/custody·원래 allocation·중앙 snapshot digest와 실제 DB clock을 묶는다.
`central_settlement_approved=True`는 **기존 immutable Approved 결정의 projection**이다. 새 상태/정산 권위/물리 반환 발행이 아니다.
allocation/deadline/physical/settlement/accounting/execution의 기존 여섯 CEILING bit는 모두 false다.
reader는 fixed origin의 기존 AuthorityRemote를 재사용하고 cache/자동 retry 없이 새 nonce·닫힌 응답·기존 10초/clock 경계를 검사한다.
같은 caller의 original custody/current 검사를 I/O 전후 수행한다. 새 endpoint에도 기존 no-store/no-cache header를 적용했다.
처리 실패/응답 유실/철회/신원 변경에 original claim·Unknown·Credit·quota·slot을 변경하지 않는다.

금액은 native machine-word ID가 아니다. decoder는 기존 Credit integer/numeric(38)의 `0..10**38-1`을 보존한다.
`2**63` 및 기존 최대 금액도 읽을 수 있고 범위 밖/불일치/bool은 거절한다. 기존 유효한 금액이 복구를 막는 불필요한 새 조건을 만들지 않는다.

## 시험·보존·현재 actual 한계

최종 고정 source1,366·신규86(실제 로컬 API39/닫힌 contract43/Pending·legacy4)이다.
관련21파일 source/새 offline prefix 각각 최종 **516 수집·실행·통과**·fail/error/skip0이다.
각 원래 six Popen terminal/JUnit·동일516 case ID는 연결된 JSON에 기록한다. 전체481파일12,855는 수집만·전체 회귀 실행0이다.
7제품31잠금 의존성 wheel·TEST dependency/scripts bridge다. 공식 P2의 전체 사용자 여정으로 표시하지 않는다.
실제 fresh `/tmp` PG·API/UoW·signed journal·reader transport를 사용했다. native/kernel/GPU/authority 양성은 TEST fixture다.
32 경쟁 읽기·service object 재생성·source/reviewer 철회·head/conflict·재바인딩·network/nonce/시간/원문/ceiling 대체·현재 custody 소실을 시험한다.
service object 재생성은 전체 host/manager 재시작·durable S1 claim 복구의 실제 수용이 아니다.
신규 reader의 성공/실패/경쟁에 원장·hold/reservation·quota·posting/priced usage·감사/후보/원문 전체 행을 대조한다.

예비 fixture import/no-store 누락 및 issuer 철회 revision 조건의 실패를 보존했다. guard를 낮추지 않고 기존 CAS 철회에 맞췄다.
금액 보정 전 각513 통과와 예비 분할 통과는 최종 소스 결과에 합산하지 않는다. 전체 수집도 실제 실행과 분리한다.
SQL001..062/uv.lock·원본11·동결45/native62/history·452 private59를 보존했고 보존35DB 접촉0이다.
이번 actual cluster/node/Secret/DB/Unknown 변경 및 exec/재조회0이다. 마지막 actual 집계는 v452의 기록이다:
두 노드/API 정상·Unknown 예약/hold1씩·적격 group0·usage/ledger0. 제품 API/worker435·node452의 제품 소스451과 구분한다.

## 다음 필수 티켓

1. **P1-O3 정상 claim lifecycle:** 원래 Closed/retained fact·same source/current native custody와 이 중앙 receipt를 묶고,
   기존 S1/journal의 immutable intent/result·현재 권한 재검사·원래 claim CAS·멱등 응답 유실/경쟁/재시작 복구를 구현한다.
   원장/Credit은 기존 중앙에서만 정산한다. ACK/receipt 파일/Unknown timeout·원문 누락으로 claim을 해제하지 않는다.
2. **actual P1:** 원래 CPU Unknown의 충분한 custody/native 증거·정상 복구/현재 중앙 적격, v3 original pre-pin/root/member/
   independent source·NVML 철회/재시작/VMM/DMA/부분·전체 반환·same LWS 비영 정산·멀티노드를 수용한다.
3. **same P2→P3:** 공식 offline TLS/분리 DB/migrate→owner bootstrap→check/API·CLI·worker 사용자 여정,
   운영/장애/복구/RPO/RTO/RC·고정 RC 최종 전체 회귀다.

완료한 O1/O2/local observer/byte 설치를 반복하지 않는다. 선택 기능/새 회계기/권한 확대·새 tenant/project 우회·동일 승인 재질문 없음이다.
첫 팀 배포판은 미완료다.
