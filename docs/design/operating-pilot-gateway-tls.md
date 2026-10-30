# Pilot gateway의 분리 역할·OIDC 고정 TLS 연결

2026-10-30 · 기준 `d65da724` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-pilot-gateway-tls-2026-10-30.json) ·
[사용자 TLS 초안](operating-user-program-tls.md) · [현재 상태](status.md).

후속 실제 설치/사용자 인증·제한 접근은 [전용 gateway 설치 수용](operating-pilot-gateway-install.md)에 기록했다.
아래의 설치 미완료/다음 단계는 이 문서 작성 당시 이력이며 최신 작업 목록은 status를 우선한다.

## 실제 배포를 막는 구현 공백 보정

기존 control gateway는 로컬 DB 비밀번호 파일로 DSN/리스너를 별도 구성했다.
엄격한 pilot loader의 분리 역할·고정 API TLS와 연결되지 않았고, CPU용 control 정책에는 DB/Kubernetes만 있었다.
OIDC가 필수인 실제 pilot을 그대로 배포하면 JWKS 인증 키 조회가 차단된다.
이를 새 회계기나 느슨한 네트워크 허용으로 해결하지 않고 기존 경로에 필요한 연결을 구현했다.

- pilot의 선택 설정 `serving_control_gateway`는 typed binding과 공개 CA 경로만 받는다.
  기존 config의 API TLS·선택된 자기 DB 역할·OIDC 설정을 재사용하며 새 비밀번호 출처/역할을 만들지 않는다.
  DB의 user/password/database/verify-full/CA/name/port를 유지하고 승인된 주소만 고정한다.
  loader의 `check`, API, user-serving-worker가 같은 pin을 검사한다. 다른 프로세스에는 설정을 남기지 않는다.
- pilot용 binding은 `user-serving-control-gateway-binding-v2`/control-plane-v2다.
  기존 DB/Kubernetes에 **identity TLS peer 하나**를 추가하고 CA·고정 IP·이름·포트를 요구한다.
  HTTPS 제공자의 목적지443도 허용하지만 wildcard/IP 범위·임의 목적지는 허용하지 않는다.
  기존 v1 계약/로컬 경로는 유지하며, v1에 identity를 조용히 추가하거나 pilot에서 OIDC 없는 v1로 내려가지 않는다.
- `OidcConfig.connect_address`는 공개 키의 TCP 목적지만 고정한다. 원래 HTTPS URL의 Host/SNI/path와
  CA/인증서 이름·issuer/audience/서명·현재 자격 검사는 유지한다. URL/redirect/ambient proxy로 우회하지 않으며
  JWKS 요청에 제품/Kubernetes token이나 cookie를 보내지 않는다. 특정 OIDC 제공자를 하드코딩하지 않았다.
- v2의 client 정책은 기존 leader/DNS/DB/Kubernetes에 identity `/32` 또는 `/128`·정확한 TCP port 하나만 추가한다.
  runtime의 완전 정책 조회, gateway Pod/Secret UID·spec·TLS pin, control route 구분과 catalog stamp를 v2에도 적용한다.
  namespace/단일 container/무init/현재성 검사를 낮추거나 기존 API Pod에 label만 붙이지 않았다.
- worker는 공개 pin과 자기 DB DSN만 사용한다. 실제 시험에서 API 개인키·cursor·다른 역할 DSN을 없앤 뒤에도
  로드/시작 연결을 검증했다. systemd credential projection도 API 개인키를 worker에 전달하지 않는다.

이 설정/선언 검사는 allocation/fence/사용량/반환 증거가 아니다. SQL·원장·Credit·CAS·Unknown/slot 경로는 변경하지 않았다.

## 검증과 실제 환경 구분

같은4,567 source SHA의 관련12전체파일 **327수집/327실행/327통과(신규76)**다.
실패/오류/skip0·경고2·pytest/runner exit0·새 `/tmp` PG pidfile0이다.
신규76개는 분리 역할/공개 pin, 키 없는 worker, 실패 정리, 동시 시작8개, CA 재시작/인증서 변경 경쟁,
OIDC 목적지·CA·Host/SNI·TLS 이름·정책 drift/다운그레이드 거절을 확인한다.
실제 loopback TLS 시험의 IP 라우팅은 fixture이며 실제 cluster CNI 수용이 아니다.

새 **7wheel/기존 의존성31개**의 완전 offline 설치에서 신규76개를 다시 통과했다.
개발 제품 payload는928/`fa36542fc75b08064963c467f03a76885bc6cdb0e7d4ed8b95ca8221ce0518b6`다.
설치 제품 모듈 경로와928파일 bytes를 대조했으며 pytest 의존성만 별도 제공·제품 source bridge0이다.
설치 재검증/예비 시험은327에 가산하지 않는다.
전체 **32,663는 수집만**·이전32,587 ID 유지+신규76·전수 실행/통과0이다.

실제 환경에서는 원래 v0829 API/worker/node/helper UID·boot·Ready와 DB Service를 읽었다.
기존 control-plane의 **literal IP/CA TLS handshake**를 자격 없이 검증했다.
또 원래 API Pod의 자기 UID10001 Python 메모리에서 공개 verifier 코드만 사용해,
실제 기존 OIDC Service의 고정 IP/CA/Host/SNI로 **JWKS GET1/지원 서명 키1개**를 읽었다.
token 전송·설치 모듈/파일 변경·DB/host/GPU 변경0이며 전후 원래 metadata를 재검사했다.
이는 원래 API namespace에서의 공개 키 읽기다. 새 gateway namespace의 CNI, 사용자 token 인증·호출,
실제 gateway 배포나 GPU 추론 수용으로 올리지 않는다.

실제 중앙927/`41b8353f`·host927/`18c45577`·원래 source4/epoch/키는 그대로다.
이번 실제 image 설치/rollout/RBAC·Draft/정책/quota/Credit 쓰기·GPU/NRI/S1/정산/claim은0이다.
새 개발 wheel의 결과를 실제 설치된 구버전 결과로 재표시하지 않았다.

## 기존 시험·공개 계약·보존

옛 pilot fixture가 schema065를 생성해 현재 loader066에서 거절되는 것을1실패로 재현했다.
제품의 schema 검사는 유지하고 fixture의 버전 literal/기댓값을 현재 `SCHEMA_VERSION`으로 연결했다.
import/그 literal 치환 외 기존 함수·단언 AST가 같은지 확인했다.
예비 worker의 raw TLS 경로 metadata 부재 단언과 Problem의 한글 detail 문자열 단언은 기존 형식에 맞게 보정했다.
실제 개인키 파일 부재·구조화 오류 code/거절 검증은 유지했고 예비 실패를 최종 통과 수에 합치지 않았다.

OpenAPI는 공식 생성기로 갱신·검증했다. v2 schema 외에 이미 구현돼 있던 운영 심사 endpoint와 receipt v2의
지연된 snapshot도 현재 source와 맞췄다. 이번에 그 handler/정산 경로를 새로 만들거나 변경한 것이 아니다.
Ruff check/format12파일·mypy9모듈·OpenAPI check·diff를 통과했다.
SQL001..066/uv.lock·원본11/동결45 hash는 보존·보존35DB 미접촉이다.
비공개 audit116참조 SHA는 `295a5f52f3a12a2c76af225297ec111756cab87f66502241f215d04543e7ed1d`다.

## 다음 필수 P1-O3/R2

완료한 scope/route/source 회전·TLS 초안 생성은 반복하지 않는다.
다음 의향은 같은 프로젝트의 TLS Draft `b82a1639-bccb-4102-9bce-333ed9d4e718`이며 옛 HTTP Draft/profile은 보존한다.

1. 이번 새 설치물을 공식 단계별 gateway bundle에 연결한다. 기존 DB 역할과 중앙 journal을 재사용하고,
   전용 namespace·단일 container·제한 projected credential의 materialize/refresh·지정 TLS Secret GET을 구성한다.
   현재 환경/권한/영향을 대조해 실제 설치·UID/spec/Secret/완전 NetworkPolicy·OIDC·사용자 CLI와 거절 시험을 수행한다.
2. 새 TLS Draft의 실제 v2 gateway/placement를 현재 권한/CAS로 연결한다. 원래 host bootstrap/FD custody·
   grant 전 운영 policy/pin/NRI 이후 같은 실제GPU/LWS의 두 S1/raw/archive/headACK/current·유실/재전송/재시작·
   독립 심사·기존 원자 정산/정산 후 claim·지원 다중노드를 수용한다.
3. 동일P2 사용자/제한 자격/중지·복구→P3 배포/장애/복구/RPO-RTO/RC·최종 고정 전수를 완료한다.

새 gateway 배포와 사용자 API 추론·GPU/정산은 아직 미완료다. 첫 배포판 종료를 선언하지 않는다.
