# v0.374 — 고정 회귀 종료와 계약을 유지한 보정

2026-10-06 KST, 기준 `c88e3b8`, DB schema062. 제품 변경은 DeadlinePlan의 타입 narrowing
한 파일뿐이다. 중앙 usage/release·원장·Credit·권한·CAS·native 예산은 변경하지 않는다.
완결 결과는 [검증 자료](../evidence/runtime-regression-corrections-v0374-2026-10-06.json)를 따른다.

## 원래 전체 회귀를 대체하지 않은 종료 기록

`/tmp/gp373.WVhOUMx5`의 원래 네 Popen은 모두 종료했다. 고정 source1,207·394파일
9,743건 수집/고유 실행에서 9,736 통과·7 실패 항목·그중 한 항목의 teardown 오류1이다.
JUnit 9,744는 같은 실패의 추가 teardown phase를 포함하며 고유 실행 수가 아니다.
네 raw log/XML/terminal·source manifest·전체 mypy 최초 실패를 보존한다.

실패는 TEST console entrypoint 부재3, 오래된 archive import 기대값1, metadata60보다 짧은
TEST 관측10초2, Publish 거절 후 inner executor drain 순환1이다. 마지막은 원래 parent/PID/
start ticks/exe/UID/고정 source/stack을 재확인하고 pidfd로 자신의 TEST controlfixture PID1274447
하나만 SIGTERM해 원래 parent의 나머지 시험을 계속했다. 이 보조 종료 때문에 전체 성공으로
보고하지 않는다. native 취소·actual pilot·물리 반환/fence·Unknown 해제는 아니다.
Publish가 최초 병렬 조건에서 거절된 원인은 아직 확정하지 않았다.

## 최소 제품 보정과 실패 종료 시험

`systemd_deadline.DeadlinePlan`은 기존 exact-type/diagnostic 검사를 먼저 수행한 다음 명시적
union narrowing으로 detach한다. cast/ignore/하위 타입 허용 없이 record/hash와 binding/namespace/
node/member deep detach를 유지한다. runtime·receipt-v1·original-cid-v1의 새 순수 시험3이
복제·기록/hash 동일성·alias 부재·하위 타입/잘못된 diagnostic 거절을 검증한다.

sandbox launch TEST는 inner serving executor를 drain하기 전에 원래 metadata Finish를 호출한다.
begin/publish 뒤 assertion unwind 시험2가 실패 경로에서도 source bytes/inode·기존 claim/journal을
유지한 종료를 검증한다. 종료를 회계 반환으로 바꾸거나 product lifetime/timeout을 줄이지 않는다.
Finish ACK 유실 TEST의 응답 관측만75초/Future80초로 조정한다. 원래 metadata IO60초·native
control5초는 유지하며 관측 옵션을 Go 명령에 전송하지 않는다.

archive inventory 기대값은 실제 여섯 파일의 import7을 package-relative 경로로 닫힌 목록으로
고정한다. 동일 basename 치환/추가 import를 숨기지 않는다. 로컬 source176와 별도 fresh process
active16/direct reference0을 검토했지만 자체 구성 inventory이며 actual image/CVE/transitive
안전성 수용이 아니다. scanner나 수용 gate는 완화하지 않는다.

## 검증 묶음과 설치 증거 수준

고정 source1,208의 최종 관련13파일331건을 수집/실행했고 모두 통과했다. 실패/오류/skip0이다.
초기 두 파일 진단32 통과는 최종 관련의 부분집합으로 합산하지 않는다. 현재 전체395파일9,748은
수집만이며 현재 전체 통과0이다.
전체 제품 mypy515·Ruff·format1,039·diff check는 통과했다. SQL001..062/uv.lock63·원본11·
동결45·native source/manifest62·역사 receipt/SQLite를 그대로 보존했다.

`/tmp/gp374.rfGGli80`에서 제품 wheel7/의존 wheel31을 새 offline 환경에 설치했다. 실제 설치
entrypoint27·payload source591·별도 wheel-only import의 DeadlinePlan parity를 검증했다.
공식 로컬 API/CLI 시작·worker 재시작6·CAS/멱등/교차 프로젝트 숨김·중앙 fixture ledger/hold·
실제 로컬 pg_dump/pg_restore/후보 snapshot 일치·재시작 disposition gate 닫힘을 확인했다.
개발 TEST bridge는 관련 pytest의 entrypoint 부재만 보정하며 이 offline 설치에는 사용하지 않았다.
모의 runtime·합성 external artifact/anchor이며 actual authority/Unknown 해제/RPO/RTO/GPU/
pilot/RC 수용은 아니다. 보존35DB·managed DB는 시작/migrate하지 않았다.

## 실제 환경과 다음 필수 티켓

이번 actual cluster 접촉/host·mount·credential·RBAC·production DB 변경은0이다. 마지막 actual
조회는 [v0.373 이력](runtime-regression-preflight-v0373.md)의10:21:21 UTC다. image350/
node payload9b8e9c8/native pair365를 바꾸지 않았다. 당시 적격 LWS0/Unknown 예약·Credit1/
usage·ledger0이며 선언된 두 node/GPU0는 물리 반환·장치 노출0·예산 격리 증거가 아니다.

다음 **P1-O3**은 원래 실행의 적격 독립 원문/Owned/현재 중앙 복구 근거와 실제 non-host-network
CNI의 명시적 제한 실행 권한·영향을 연결한다. 이미 있는 IO 전 current/Pod-LWS 검사나 회계기를
중복 만들지 않는다. 승인된 동일 host 조합은 재승인 질문 없이 영향 대조 후 사용한다.
API404/Pod 종료/관측 누락/ACK/합성 원문·timeout/SQL/새 namespace·DB·tenant로 Unknown을
해제하거나 소급 권위를 만들지 않는다. 최초 병렬 Publish 거절의 부하/실패 재현도 남는다.
same 적격 LWS actual full CPU/실패·복구·부하 → GPU allocation/fence·비영 중앙 정산/멀티노드 →
동일 offline P2 공식 사용자 여정 → 실제 P3 복구/RPO/RTO·고정 RC 전체 회귀 순서다.
선택 UI/새 기능 없이 첫 배포판 종료 조건은 아직 미완료다.
