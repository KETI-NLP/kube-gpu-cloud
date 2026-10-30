# 사용자 검증 프로그램 TLS와 같은 설치의 불변 초안 연결

2026-10-30 · 기준 `23db30e9` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-user-program-tls-2026-10-30.json) ·
[완료 scope/route](operating-user-route-placement.md) · [현재 상태](status.md).

## 이번 구현

`scripts/pilot_user_lws_program.py`의 rank0 사용자 수신을 HTTPS 전용8080으로 연결했다.
기존 compiler가 leader에만 주입하는 `GPU_PLATFORM_TLS_CERT/KEY/CA/SERVER_NAME` 모두가 필요하다.
누락·빈 값·인증서/키/CA 읽기·파싱 실패는 시작을 거절하며 HTTP로 내려가지 않는다.
TLS 최소1.2·실제 호출자의 CA/DNS 검증을 사용한다. 이 서버는 클라이언트 인증서 발급기나 플랫폼 권위가 아니다.

worker에는 leader TLS 키를 복제하지 않는다. 같은 그룹의 내부 등록만 별도 HTTP8081로 분리하고,
worker의 partial은 기존 내부 HTTP8080으로 얻는다. 외부 HTTPS에서 register/partial을,
내부 등록 포트에서 inference를 제공하지 않는다. 기존 same-group NetworkPolicy가 허용하는 내부 통신이며
gateway ingress는8080만 유지·새 외부 포트/광역 ingress/Secret 읽기 권한은 만들지 않았다.

원래4KiB 요청/응답과 prompt 비출력·실제 두 GPU partial 검사는 유지했다.
TLS handshake와 HTTP 연결에3초 제한·실패 FD 정리·두 번째 bind 실패 시 첫 listener 정리를 추가했다.
실제 진입점은 TLS 입력 검사와 CUDA 시작 성공 후에만 socket을 연다.
연결 실패/응답 오류를 성공 결과나 GPU 반환으로 바꾸지 않으며 재시작 시 등록/partial을 복원하지 않는다.
프로그램은8,025바이트/SHA256 `f343a1c3f4f18a46d7c86f76d3a483072a397348cbf7728263a953083d64b1ce`다.
기존 argv 한 항목8,192자/전체 제한 안이며 계약 상한이나 의존성/uv.lock을 늘리지 않았다.

## 실제 완료한 범위

같은 v0829 프로젝트·Ready5 scope·정책2/source4 revision2와 원래 route/profile을 유지했다.
기존 미예약 HTTP Draft `2783ed39-2d8b-4d64-a27a-e375a40d87fa`를 수정하거나 새 프로젝트로 우회하지 않았다.
설치된 공식 CLI/사용자 API로 TLS 버전을 별도 불변 **Draft1**에 기록했다.

| 항목 | 실제 값 |
| --- | --- |
| TLS Draft | `b82a1639-bccb-4102-9bce-333ed9d4e718` |
| plan revision SHA256 | `9caed7e1760bdc5fc0416c5426e6150ae6fc759b1fae1ce823a547c1f8c90500` |
| 자원/시간 | 같은 두 노드 각1GPU/1CPU/1GiB,60초 |
| 상태 | revision1/Draft, reservation·hold·실행0 |
| installed gpuctl | 16호출/16exit0, 정확 body/key replay는 같은 기록 |

원래 Draft/scope/정책/profile/quota/Credit을 전후 대조했다. Credit의 시각 필드 외 값은 동일하다.
새 Draft의 quota/Credit preflight는 fits=true지만 **비구속/admission_ready=false**다.
현재 실행영역 Pod/LWS0·원래 API/worker/node/helper UID·boot 동일을 확인했다.
정상 Draft/감사 쓰기만 발생했다. 직접 SQL·Unknown/Credit/slot 해제·source/epoch/키 변경·host/RBAC/GPU 변경은 없다.
같은 trial OIDC 신원의 단기 자격은 보호 stdin/자기0600 shm만 사용하고, 개발호스트 자기 token2도 inode 확인 후 정리했다.

사전 로컬 helper의 Credit 문자열0 비교와 사후 namespace 문자열 해석 오류는 원래 API 형식으로 보정했다.
첫 오류는 쓰기 전에 중단됐고 사후 오류 때문에 성공한 Draft 생성을 재전송하지 않았다.
이 준비/검증 오류와 최종 전 단계 종료 기록은 비공개 증거에 보존했다.

## 시험과 증거 수준

같은4,562 source SHA의 관련8전체파일 **211수집/211실행/211통과(신규42)**다.
실패/오류/skip0·경고2·pytest/runner exit0·새 `/tmp` PG pidfile0이며 보존35DB는 접근하지 않았다.
신규42개는 실제 loopback TLS/HTTP와 **합성 partial**을 사용한다.
인증서 입력 실패·평문/잘못된 신뢰/DNS 거절·포트별 경로 분리·동시8호출·peer 유실·재시작·
CUDA 시작 실패 시 무listener·bind 실패 정리·기존 `UserHTTPSBackend` 호출을 확인한다.
loopback 통신은 실제지만 CUDA/실제 LWS/정산 권위는 아니다. 예비49·중간211·실제CLI16은 최종211에 가산하지 않는다.

전체 **32,587는 수집만**·이전32,545 ID 유지+신규42·전수 실행/통과0이다.
Ruff check/format2파일·mypy1모듈·diff를 통과했다.
제품 payload927/개발`a6199cec`·실제 host`18c45577`/중앙`41b8353f`는 유지·wheel 재빌드/노드 설치/rollout0이다.
이 프로그램은 불변 사용자 argv로 전달되며 기존 설치 binary를 새 버전으로 재표시하지 않았다.
SQL001..066/uv.lock·원본11/동결45 hash를 대조했다.
비공개 audit82참조 SHA는 `5f2de563626196907ccd55e6a0be736bf4092e975b5aa9b1853676643e1550fa`다.

## 다음 필수 P1-O3/R2

TLS 프로그램 구현/미예약 초안 기록은 완료했지만 **실제 gateway 배포와 사용자 API 추론은 미완료**다.
기존 HTTP Draft/profile1은 역사로 보존하고 새 TLS Draft를 다음 실행 의향으로 사용한다.
완료된 scope/route/source 회전·같은 초안 생성은 반복하지 않는다.

1. 기존 gateway/control TLS 구현을 공식 pilot 배포와 연결하고 전용 namespace·단일 container·고정 TLS/현재 신원을 확인한다.
   현재 중앙 API Pod는 init/두 container가 있어 gateway 계약과 다르다. label만 바꾸거나 검사를 완화해 대체하지 않는다.
   기존 중앙/DB 역할·원장/회계를 재사용하고 새 TLS Draft의 실제 gateway/placement를 연결한다.
2. 원래 host bootstrap/FD custody·grant 전 운영 policy/pin/NRI를 준비한 뒤 같은 실제 GPU/LWS의
   두 S1/raw/archive/headACK/current·유실/재전송/재시작·독립 심사·기존 원자 정산/정산 후 claim·지원 다중노드를 수용한다.
3. 동일P2 설치/사용자/제한 자격/복구→P3 배포/장애/복구/RPO-RTO/RC·최종 고정 전수를 완료한다.

현재 gateway=null인 기존 profile과 새 Draft/합성 partial/Pod 부재를 실제 추론·반환·수용으로 해석하지 않는다.
첫 배포판은 미완료다.
