# v0.378 — control ACK 한계와 TEST 완료 관측의 일치

2026-10-06 KST, 기준 `67559b5`, DB schema062.
[검증](../evidence/runtime-control-observation-v0378-2026-10-06.json).

## 원인과 범위

원래 고정1,210 소스에서 계측한82건은81 통과/1 실패다. 문제는 다시
`test_runtime_daemon_supply.py:189`의 TEST10초 완료 관측이다. Finish는 성공했고 계측된
member.finish는7.84마이크로초, first factory는7.476초, 해당 제어 worker는10.361초였다.
853번 kernel inspection의 누적30.571초는 여러 thread의 합이며 wall time이 아니다.
3초·8초 정적 stack은 원래 ELF의 fresh 해시 경로를, 11초는 이미 종료된 제어 worker와
TEST 실패 정리의 원래 drain을 보여준다. native/fence/authority 성공이나 모든 과거 실패의
원인 해결로 올리지 않는다. 첫 계측82는 TEST import 전에 실패했고 원래 다른162는 통과했다.
누락 XML을 읽은 supervisor 오류도 발생했다. 보정82는 살아 있던 원래162와 겹쳐 실행됐지만
동시 시작한 전체244 통과로 합산하지 않는다. 원래 script/log/XML/source를 보존한다.

기존 TEST client의 응답 관측 한계는60초다. 완료 관측10초만60초로 맞추며 원래 worker/fixture를
계속 기다린다. native 작업·제품 CRI IO10초·Control5초·Go metadata60초·caller 취소·절대 기한은
변경하지 않는다. **제품 CRI10초의 실제 부하 적합성은 미수용**이며 별도 최적화/검증이 필요하다.
현재성/권한/lease/완전 bytes/순서/CAS를 빼거나 해시를 cache하지 않았다.

별도 실제 kernel socketpair probe에서 control ACK의 None timeout도5.301초 뒤 계속 blocked였다.
`PreCreateControl._reply`만 send 한계를 기존5초 이하로 제한하고 finally에 SAME 기존 receive
timeout을 복원한다. None idle 생명주기, 더 짧은0.25초·0/nonblocking을 유지한다. ACK timeout은
native 취소/재접속·replay·Unknown/Credit/중앙 slot 해제·원문 삭제가 아니다. 기존 failure/drain과
중앙 usage/release·원장·Credit을 사용하며 새 상태 권위/회계기는 없다.

## 검증과 다음 티켓

새13건의 baseline은9 통과/4 실패·오류0, 보정 개발13/13·새 wheel-only13/13다. kernel send queue의
실제5초 timeout·세 ACK의 기존 timeout 복원·wire 필드/요청 digest를 검증하며 grant provider는 없다.
고정1,211 소스의 계측 없는 최종 병렬13파일 **257 수집/실행/통과**·실패/오류/skip0·원래 두
Popen 모두 exit0(649.208초)다. 초기/설치/
이전 소스 통과를 최종에 합산하지 않는다. 전체398파일9,799는 수집만·전체 실행/통과0이다.
제품 mypy515·Ruff/format1,042·보호 SQL/lock63·원본11·동결45·native62·역사 원문을 확인했다.
새 offline7/31/27/591의 공식 로컬 API/CLI/worker 재시작6·fixture 정산·로컬 dump/restore·후보
snapshot 일치·닫힌 disposition gate는 모의 runtime/합성 외부 증거다. 실제 P2/P3/RC가 아니다.

actual 접촉·host/network/권한/DB/Unknown 변경0·보존35DB 사용0다. actual image350/payload9b8e9c8/
pair365·중앙 마지막11:35:49 UTC의 적격0/Unknown1은 이전 이력이며 새 조회로 갱신하지 않는다.
추가 NET create의 검토 거절은 우회하지 않고 기존 같은 host 승인을 반복하지 않는다.
다음 **P1-O3**: 실제 CRI10/Control5/metadata60 지연 적합성·현재성 비용 보정/관련 부하 회귀,
이전 Finish/최초 Publish 원인 → 원래 적격 독립 source/Owned/current 중앙 복구·허용 actual CNI/
caller/service/lease/native/OS → same actual CPU/GPU 비영 중앙 정산/멀티노드 → 동일 P2 공식
여정 → actual P3/RPO/RTO/고정 RC다. Unknown·새 DB/tenant 우회·선택 기능 없음·첫 배포판 미완료다.
