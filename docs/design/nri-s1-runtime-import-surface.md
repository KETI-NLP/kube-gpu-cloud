# S1 고정 이미지 import-only 네이티브 라이브러리 확인 — v0.142

2026-09-22 KST. [공급자 상태·버전 충돌 검토](nri-s1-vendor-status-review.md) 뒤, 같은 로컬
amd64 이미지 ID `sha256:f18dab7dbb317c080de6a29f4db5f188702ccc9809a42fd8ad947eb733f91f92`를
다시 확인했다. `RepoDigests=[]`이며 제품 registry/target pull digest는 여전히 없다.

`scripts/probe_nri_s1_runtime_imports.py`는 image inspect의 ID/amd64/Linux/빈 RepoDigests를
검증하고 두 개의 일회성 로컬 컨테이너를 `--pull=never --network none --read-only --cap-drop ALL
--security-opt no-new-privileges --user 10001:10001`로 실행한다. 호스트 마운트나 자격 주입 없이
각 프로세스의 `/proc/self/maps`에서 지정 네이티브 라이브러리 경로만 읽는다. 첫 프로세스는
`gpu_platform_agent.nri_canary` **모듈 import만**, 둘째는 이에 더해 `nri_identity` **모듈 import만**
한다. 실제 CLI `main`, Kubernetes 연결, NRI socket dial, 사용자 workload는 실행하지 않는다.
모든 출력은 잘못된 phase/패키지 경로/누락/이미지 drift를 거부하며 `install_authorized=false`다.

| 단계 | Python 모듈 | 관측된 라이브러리 |
| --- | --- | --- |
| canary 모듈 import | sqlite3=true, ssl=false | libc, libcrypto, libsqlite3, libz |
| identity 포트 import | sqlite3=true, ssl=true | 위 항목과 libssl |

이는 SQLite outbox와 TLS 포트의 로컬 import 경로가 실제 이미지 라이브러리를 적재함을 보여준다.
SQLite [세 ID](https://security-tracker.debian.org/tracker/source-package/sqlite3)나
OpenSSL [네 ID](https://security-tracker.debian.org/tracker/source-package/openssl)의 취약 함수가
호출됐다는 증거는 아니다. zlib 적재도 `CVE-2026-85091`의 문제 함수 실행을 뜻하지 않는다.
Perl·util-linux·gzip 등이 이 두 import 순간 메모리에 없다는 사실 역시 이후 실행/종속성의
비노출 증명이 아니다. `CVE-2026-13221`, `19499`, `85091`의 공급자 상태/영향 버전 충돌은
여전히 미해결이다.

첫 기본 샌드박스에서 Docker socket 접근이 거부되어, 기존 허용 범위의 **로컬 Docker 조회·
무네트워크 일회성 컨테이너**로 실행했다. 새 image build·registry push/pull·host mount·cluster
API·NRI 등록·보존 DB/중앙 회계 변경은 없다. [검증 JSON](../evidence/nri-s1-runtime-import-surface-2026-09-22.json)은
두 실제 단계와 합성 drift 시험을 분리한다. 관련 로컬 회귀 295건 통과(경고 2), 전체 4,305건은
수집만 했다. S1은 `NotReadyForApproval`, P1-O3/V1/V2 및 P2-D1/P3 수용은 불변이다.

다음은 34개 CVE의 실제 취약 함수·입력 경로/같은 배포판 수정 가능성을 개별 확인하고
3개 버전 충돌을 공급자 근거로 해소하는 일이다. 네 first-party wheel의 제품 라이선스 정책도
소유자 결정이 필요하다. 이후 승인 범위의 registry/target/PSA/RBAC·host NRI 영향 검증을 한다.
