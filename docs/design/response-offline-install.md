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

## 수정본 고정 전수 완료

2026-11-03 · 고정 `7b1a74b8` · [검증](../evidence/response-fixed-full-2026-11-03.json).

후속 [같은 검증본의 실제 두 노드 비활성 설치](response-runtime-deployment.md)를 완료했다.
FIRST/source/중앙 image 연결·GPU/LWS/정산은 별도 미완료이며 아래 전수 결과를 바꾸거나 새 시험 수에 더하지 않는다.

원래 전수 종료 감사와 보정 통합 후 이 commit을 고정해 전체를 새 실행했다.
검증한 설치 prefix의 제품946/`180021bb6977`/067을 사용했으며 제품 source bridge는 없다.
pytest의 기존 TEST 의존 경로만 별도로 사용했다. 같은 helper bytes를 새 private `/tmp`에 두고
원래 실행기의 main guard·정확 ID 분할·즉시 실패 기록을 유지했다. 봉인 Python prototype은 쓰지 않았다.
옛 실행·관련 시험·합성 진단의 통과를 가져오거나 전역 시험을 제외하지 않았다.

최종 결과는 **35,052수집/35,052실행/35,052통과**, 실패/오류/skip/중복/전역 제외0이다.
8worker와 원래 실행 세션이 모두exit0으로 종료했다. worker별 deselected는 해당 worker가
수집한 파일의 나머지 ID를 다른 worker로 위임한 것이며, 전체 합집합은 별도 전수 수집과 같다.
원래35,036 ID 전부와 신규16을 유지했고 원래25실패도 이번 수정본 전수에서 모두 통과했다.
13238.270초는 이번 실제 실행 시간이며 제품 완성 예상 시간이나 실제 GPU 실행 시간은 아니다.

HEAD와4,889개 소스를 고정한 상태에서 종료 감사를 먼저 수행했다. 전후 소스 snapshot과
현재 bytes·할당/실제 ID·JUnit·setup/call/teardown·세션 종료를 대조했다. 같은946개 설치 bytes·
원래 감사/원문 참조 SHA도 유지됐다. 각 새 `/tmp` fixture의 잔여 PostgreSQL은0이며
보존35DB는 시작·migrate하지 않았다. SQL001..067/uv.lock/원본11/동결45/서명 이력을 보존한다.

각 로그의 경고는16/10/5/8/6/10/15/10, 합80건 그대로다. 기존 Starlette deprecation,
의도한 다중 thread/fork 거절 시험의 deprecation과 잘못된 worker argv를 넣는 TEST의
Pydantic 직렬화 경고를 포함한다. 이번 로그의 traceback 헤더는0이지만 경고0이라고
표시하거나 옛 실패·단독 traceback/진단 로그를 삭제하지 않는다.
감사기 자체6검사와 옛35,036 phase 기록 대조는 제품 통과 수에 더하지 않는다.

실행 중 실제 GET-only3명령으로 현재 자격 유효·노드3 Ready/기존 boot·광고GPU2·
기존 제품5 Pod Ready/원래 API·DB UID를 확인했다. Secret·DB 내용을 읽거나 실제 객체/
서비스·host/GPU·Unknown/예약/Credit·source를 변경하지 않았다. 추가 kubeconfig는 요구하지 않았다.
이는 실제 읽기 증거이며 GPU/LWS·반환·비영 정산 수용이 아니다. 직전 실제 중앙은
946/`195ab52af379`/067, 노드는944/source8로 이번 검증 설치본과 다르다.

이 전수의 소스 동결은 위 종료 감사로 닫는다. 필요한 보정본 공식 공급과 P1-O3/R2의
원래 native/독립 제어·적격 운영 반환/현재 사용자 GPU-LWS·기존 중앙 비영 정산/지원 다중노드,
동일 설치P2 공식 API/CLI/worker 여정, P3 장애·복구·운영/RC는 아직 남아 있다.
없는 원래 근거를 새 source로 소급하거나 Unknown을 timeout/SQL/별칭으로 해제하지 않는다.
이번 로컬 전체 통과를 실제 클러스터·RC·첫 배포판 완료로 승격하지 않는다.
완료한 build/설치/DB 준비·봉인/성능 진단을 새 gate로 반복하거나 선택 기능을 추가하지 않는다.

## 후속 전체 회귀 실행 준비와 실제 환경 확인

2026-11-03 · 기반 `fec306cc` · [추가 검증](../evidence/response-full-harness-2026-11-03.json).

기존 main 전수는 그대로 유지하고 새 응답 보정 설치 prefix에서 기존 callback inbox29개와
image cache35개를 두 전체파일로 실행했다. **64수집/64실행/64통과**·실패/오류/skip/중복/잔여PG0이다.
전후4,884개 소스와946개 설치 bytes가 같고 제품 source bridge는 없다.
이64나 이전103/102를 원래/미래 전수에 가산하지 않는다. 후보35,044는 기존 수집 결과이며
이번 새 제품/공개script/추적TEST 변경·새 공개ID·새 전수 worker는0이다.

원래 캐시 실패는 helper bytes가 아니라 group-writable backup 상위 경로에 있었다.
같은 SHA `76bb02ffefd7`의 helper를 새 private `/tmp`0700 아래 leaf0500/nlink1로 복사하고
변경 없는 제품 `sealed_binary`의 실제 경로/ELF/SHA/봉인 검사를 통과했다.
기존 경로를 chmod하거나 경로 검사를 완화하지 않았고 지워진 옛 `/tmp`도 재생성하지 않았다.
새 helper는 이 시험의 자기 임시 경로 수명에서만 사용·정리했다.

다음 전수에서 실패 원인을 종료까지 기다리지 않도록 비공개 실행기의 기록만 보강했다.
원래 worker SHA `219ec09f`와 AST를 비교해 추가 기록 hook/문장만 제거하면 완전히 같음을 검사했다.
exact-ID 분할·누락/중복 거절·원래 순서·실패 수집·exit/JUnit·multiprocessing main guard는 동일하다.
기록에는 즉시 실패 longrepr와 예외 class/파일/함수/줄만 저장하고 예외 chain에는 값/locals를 담지 않는다.
별도 합성 진단은 수집2/본문 실행1/실패 보고2/exit1 그대로 보존하며 제품 통과로 표시하지 않는다.
최초 진단은 pytest rootdir가 상위 저장소로 잡혀 ID 검사에서 본문0으로 중단됐고,
private 진단 rootdir만 명시한 재시도가 기대한 실패 기록을 검증했다. 첫 로그도 보존했다.

이후 실제 GET-only에서 현재 자격 유효·노드3 Ready/기존 boot·광고 GPU2·원래 제품5 Pod Ready·
같은 API/DB UID·system 임시 Pod0을 확인했다. 이는 실제 클러스터 읽기 증거이지 GPU/반환 수용이 아니다.
이 후속의 클러스터 변경/DB내용 조회·쓰기/host·GPU 작업/Unknown·Credit 변경은0이다.
더 높은 kubeconfig·다른 GPU/클러스터나 routine 재승인을 요청하지 않았다.
개발 전용이라는 사용 범위는 반영하되 Unknown이 전원 조작 때문이라고 추정하거나,
없는 과거 원문을 새 서명/빈 ACK/Pod 부재로 대신하지 않는다.

원래 main `3d4c0841` 전수의4,876소스/HEAD/깨끗한 작업 트리를 재검증했다.
감사 snapshot은35,036수집/32,877 세 단계 통과/실패 보고25·종료 전이며 최종 집계가 아니다.
종료 후 원래 소스/모든 실패 감사→보정 통합→검증한 설치 prefix/private helper의 고정 회귀와
필요한 공식 공급·P1 원래 복구/적격 반환·현재 사용자 GPU-LWS/기존 비영 정산/다중노드→
동일P2/P3/RC를 이어간다. 기존 mypy 조건부 import2오류와 실제 P1 미수용도 그대로 남아 있다.

## 원래 전수의 부분 종료와 긴 pin 시험 진단

2026-11-03 · 기반 `1c4f9cf4` · [검증](../evidence/pin-current-cost-2026-11-03.json).
직전 import 타입2오류는 [별도 보정](release-journey-imports.md)에서 해소·관련110통과다.
이번은 제품/공개script/TEST 변경 없이 원래 전수의 부분 종료와 제한 진단만 기록한다.

원래 부모가 보이는 같은 namespace에서 PID/start와 상태를 대조했다. worker0/1/6/7은 종료됐고
2/3/4/5는 실행 중이었다. 종료한 네 묶음은 **17,518수집/17,518실행/17,506통과/12실패**·
오류/skip/잔여PG0·서로 중복 없는 원래 할당 ID/JUnit/세 단계가 같았다.
이 부분 통과를 원래 전체 또는 수정본 전체 수용으로 표시하지 않는다.

| 종료 묶음에서 확인한 실패 | 건수 | 이미 검증한 보정과의 대조 |
| --- | ---: | --- |
| 무관 FD 번호가 사라진 전역 집합 비교 | 1 | `f940222c`의 정확 소유 lock/DB 검사 |
| 캐시 prepare/recover 거절 | 8 | 같은 helper bytes의 private `/tmp` 관련35통과; 원래 거절 보존 |
| mount 관찰 기한 | 1 | `3f9e7419`의 TEST 관찰/drain budget |
| 실제 CRIClient10 응답 TimeoutError | 1 | `3f9e7419`의 요청/응답 budget 분리 |
| 격리 help의 packaging import | 1 | `fec306cc`의 지연 metadata import |

나머지 worker에서 보고된 실패도 최종 traceback을 확인해야 한다. snapshot은
전체35,036수집/34,299 세 단계 통과/실패 보고25·종료 전이다. main `3d4c0841`/
4,876소스/HEAD/깨끗한 작업 트리를 보존하며 원래 worker signal/재시작은0이다.

한 worker의 `test_v4_retirement_binding_matches_native_owned_callback_interface[False]`가
오래 CPU를 사용하는 것을 확인했다. 해당 합성 시험만 새 `/tmp`에서 최대90초 관측했다.
25/50/75초 스택 표본3개 중2개가 `KernelProcessHandle` 현재 검사 안의 실행 ELF hash였다.
이 표본을 전체 지연의 유일한 원인이나 deadlock/정지 증거로 해석하지 않았다.

같은 Python ELF bytes의 자기 봉인 실행 prototype은 venv·실행 경로·실제 kernel identity10회를
유지했다. 이 방식으로도 같은 시험은90초 안에 끝나지 않았고3표본은 서명 재검증 경로였다.
두 진단은 각각1수집/본문 진입/완료 call 보고0/통과0이며 계획대로 자기 PID/start·pidfd에만
SIGINT를 보내 exit2·임시PG0·자기 자식 정리를 확인했다. 원래 전수에 signal하지 않았다.
진단은 원래3d 소스를 사용했으며 새 candidate의 수용 시험이 아니다.
원래 ELF/서명·원문/head/current 재검사를 생략하거나 캐시된 권위를 도입하지 않았다.
봉인 prototype의 속도 개선/시험 완료를 주장하지 않고 다음 전수 launcher도 그대로 둔다.

이번 새 실제 cluster/DB내용 조회·변경·host/GPU·Unknown/Credit 변경은0이다.
직전 실제 중앙946(`195ab52af379`)/067·노드944/source8과 후보946(`180021bb6977`)/067을
구분하고 SQL001..067/lock/원본11·동결45·원래 원문/보존35DB를 보존했다.
후보35,052는 직전 수집만이며 이번 신규 공개ID/새 전수 worker/이전 통과 가산0이다.
다음은 원래 전수 종료/모든 실패·소스 감사→필요 보정 통합·기존 검증 prefix/private helper 고정
회귀와 필요한 공급/P1 원래 복구·적격 반환/사용자 GPU-LWS·기존 비영 정산/다중노드→
동일P2/P3/RC다. 진단 prototype·추가 성능 연구를 첫 배포판의 새 필수 gate로 추가하지 않는다.

## 원래 전수 종료 감사와 보정본 통합

2026-11-03 · 기반 `41e2ce2d` · [검증](../evidence/response-full-integration-2026-11-03.json).

원래 main `3d4c0841` 전수는 **35,036수집/35,036실행/35,011통과/25실패**로 최종 종료했다.
8worker 각각exit1·오류/skip/중복/잔여 임시PG0·전후4,876소스 동일이며 전체 통과가 아니다.
14880.671초는 이 실제 실행의 벽시계 시간이지 이후 완료 예상 시간이 아니다.
오래 걸리던 pin 시험도2499.120초 후 통과했고 마지막 VMA/사용자 실행/컴파일 시험까지 마쳤다.

원래 HEAD와 작업 트리를 유지한 상태에서 종료 감사부터 수행했다. 전수 별도 수집과 정확 ID
합집합/중복0·원래 분할·JUnit/세 단계·각 session exit·모든 실패·원래 payload946/
`195ab52af379`·SQL001..067/lock/보존 자료를 확인했다. 그 뒤에만 main을 변경했다.

25실패의 정확 ID를 현재35,052 수집과 기존 관련 세 단계 통과 기록으로 모두 대조했다.
분류는 CRI/mount5·FD1·관측TLS1·캐시17·격리help1이다. 중간 부분 결과와 진단도 그대로 보존한다.
서로 다른 소스의 관련140/78/120/110/64나 원래35,011통과를 최신 전수 통과 수로 합산하지 않는다.
종료된 worker5 로그의 단독 traceback 헤더/기존 경고도 원본 로그에 보존하며 무오류 전수로
재분류하지 않는다. JUnit의 failure25/error0와 로그 전체를 구분한다.

감사 후 분리 worktree의7커밋을 main `41e2ce2d`로 fast-forward 통합했다.
새 merge commit/이력 재작성·사용자 변경 덮어쓰기 없이 깨끗한 작업 트리를 확인했다.
제품946/`180021bb6977`/067은 이미 검증한 wheel/설치 prefix와 같은 bytes다.
이번 통합에 build/설치·DB 이행·node/source 회전을 다시 붙이지 않았다.
실제 중앙946(`195ab52af379`)/067·노드944/source8은 직전 실제 상태이며 새 실제 조회/공급·
GPU/LWS/반환/비영 정산 수용은0이다. Unknown/원문/Credit/보존35DB는 그대로다.

이 통합 직후 문서 기록 시점의 보정본 전체는 **35,052수집만/전수 실행0**이다.
원래35,036 ID 전부와 신규16을 보존했고 기존 통과를 이월하지 않는다.
바로 다음은 이 문서까지 commit 고정한 뒤 검증된 설치 prefix·같은 helper SHA의 새 private
`/tmp`·기존8worker/원래 main guard/즉시 실패 기록으로 전체 회귀를 새 실행하는 것이다.
봉인 Python 진단 prototype은 적용하거나 새 필수 gate로 만들지 않았다.
필요한 공식 공급/P1 원래 복구·적격 반환/현재 사용자 GPU-LWS·기존 비영 정산/다중노드→
동일P2/P3/RC는 여전히 남아 있으며 첫 배포판은 미완료다.
