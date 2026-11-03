# 설치 검증기의 두 실행 모드와 조건부 import 타입 보정

2026-11-03 · 기반 `c547457e` · v0.829 후속 / schema067.
[검증](../evidence/release-journey-imports-2026-11-03.json).

## 변경과 계약

직전 설치 검증에 남아 있던 mypy `no-redef`2개를 해소했다. 사용자 여정과 pilot DB 여정의
모듈 실행/직접 실행 import가 같은 함수 이름을 두 번 선언하고 있었다.
직접 실행 쪽만 별도 alias로 import한 뒤 같은 지역 callable에 대입한다.
원래 `__package__` 분기·지연 import·모듈명·호출 인자·반환/실패 전달은 유지한다.
새 dynamic import/fallback·타입 무시·의존 추가·실제 설치 조건 완화는 없다.
제품 패키지946 bytes·SQL/uv.lock은 불변이며 wheel/설치를 다시 만들지 않았다.

새 TEST8은 두 실행 모드×두 여정×정상/실패에서 검증기 본문의 실제 dispatch를 실행한다.
설치/패키징 port와 여정 함수는 명시적 TEST다. 정확한 모듈 선택·환경/출력 경로·원래 인자,
한 번 호출·같은 반환 객체/같은 예외 객체와 RC false를 확인한다.
이 시험은 실제 설치·DB 여정·클러스터/GPU 정산 수용이 아니다.

## 실제 실행한 검증

같은 설치 prefix의 제품946/`180021bb6977`를 사용한 관련 두 전체파일은
**110수집/110실행/110통과**다. 기존102 ID 전부+신규8이며 별도 수집·JUnit·setup/call/teardown이
같다. 실패/오류/skip/중복/잔여PG0·전후4,885개 소스/946설치 SHA 동일·제품 source bridge0이다.
Ruff/format2와 mypy1이 통과했다. 정확한 HEAD 원본을 shadow-file로 검사해 기존 오류2를
재현하고 현재 오류0과 대조했다. suppressions나 다른 검사 범위로 성공 처리하지 않았다.
고정 의존의 기존 deprecation 경고2는 보존했으며 의존/lock 변경은 하지 않았다.

전체 **35,052는 수집만/전수 실행0**이다. 직전35,044 ID를 전부 보존했고 신규8만 추가됐다.
이전64/103/102/원래 전수의 통과는 가산하지 않는다. 관련 원시 결과의 상속된 `source_commit`은
wheel build의 `b2d39d4d`이며 이번 검증 소스 commit을 뜻하지 않는다. 감사에서 이를 명시하고
현재 기반 `c547457e`와 고정4,885개 snapshot·변경 script/TEST SHA로 검증 범위를 구분했다.

## 진행 중인 전수와 다음

main의 원래35,036 전수는 `3d4c0841`/4,876소스/깨끗한 작업 트리 그대로 계속 실행 중이다.
기록 snapshot은33,769 세 단계 통과/실패 보고25·최종 결과가 아니다.
같은 원래 부모 handle의 Popen heartbeat로8worker 실행을 확인했다. 한 worker의 긴 동일 시험은
읽기 전용 프로세스 조회에서 CPU 계산 중·합성 pin102개 생성 상태였으며 signal/재시작0이다.
실제 클러스터/DB내용 조회·변경·host/GPU 작업·Unknown/Credit 변경은 이번 증분0이다.
직전 실제 중앙946(`195ab52af379`)/067·노드944/source8과 새 설치 prefix를 구분한다.

다음 전수 launcher는 새 설치 prefix·같은 helper SHA의 private `/tmp`·원래 main guard·즉시 실패
기록을 사용하도록 준비했다. 원래 종료 감사가 없으면 수집/worker 생성 전에 거절하고,
multiprocessing import도 무효과임을 검증했다. 이는 아직 새 전수 실행이나 수용이 아니다.
종료 감사 뒤 모든 실패 대조→필요 보정 통합·고정 회귀와 필요한 공식 공급/P1-O3-R2 실제 원래
복구·적격 반환/현재 사용자 GPU-LWS·기존 비영 원자 정산/다중노드→동일P2/P3/RC를 이어간다.
SQL001..067/lock/원본11·동결45·원래 원문/보존35DB 보존·routine 재승인/Unknown 임의 해제/
별칭 우회/선택 확대0·첫 배포판 미완료다.
