# v0.377 — 메시지 사이 대기와 metadata ACK 전송 한계 분리

2026-10-06 KST, 기준 `66c4626`, DB schema062.
[검증 자료](../evidence/runtime-daemon-reply-budget-v0377-2026-10-06.json).

## 확인한 결함과 최소 보정

v0.376의 실제 추가 NET 권한/임시 Pod 범위 응답은 아직 없으므로 actual 변경을 하지 않았다.
원래 source1,209에서 같은 로컬 세 묶음을 계측하며 동시 재현했고74 수집/실행/통과·오류/skip0,
195.690초/원래 세 Popen 모두 exit0이었다. 이 재현은 v376의73/74·Finish 거절 원인을 확정하지
않는다. TEST-only 관측357개는 원문/locals/exception 값 없이 timeout·닫힌 operation·시간·정적
check 위치만 기록했다. 문제 사례의 idle receive5.295초와 Finish ACK 모두 timeout=None이었다.

별도로 확인된 결함은 `OriginalDaemonOwner.handle`이 첫 ACK 뒤 메시지 사이의 silence를
peer death로 오인하지 않으려고 `channel.settimeout(None)`을 설정한 뒤, 이후 ACK 전송에도
그 상태를 사용한다는 것이다. 읽기를 멈춘 원래 peer가 metadata drain을 무한 보유할 수 있다.
새 protocol/설정/상태 권위가 아니라 기존 한 함수에서 **각 reply send 직전에만 기존5초 한계**를
복원했다. kernel peer·member/current·creator lease·완전 parsing/sequence·CAS는 그대로다.
source Prepare/Finish와 held peer 확인 뒤 ACK를 보내며, 성공한 ACK 뒤에는 idle receive가
다시 None이다. 메시지 사이 무활동을 timeout/revocation/native 실패/물리 반환으로 바꾸지 않는다.

Go metadata IO의 min(caller deadline,60초)와 취소 callback, native control/launch5초·실행
절대 기한은 변경하지 않았다. reply timeout은 이미 소비된 SAME Begin/Prepare/Finish·불변
원문을 보존하고 예전의 unavailable 경로로 종료한다. 재접속·replay·native kill·worker detach·
Unknown 예약/Credit/중앙 호출 slot 해제·새 usage/release/원장 경로는 없다. 기존 own socket/worker drain이다.
이 ACK 한계 보정이 이전 병렬 Finish/최초 전수 Publish 거절의 원인 해결이라고 주장하지 않는다.

## 회귀 계약과 증거 수준

새 `test_runtime_daemon_reply_budget.py`3건은 실제 로컬 Unix seqpacket/kernel held peer와
TEST store/current/factory를 사용한다. idle silence5.2초 뒤 Current/Finish 각각의 ACK5초,
kernel send queue를 채운 Finish의 실제5초 timeout, SAME 소비 상태와 source bytes/inode 보존,
claim/journal 불변·동일 원래 peer/리스너/member의 worker 재시작 Begin 거절을 검증한다.
재시작 검사는 foreign Go peer의 조기 거절이 아닌 SAME 인증 peer로 진행한다.
baseline 모듈을 private TEST interpreter에만 적용한 동일3건은 모두 assertion 실패/오류0였고,
보정 후 초기3건은 모두 통과했다. baseline의 blocked TEST peer는 자신의 socket close로만
해제해 executor deadlock을 피했다. 생산 timeout/강제 취소/물리 권위가 아니다.

첫 진단3건은 offline Go cache 환경 누락 상태의 fixture build setup 오류3으로 끝났다.
원래 XML을 보존하고 명시 cache와 새 fixture를 사용했으며 초기/진단 수를 최종에 합산하지 않는다.
첫 관련12파일241은240 통과/1 실패·오류/skip0·원래 terminal이다. `original-origin` 진단이
더 앞선 assertion을 예상 Finish 실패로 받아들이고 미수집 `server`를 읽어 KeyError로 가렸다.
TEST는 원래 assertion을 그대로 다시 올리도록 최소 보정했다. 새 순수3건은 세 주입 Finish
경로 모두 최초 assertion 객체가 그대로 전달되는 것을 검증하며, 긍정 실행 provider는 없다.
집중14건은 통과했지만 이전 부하 원인 해결로 해석하지 않는다. 이전 log/XML/terminal을 보존한다.
최종 안정 source1,210의 관련12파일 **244 수집/실행·243 통과·1 실패**, 오류/skip0·원래 두
Popen 모두 종료(639.066초)다. 새 ACK3/진단 거절3과 나머지162묶음은 모두 통과했다.
5.2초 사례는 이번 Begin/Publish/Finish가 모두 성공한 뒤 `test_runtime_daemon_supply.py:189`의
post-mount 제어 완료 TEST10초 관측 한계를 넘겼다. active1/completed0/rejected0/
first_started=True다. 이전 `:177` Finish 거절과 동일 원인이라고 단정하지 않는다. 관측 예산을
늘리거나 native 취소·재실행하지 않았다. 원래 실패를 보존하며 관련 전부 통과/부하 해결이 아니다.
설치된 wheel-only kernel3은 모두 통과했다. 전체397파일9,786은 수집만이며 현재 전체 실행/
통과0이다. 제품 mypy515·Ruff/format1,041,
SQL001..062/uv.lock63·원본11·동결45·native62·역사 receipt/SQLite 보존을 확인했다.

새 offline 설치는 제품7/의존31/console27/payload591의 공식 로컬 API/CLI/worker 재시작6,
중앙 fixture 정산·hold·실제 로컬 dump/restore·후보 snapshot 일치·닫힌 disposition gate를 확인한다.
wheel-only의 exact supply module SHA를 검증하며, 추가 kernel3은 개발 TEST/pytest 도구만 사용하고
모든 제품 module305개는 새 설치 prefix에서 불러온다. 제품 editable bridge는 없다. 설치 후
바뀐 것은 위 진단 TEST 한 파일뿐이며 제품/설치 script/lock byte는 최종 소스와 동일함을 대조한다.
모의 runtime/
합성 external anchor이며 actual LWS/GPU/authority/P2/P3/RC/RPO/RTO 수용으로 올리지 않는다.
보존35DB·managed DB·cluster 접촉/새 source/key/journal/회계·host/network/credential 변경0이다.

## 실제 경계와 다음 필수 티켓

실제 중앙 마지막 별도 집계는 v375의11:35:49 UTC 적격 LWS0/Unknown 예약·Credit1/usage·ledger0,
실제 설치 Python/Pod 부재 확인은 v376 이력이다. 이번 local 결과로 actual 시각을 갱신하지 않는다.
추가 NET/Pod create 자동 검토 거절은 우회하지 않으며 같은 기존 승인 조합은 반복 질문하지 않는다.
**P1-O3**은 이전 Finish/최초 Publish 및 새 제어 완료 관측 실패의 부하 원인과 원래 source/Owned/현재
중앙 복구, 추가 범위 승인 뒤 환경 재확인/제한 actual CNI/plugin/caller/service/lease/native/OS
연결이다. technical Version/CNI·ACK/Pod 부재는 admission/반환/fence 증거가 아니다.
same 적격 LWS actual CPU/실패·복구 → GPU 독립 allocation/fence/비영 중앙 정산/멀티노드 →
동일 offline P2 공식 여정 → actual P3/RPO/RTO/고정 RC 순서다. Unknown·새 tenant/DB 우회·
선택 기능 추가 없음이며 첫 팀 배포판은 미완료다.
