# Journal 중단 정리의 정확한 소유 핸들 검증

2026-11-03 · 기반 `3f9e7419` · v0.829 후속 / schema067.
[검증](../evidence/journal-owned-cleanup-regression-2026-11-03.json).

## 재현과 TEST 보정

전수의 constructor/KeyboardInterrupt 실패를 조사했다. 기존 시험은 원래 constructor의
lock/SQLite 연결 대신 프로세스 전체 `/proc/self/fd` 번호 집합이 같기를 요구했다.
원래 파일21개 재현에서 **19통과/2실패**가 같은 집합 비교에서 발생했다.
KeyboardInterrupt 사례에만 무관한 SQLite 연결의 GC를 명시적으로 넣었으며, 별도 계측에서
**원래 writer lock과 원래 DB 연결은 둘 다 닫혀 있음**을 확인했다.
OSError 사례의 실패는 이 주입 대상이 아니었다. 앞선 같은 파일21통과 기록도 보존한다.
무관한 FD 정리/재사용이 전체 번호 집합을 바꿀 수 있다는 구체적 재현이며,
아직 종료하지 않은 원래 전수의 최종 traceback을 대신하는 주장으로 확대하지 않는다.

제품의 `BaseException` 정리·primary 보존 코드는 변경하지 않았다. TEST 한 파일만 강화했다.
원래 constructor가 정리한 정확한 lock/연결 객체를 보유해 lock.closed와 닫힌 SQLite의
실제 `ProgrammingError`를 확인한다. lock의 dev/inode/소유·모드, DB 전체 bytes,
재개방한 같은 journal의 sequence0와 서명 bundle 불변도 확인한다.
OSError/KeyboardInterrupt/SystemExit 기존 세 ID와 원래 예외 객체 신원 검사를 보존했다.
신규 두 사례는 무관한 FD가 열리거나 닫혀도 같은 소유 자원 정리·불변 이력 검사가 유지됨을 검증한다.
전체 번호 집합 비교를 단순 삭제해 resource leak을 허용하는 보정이 아니다.

## 실제 결과와 수준

형식 보정 후 고정 소스의 관련 **2전체 파일·78수집/78실행/78통과**다.
constructor/기존 custody23과 dispatch journal55이며 ID 중복0·별도 수집/JUnit/
setup-call-teardown 동일·실패/오류/skip/잔여 fixture PG0이다.
4,878 추적 파일이 시험 전후 같고 Ruff/format1·diff 검사를 통과했다.
형식 보정 전23통과와 이전140·재현19는 최종78에 더하지 않는다.
현재 전체 **35,041수집만/전수실행0**·직전35,039 ID 전부 보존·신규2다.

후보 제품은 직전과 같은946/`0a2719f8a6d7`/schema067이다. 이번 제품/API/공개script/SQL/
설치물 변경0·새 build/공급·실제 클러스터 조회/쓰기·GPU/LWS/반환/비영 정산 수용0이다.
실제 중앙946/`195ab52af379`/067·노드944/source8과 구분한다.
SQL001..067/uv.lock/원본11/동결 자료·보존35DB·Unknown/예약/Credit/원래 원문은 보존했다.
자기 새 `/tmp` SQLite/CPU 자식 시험이며 GPU/OS 권위 양성은 TEST다.

## 관측 실패와 다음 작업

main의 원래35,036 전수는 계속 실행 중이며 source/HEAD를 변경하지 않았다.
같은 저장소의 분리 candidate에 이번 보정을 기록하고 원래 전수 종료/원래 소스 감사 뒤 통합한다.
원래 main 소스의 observation-reference 전체34개도 **33통과/1실패**로 재현했다.
실패는 종료 이력의 응답 유실/원래 Planned 복구 뒤 마지막 `observation-flush` 호출의
`RuntimeControlOutcomeUnavailable`이다. 제품 함수를 바꾸지 않는 단일 사례 진단도
1실행/0통과/1실패로 종료했고, 예외 체인이 **RuntimeControlError→TimeoutError**이며
`RuntimeControlClient.dispatch`의 응답 `read_frame`에서 발생함을 확인했다.
요청/응답이 같은10초 end를 공유한다. 이33이나 단일 진단은 최종78/전수에 더하지 않는다.

다음은 요청 IO와 처리 응답 대기를 분리하는 원래 TLS 제어 경로 보정·관련 실패/경쟁/재시작 검증과
원래 전수의 모든 잔여 실패 감사/통합·고정 소스 회귀다. 이후 P1-O3/R2 원래 native/독립 제어·
적격 운영 반환·현재 사용자 GPU/LWS/관측·기존 중앙 비영 정산/다중노드→동일 설치 P2→P3/RC다.
전용 개발 범위의 routine 승인·완료 공급 반복 gate·Unknown SQL/timeout/별칭 해제·선택 확대는 없다.
첫 배포판은 여전히 미완료다.
