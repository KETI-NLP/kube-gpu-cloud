# node/CRI 관측 JSON 경계와 재빌드 이미지 — v0.151

2026-09-22 KST, 기준 commit `d6ea544`. v0.150 S1 이미지는 Kubernetes HTTPS 응답의
중복 키·비유한 숫자를 거부했지만, node observer가 받는 bounded `crictl ps`/`inspect`
JSON과 owner-only binding·config·bundle 파일은 기본 `json.loads`로 처리했다.
서로 다른 parser 해석을 허용하는 원문을 signed 관측이나 재검증 입력으로 사용하지
않도록, 기존 Kubernetes 파서를 공통 `strict_json.decode_json`으로 옮겼다.
최대 입력 크기는 기존 `bounded_command`/`private_read`가 유지한다. 공통 파서는
중첩 객체까지 중복 키, `NaN`/`Infinity`, float overflow, 잘못된 UTF-8/JSON을
거부한다. Kubernetes 오류 문구는 유지했다. CRI version의 중복 필드도 네
필수 필드의 고유성 검사로 거부한다.

`collect`에서 모호한 CRI 출력은 기존 실패 관측 `SourceInvalid`로 귀결되며
물리 GPU 반환·allocation/fence 권한을 만들지 않는다. 로컬 binding은 journal
생성 전에, config는 source 연결 전에, bundle은 검증 전에 거부한다. 정상
CRI/Kubernetes·재시작 경로는 그대로다. 합성 CRI `ps`/`inspect` 중복·비유한
숫자·깨진 바이트, duplicate version과 binding/config/bundle 실패 시험을 추가했다.
node/device/checkpoint/Kubernetes/S1 회귀 281건 통과(경고 2), 전체 4,363건은
수집만 했다. 기본 샌드박스의 로컬 TLS loopback 차단으로 한 차례 115건 통과·
1건 실패가 있었고, 허용된 로컬 범위의 동일 관련 선택군은 전부 통과했다.

현재 소스를 잠금 wheelhouse·Bookworm pcre2 `.deb`로 네트워크/pull 없는 amd64
로컬 이미지 `sha256:e994264b1a686ba9913e477f49a57dc5e3c09bbc1efc92d15e9a7877ab41feb5`에
반영했다. `RepoDigests=[]`이다. v0.150 대비 새 parser `.py`/`.pyc` 2경로가
추가됐고 448개 기존 최종 entry가 변경됐다(빌드 `.pyc` 443, agent 소스 3,
설치 metadata 2). agent 소스 4개의 설치 해시는 현재 파일과 일치한다.
독립 Syft는 최종 일반 파일/hardlink 6,110개 해시·dpkg 105·Python 15개를
대조했다. 같은 해시 고정 Grype DB의 275 match row/132 ID(Critical 10/High 63)는
v0.150 `matches` 원문과 같다. 34개 Critical/High 검토 내용은 새 이미지에
재생됐지만 실제 runtime 도달성은 미증명이다. 새 이미지의 archive probe는
first-party 소스 83개·S1 import 모듈 16개를 확인했고 동적/native 도달성은
여전히 미증명이다. 이는 로컬 합성/정적 증거이지 실제 클러스터 시험이 아니다.

같은 배포판 수정판을 임의로 혼합하지 않았다. 조회 시점의 공식 Debian 추적기는
[SQLite FTS5 11822](https://security-tracker.debian.org/tracker/CVE-2026-11822)·
[11824](https://security-tracker.debian.org/tracker/CVE-2026-11824),
[OpenSSL 75803](https://security-tracker.debian.org/tracker/CVE-2026-75803)·
[63076](https://security-tracker.debian.org/tracker/CVE-2026-63076),
[Perl Archive::Tar 42496](https://security-tracker.debian.org/tracker/CVE-2026-42496)의
이미지 내 Bookworm 버전을 취약으로 표시하고, 해당 항목에 Bookworm 수정판을
제시하지 않는다. 이는 **대표 다섯 ID의 공급자 상태 확인**이지 34개 전부의
신규 판정이나 제품 위험 수용이 아니다. 현재 네 first-party wheel의 `pyproject.toml`
에는 제품 license 필드가 없고, 발견된 LICENSE 파일 둘은 evidence 패키지의
포함된 proto 자료에 관한 것이다. 소유자 라이선스 정책 결정 없이 metadata를
추정하거나 채우지 않았다.

[검증 JSON](../evidence/nri-s1-observer-json-boundary-2026-09-22.json)에 빌드·
스캔 해시와 시험을 고정했다. 스캐너 서명/attestation, 완전 OCI/OS 속성,
남은 CVE 수정/실제 도달성·license 정책, 제품 registry pull digest·target
architecture/PSA/RBAC·host NRI socket/journal 영향은 미검증이다. 기존 보존 DB·
실제 cluster/host NRI·중앙 usage/release·원장/Credit 변경은 0이다. S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다. 다음은 34개 중 남은 실제
입력 경로와 같은 배포판 수정 가능성, license 소유자 결정을 확인한 뒤 별도
승인 범위에서 registry/target과 S1 canary를 수용 시험한다.
