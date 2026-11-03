# 응답 보정본의 offline wheel 설치·격리 검증 도움말

2026-11-03 · 기반 `b2d39d4d` · v0.829 후속 / schema067.
[검증](../evidence/response-offline-install-2026-11-03.json).

## 이번 완료 범위

CRI/TLS 응답 보정 제품946파일/`180021bb6977`의7 wheel을 기존161개 SHA 고정 build 도구로
offline 빌드했다. 새 환경에 고정31 의존 wheel과 함께 설치하고946개 실제 파일 SHA가
소스·wheel과 같음을 확인했다. 제품 source bridge·의존성 다운로드·lock 변경은 없다.
새 설치본에서 두 transport 전체 **103수집/103실행/103통과**·실패/오류/skip/중복/잔여PG0이다.
실제로 import된 모든 제품 모듈의 경로가 새 설치 prefix 안이고 해당 wheel bytes와 같음을 대조했다.
pytest만 기존 개발 의존 경로에서 로드했으며 이를 제품 runtime 의존 bridge로 부르지 않는다.

공식 `verify_release_install.py`의 완전 wheelhouse 모드도 새 `/tmp` venv에서 통과했다.
제품7/의존31·runtime import54·CLI 도움말27·복구 도움말3·dependency check를 실행했다.
`development_dependency_bridge_used=false`, cluster/managed DB 접속 및 RC 수용은 false다.
DB 여정은 요청하지 않았고 보존35DB/기존 DB 이행을 반복하지 않았다.
이 결과는 wheel 설치·도움말/import smoke이지 실제 사용자 실행이나 pilot 설치 수용이 아니다.

## 추가 전수 실패와 수정

main 전수는 별도로 계속 실행 중이며 `test_release_verifier_direct_from_foreign_cwd_uses_shared_stdlib_helper`
실패가 추가됐다. 같은 새 설치 Python의 `-I -B script --help`를 다른 cwd에서 직접 실행했을 때도
`ModuleNotFoundError: packaging`으로 exit1이었다. 이는 직접 명령 재현이며 pytest 실행 수에는0으로 기록했다.

검증 script가 실제 metadata 검증에만 필요한 개발용 `packaging`을 시작 시점에 import하고 있었다.
script 한 파일에서 그 import를 기존 두 metadata 함수 내부로 옮겼다. 일반 격리 `--help`와
공유 runtime probe에는 이 개발 의존성이 필요하지 않게 했다. 실제 Requirement/marker/pin·
wheel filename·허용 SHA·중복·mode 검증은 같은 기존 parser와 조건을 그대로 쓴다.
runtime 의존31개나 uv.lock에 packaging을 추가하거나 단순 parser/fallback으로 대체하지 않았다.

기존 foreign-cwd 시험을 유지하고, 격리 자식의 audit hook이 packaging import를 거절하는
신규 도움말 회귀1을 추가했다. 최종 **2전체 파일102수집/102실행/102통과**다.
whole-artifact39와 release install smoke63의 정확 ID/JUnit/세 단계를 대조했고
실패/오류/skip/중복/잔여PG0이다. 같은 script 수정 후 공식27 CLI/54 import/3복구 도움말
smoke도 다시 통과했다. 원래 설치본103은 수정 전 b2의 제품 검증이고 최종102는 script 수정 뒤
검증이다. 제품946 bytes는 동일하지만 두 묶음을 최신 전수 통과 수로 합산하지 않는다.

최종 전체 **35,044는 수집만/전수 실행0**·직전35,043 ID 전부 유지·신규1이다.
이번 제품 패키지 소스 변경0·wheel 재빌드 반복0이다. 새7 wheel은 위 응답 수정본의 실제 준비물이며
script의 import 위치 보정으로 payload가 바뀌었다고 주장하지 않는다.

## 준비 오류와 정적 검사

공식 verifier 첫 호출은 부모 Python에 packaging이 없어 검사 시작 전에 exit1이었다.
실제 metadata 검증 도구에 기존161 SHA 고정 build 경로를 제공한 호출은 통과했다.
이 도구 의존과 검증 대상 runtime의31 의존을 구분한다. 첫 실패·명령·로그를 보존했으며
새 runtime에 개발 패키지를 주입해 성공으로 바꾸지 않았다.

Ruff/format2·diff는 통과했다. mypy는 통과하지 않았다. 첫 script 형태 호출은 모듈 중복 탐색으로
검사 전 중단됐고, 명시적 package 경계로 검사한 현재 source는 조건부 journey import의
기존 `no-redef` 오류2개를 보고했다. HEAD 원본을 shadow-file로 검사해 같은2오류를 대조했다.
신규 타입 오류0이지만 전체 타입 검사가 녹색이라고 표시하지 않는다.
이 기존 오류를 없애기 위한 journey 경로/동작 변경은 이번 도움말 수정에 섞지 않았다.

## 실제 수준과 다음

소스·wheel·설치본의 제품은946/`180021bb6977`/067이다. 직전 실제 중앙은
946/`195ab52af379`/067·노드944/source8이며 새 runtime image/노드 공급·GPU/LWS/반환/비영 정산 수용0이다.
실제 cluster 조회/쓰기·host/GPU/BPF/reset/driver/reboot·Unknown/예약/Credit/source 변경0이다.
SQL001..067/uv.lock/원본11/동결 자료·원래 서명 원문·보존35DB를 보존했다.

main 원래 `3d4c0841`/35,036 전수는 source/HEAD를 바꾸지 않고 계속 실행한다.
기록 시점31,508 세 단계 통과/실패 보고25는 최종 집계가 아니다.
이 수정과 증거는 같은 저장소의 분리 worktree에 커밋하고 원래 전수 종료/소스 감사 뒤 통합한다.
모든 실패를 확인한 새 고정 소스 전수에는 이번 설치 prefix와 적격 private helper 준비를 사용한다.

다음 필수 수용은 필요한 공식 공급과 P1-O3/R2 원래 native/독립 제어·적격 운영 반환,
정상 예산의 현재 사용자 GPU/LWS·관측·기존 중앙 비영 정산/다중노드→같은 설치 P2→P3/RC다.
완료한 DB 이행/준비 반복 gate·routine 승인·Unknown SQL/timeout/별칭 우회·선택 확대는 없다.
첫 배포판은 아직 미완료다.
