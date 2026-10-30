# 운영927 중앙 이미지·schema066 접근 설정 결합

2026-10-30 · 기준 `e1b2746c` · v0.829 후속 / schema066.
[검증](../evidence/operating-central-image-and-access-2026-10-30.json) ·
[직전 실제 ARM 설치](operating-pilot-install-and-schema.md).

## 현재 중앙 실행물 준비

공식 `deploy/pilot-runtime/Containerfile`과 기존 검토 base `local-v0235`를 재사용했다.
base ID `4b9fbd37…`·14 layer prefix와 기존123태그를 보존하고,
기존 해시 검증된 현재927 제품7wheel을 재빌드 없이 offline 재설치했다.
새 태그는 `gpu-platform-pilot-runtime:local-v0829-operating-41b8353f65ed`다.
새 config ID는 `sha256:7fc9151732b52c6f7645a3c42508b005792f61b7154f233f2dd45b82066a1f6a`이며
registry manifest digest로 표시하지 않는다. 새 이미지17 layer의 처음14개가 원래 base와 같다.

pull=false/network=none 빌드와 공식 exact image 검사를 실행했다.
비루트10001:10001·read-only·cap-drop ALL·no-new-privileges·network-none·host mount0에서
전체927 bytes·Python3.12.14·dependency31/pip25.0.1·pip check·CLI27/import54/복구help3를 검증했다.
선언된 storage 진단 검사는 실제 sensor/native/GPU 권위가 아니며 시작하지 않았다.
새 context는 공개 wheel7·공개 release manifest·공식 recipe만 포함한다.
새 자격·키·관측 원문·DB 자료를 넣지 않았다. third-party 전체 파일/취약점·license 수용으로 확대하지 않는다.

tar 295,010,816바이트/SHA `72adea36b79a0f1dc993c591b758f24e67903283c03e28a702b684b98e1c59cf`,
gzip 124,529,214바이트/SHA `765681d31f6f2ad64376a4aca7741c8558c59f9895c63581286078de6c7cee79`다.
saved config ID/tag와 gzip 전체 해제 SHA를 대조했고 기존134,217,728바이트 전송 한도를 유지했다.
[공개 전달 metadata](../../.local/release-operating-central-image-41b8353f65ed/delivery.json)·gzip·release.json은
backup의 새0700/0600 경로에 O_EXCL/SHA/fsync로 보존했다.
delivery SHA는 `514a3309db3bd6744c4cbfb98c73921143a1d0bdc6c550c91043d849a03bf7d6`다.

첫 로컬 기록 wrapper는 중복 `capture_output` 인자로 verifier의 첫 subprocess 실행 전에 TypeError였다.
성공한 빌드와 config ID를 유지하고 검증/export만 재개했다. 빌드 재실행0이다.
보조 driver의 마지막 번호137은 명령 수가 아니다. 실제 terminal42/exit0·Docker probe32개만 대조했다.
CLI/Docker 실행을 pytest 수에 더하지 않는다.

## 실제 연결을 막던 두 번째 schema 불일치

직전 공식 loader의064 고정을 보정한 뒤, API/LWS 접근 설정 결합 도구에도
config schema064 고정이 남아 있음을 확인했다. 기존 API·중앙 LWS 양성 시험을 실행해
`original pilot API TLS binding changed` 2실패를 재현했다.

`prepare_pilot_access_bundle.attach`가 생성기와 같은 `SCHEMA_VERSION`을 사용하고,
정확한 int이며 원래 receipt의 schema와도 같아야 하도록 보정했다.
현재066만 허용하며064/065/067·float/string/bool/null을 거절한다.
과거 receipt/config를 현재 버전으로 바꾸거나 원래 issuer·epoch·키·토큰을 재발급하지 않는다.
기존 DB/TLS/OIDC/bootstrap 원문·역할별 DSN·API에만 주는 접근 자료·원래 파일 재검사를 그대로 유지한다.
새 출력은 배타 생성·receipt-last이며 기존/부분 경로 채택·불확실 CREATE 재발급·새 회계기는 없다.

신규8개는 현재 renderer→접근 설정 결합→공식 loader 양성과
내부 config schema7종을 바꿔 phase/receipt 해시까지 다시 고정한 뒤의 거절·원본 보존이다.
단순 hash 불일치에서 먼저 거절된 것을 schema 검증으로 세지 않는다.
기존 TEST 함수/단언과 `attach` 외 공급 도구 함수 AST를 보존했다.
제품 package 변경0·script1개 변경·SQL/기존 중앙 회계 변경0이다.
기존064 live image-only 전환·회전 경로를 이번066 신규 설치 경로 대신 사용하지 않는다.

## 실제 시험·현재 환경·다음 작업

고정4537 SHA·관련4전체파일 **150수집/150실행/150통과(신규8)**·실패/오류/skip0·경고2다.
원래 TLS/키/DB 원문·currentness/epoch 철회·같은 목적지 경쟁·중단/재시작·공식 CLI·역할 projection과
실제 로컬 TLS/새PG/API를 사용한 합성 LWS graph 경로를 포함한다.
이 양성을 실제 cluster 등록·실제 LWS/정산 수용으로 올리지 않는다.
최종 pytest/runner exit0·새TMP PG pidfile0이며 보정 전2실패·이전 소스 통과는 가산0이다.
전체 **32,469은 수집만**이며 최신 전수 수용은 미완료다.
Ruff2파일·mypy1모듈·SQL001..066/lock/원본11/동결45와 보존35DB 미기동을 확인했다.

실제 인증·system/trial/product 및 kube-system namespace UID·workstation1 UID/boot/Ready/IP를 읽었다.
대상은 기존 `cc37d04e…`/`b75565e4…`/10.1.92.11이며 중앙4개는 여전히317/Ready1이다.
실제 Secret/DB 읽기·클러스터 변경·노드 반입·GPU 호출0이다.
비공개 감사 `.local/regression-evidence/operating-central-20261030/audit.json`의216참조를 대조했고
SHA는 `09b172fc9f0a31ffb167361178e4f2de36038aa24c746a4690effff3a5ea3778`다.

**다음 P1-O3/R2:** 같은 공개927 이미지의 승인된 TLS-ACK 노드 반입/ref-content 검증·CPU smoke/UID 정리,
기존 pilot·과거 Unknown을 보존하는 현재066 공식 신규 설치·분리 역할/중앙 연결이다.
이어 같은 원래 runtime의 grant 전 source/policy/pin과 실제 비영GPU/LWS·두 S1/raw/archive/headACK/current·
독립 심사·기존 원자 정산/claim·지원 다중노드→동일P2/P3/RC·최종 고정 전수다.
완료한 이미지/ARM 설치·CPU 보관·내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.
첫 배포판은 미완료다.
