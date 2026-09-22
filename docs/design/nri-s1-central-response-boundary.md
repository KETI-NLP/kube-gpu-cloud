# S1 중앙 head·receipt HTTP 응답 경계 — v0.152

2026-09-22 KST, 기준 commit `ce294f9`. S1 outbox CLI의 중앙 API 응답은 기존에
`response.read(131073)`를 기본 `json.loads`에 전달했다. 응답 본문에 중복 필드가
있거나 131,072바이트를 넘는 경우 head·receipt 판단 전에 명시적으로 거부하도록
`decode_observation_response`를 추가했다. 공통 strict JSON 파서는 중첩 중복 키,
`NaN`/`Infinity`, float overflow, 깨진 UTF-8/JSON을 거부한다. 기존 10초 HTTP
timeout과 TLS/localhost 전용 URL·리다이렉트 차단은 유지했다. 크기 초과 응답을
잘라서 정상 JSON으로 해석하지 않는다.

로컬 fake 중앙 응답의 중복 head·비유한 숫자·초과 길이는 업로드/ACK 없이 중단됐고,
원문 1건은 그대로 재개방·조회됐다. POST가 중앙에 반영됐지만 응답에 중복
`decision`이 들어온 합성 시험에서는 로컬 ACK가 생성되지 않았다. 재시작 후
`get_receipt`로 중앙 반영을 확인해 ACK하고, POST는 두 번째 보내지 않았다.
이는 기존 lookup-before-retry와 immutable 원장·중앙 usage/release·Credit 경로를
변경하지 않는 입력 경계 강화다. 응답이 모호하다는 이유로 Unknown 예약·slot이나
물리 GPU를 반환하지 않는다. 새 `/tmp` PostgreSQL fixture와 테스트 socket을 쓴
관련 outbox/archive/canary/NRI 회귀는 128건 통과(경고 2), 전체 4,375건은
수집만 했다.

현재 소스를 잠금 wheelhouse·Bookworm pcre2 보안 `.deb`로 무네트워크·no-pull
amd64 로컬 이미지 `sha256:51cecb6913fa65594acbe8ee819c30923dae6d22d6c7809d7a0700224052b3f0`에
반영했다. `RepoDigests=[]`다. v0.151과 같은 최종 경로 7,793개 중 447 entry가
변경됐다: 빌드 `.pyc` 444, `observation_outbox.py` 소스 1, agent 설치 metadata 2.
설치 소스 SHA256은 현재 저장소와 일치한다. 독립 Syft는 일반 파일/hardlink
6,110개 해시·dpkg 105·Python 15개를 대조했다. 같은 해시 고정 Grype DB의
275 match row/132 ID(Critical 10/High 63)는 v0.151 원문과 같고,
Critical/High 34개 검토 내용 재생도 통과했다. 비루트·무네트워크 이미지 내부
합성 probe의 모호한 HTTP 응답 4건 거부/정상 1건 수용과 archive import probe
83 소스·16 모듈도 통과했다. scanner 서명/attestation 및 실제 cluster/host
NRI 수용은 수행하지 않았다.

[CPython 3.12 tarfile 백포트 PR](https://github.com/python/cpython/pull/157454)은
이번 조회 시점에도 열려 있다. 현재 Python 3.12.14 이미지의
`CVE-2026-82049`가 해결됐다고 보지 않는다. 이 응답 파서는 SQLite FTS5,
OpenSSL, Python tarfile 또는 나머지 취약점의 수정·비도달성 증거가 아니다.
first-party license metadata는 여전히 11/15행이며 소유자 정책 결정이 남는다.
공통 `ObservationSourceClient`와 SQLite 보존행의 다른 JSON 읽기 경로는 이번
CLI HTTP 변경 범위 밖이다. [검증 JSON](../evidence/nri-s1-central-response-boundary-2026-09-22.json)에
private 증거·해시·시험을 고정했다.

제품 registry pull digest·target architecture/PSA/RBAC·host NRI socket/journal
영향과 남은 CVE 수정/실제 입력 도달성은 미검증이다. 기존 보존 DB·실제
cluster/host NRI·중앙 회계 변경은 0이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용이다. 다음은 나머지 중앙/보존 입력 경로의 동일 경계와
실제 수정판·license 소유자 결정을 확인한 뒤 별도 승인 범위에서 제품
registry/target 및 S1 canary를 수용 시험한다.
