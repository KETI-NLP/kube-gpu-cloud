# S1 Kubernetes 신원 응답 JSON 입력 경계 — v0.148

2026-09-22 KST. [CVE 검토 재생](nri-s1-cve-review-replay.md) 이후 실제 S1 시작 경로를
좁혔다. `nri_canary.run_s1`은 `SourceIdentity.verify`에서 TLS Kubernetes API의
SelfSubjectReview·kube-system Namespace·고정 Node 응답을 검사한 뒤, 등록 파일/서명 키·
SQLite outbox를 검증하고 한 번만 NRI socket에 연결한다. API 응답은
`KubernetesHTTPS._request`가 최대 4 MiB로 제한하지만 이전에는 표준 `json.loads`가
중복 객체 키를 마지막 값으로 수용하고 `NaN`·`Infinity`·큰 지수의 비유한 float를
수용할 수 있었다. 서로 다른 JSON 소비자가 신원 필드를 다르게 해석할 여지를 줄이기
위해, 공유 HTTPS 응답 경계에서 중첩 객체까지 중복 키·비유한 숫자·깨진 UTF-8/JSON을
`ProtocolError`로 거부한다. 거부 오류에는 token/응답 값이 들어가지 않는다.

합성 fake HTTPS 응답에서 중첩 `metadata.uid`가 같은 값으로 두 번 나와도 S1
`open_source`가 outbox 생성 전에 중단함을 확인했다. 유효 중첩 JSON은 통과하고,
중복 최상위 키·NaN·Infinity·`1e999`·깨진 UTF-8/JSON은 거부한다. 기존 loopback TLS
시험과 S1/CPU 관련 회귀 80건이 통과했다. 기본 샌드박스에서 loopback socket 및 새
`/tmp` PostgreSQL fixture가 차단돼 처음에는 11 실패/6 setup 오류가 났고, 같은
시험을 허용된 로컬 범위에서 재실행해 80건 통과(경고 2)했다. 앞선 36건 시험의
실패 2건은 loopback 차단 1건과 새 시험이 `ProtocolError`를 `ValueError`로 잘못
예상한 1건이며, 기대 예외를 수정하고 재검증했다. 전체 4,342건은 수집만 했다.

현재 이미지 SBOM은 `libssl3`/`openssl=3.0.20-1~deb12u2`, `libsqlite3-0=3.40.1-2+deb12u2`다.
2026-09-22 10:04 UTC 공식 Debian 추적기 조회에서
[DTLS CVE-2026-54874](https://security-tracker.debian.org/tracker/CVE-2026-54874),
[CMS CVE-2026-63072](https://security-tracker.debian.org/tracker/CVE-2026-63072),
[CMP CVE-2026-63076](https://security-tracker.debian.org/tracker/CVE-2026-63076),
[EVP_Cipher CVE-2026-75803](https://security-tracker.debian.org/tracker/CVE-2026-75803)와
[SQLite FTS5 CVE-2026-11822](https://security-tracker.debian.org/tracker/CVE-2026-11822)·
[11824](https://security-tracker.debian.org/tracker/CVE-2026-11824)는 Bookworm에서 vulnerable이다.
추적기에 나오는 Trixie/Forky 수정판을 Bookworm 이미지에 혼합하지 않는다.
`KubernetesHTTPS`는 TCP HTTPS/TLS만 요청하며 S1 first-party 경로에 직접 DTLS·CMS·CMP·
`EVP_Cipher()` 호출은 보이지 않는다. 그러나 TLS·Ed25519의 native 라이브러리 내부 경로나
취약 함수 전체 비도달성은 증명하지 않았다. SQLite outbox는 기존 파일을 열어 스키마를
읽으며, 직접 FTS5 `MATCH`를 호출하지 않는 사실도 악성 페이지 parser 안전성의 증거가
아니다. 6건 모두 pending/waiver 0이고 같은 배포판의 수용 가능한 수정판은 아직 검증되지 않았다.

[검증 JSON](../evidence/nri-s1-kubernetes-json-input-boundary-2026-09-22.json)은 로컬 코드·시험과
공급자 조회를 구분한다. 기존 보존 DB·cluster/host NRI·중앙 usage/release/원장/Credit 변경은 0,
S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다. 다음은 남은 source/입력 경로와
같은 배포판 수정 근거를 계속 검토하고 first-party license 정책을 소유자에게 확정받는 일이다.
