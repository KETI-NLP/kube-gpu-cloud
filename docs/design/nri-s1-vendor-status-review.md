# S1 취약점 공급자 상태·버전 범위 교차검토 — v0.141

2026-09-22 KST. [v0.140 검토 대기열](nri-s1-vulnerability-review-queue.md)의 고정 SBOM·Grype
보고서·DB를 그대로 사용했다. [34개 항목별 스냅샷](../evidence/nri-s1-vendor-status-snapshot-2026-09-22.json)은
공식 Debian Security Tracker의 Bookworm 열 33건과 [CPython 보안 공지](https://mail.python.org/archives/list/security-announce%40python.org/thread/EFJWGAZJA56AKSBR2WHMHQZO7RRLZPRH/) 1건을
2026-09-22에 읽어 옮긴 **시점 한정 기록**이다. 별도 서명된 공급자 증명이나 취약점 비노출 판정이 아니다.
검증기 `scripts/verify_nri_s1_vendor_status.py`는 세 원시 파일의 private hash·source identity
검사를 재사용하고, Grype 34 ID와 스냅샷을 누락/중복 없이 대조한다. Syft의 dpkg
`syft:metadata:source`로 여러 바이너리 패키지의 단일 소스 소유를 확인한다. 같은 이름·버전의
SBOM binary component가 여럿 있는 경우 source가 일치할 때만 허용한다. 소스·상태·충돌 표식이
어긋나거나 `fixed`/waiver 필드가 들어오면 중단한다. 모든 결과는 여전히 `pending`이며 승인 필드는
`false`다. 이 검증기는 웹 페이지 내용을 다시 가져와 독립 확인하지 않으므로 실제 승인 전에 갱신해야 한다.

| 공식 소스 추적기 | ID 수 | Bookworm 기록 |
| --- | ---: | --- |
| [libtasn1-6](https://security-tracker.debian.org/tracker/source-package/libtasn1-6) | 1 | vulnerable (no DSA) |
| [ncurses](https://security-tracker.debian.org/tracker/source-package/ncurses) | 1 | vulnerable (no DSA) |
| [sqlite3](https://security-tracker.debian.org/tracker/source-package/sqlite3) | 3 | vulnerable (no DSA/postponed) |
| [perl](https://security-tracker.debian.org/tracker/source-package/perl) | 12 | vulnerable (일부 no DSA/postponed) |
| [glibc](https://security-tracker.debian.org/tracker/source-package/glibc) | 4 | vulnerable (no DSA/postponed) |
| [gzip](https://security-tracker.debian.org/tracker/source-package/gzip) | 1 | vulnerable (no DSA, postponed) |
| [acl](https://security-tracker.debian.org/tracker/source-package/acl) | 2 | vulnerable (no DSA, postponed) |
| [openssl](https://security-tracker.debian.org/tracker/source-package/openssl) | 4 | vulnerable |
| [util-linux](https://security-tracker.debian.org/tracker/source-package/util-linux) | 4 | vulnerable |
| [zlib](https://security-tracker.debian.org/tracker/source-package/zlib) | 1 | vulnerable |

Debian 33건 가운데 단순 `vulnerable` 17, `vulnerable (no DSA)` 7, `vulnerable (no DSA,
postponed)` 9이고 CPython advisory 영향을 받는 CPE 1건이다. `no DSA`/`postponed`는 제품의
waiver나 안전 판정이 아니다. 세 건은 추적기 상태와 공개 설명의 버전 범위가 충돌한다.

- [CVE-2026-13221](https://security-tracker.debian.org/tracker/CVE-2026-13221): Bookworm Perl
  5.36.0을 취약으로 적었으나 추적기 메모는 문제 코드가 5.37.10에 도입됐다고 적는다.
  [upstream Perl 이슈](https://github.com/Perl/perl5/issues/23388)는 5.36.0 비영향을 명시한다.
- [CVE-2026-19499](https://security-tracker.debian.org/tracker/CVE-2026-19499): 설명은 glibc
  2.38–2.44에 영향을 준다고 하지만 Bookworm 2.36.0을 취약으로 표기한다.
- [CVE-2026-85091](https://security-tracker.debian.org/tracker/CVE-2026-85091): 설명은 zlib
  1.3.1.2–1.3.2를 지목하지만 Bookworm 1.2.13을 취약으로 표기한다.

이 셋을 스캐너 허위 양성으로 자동 제외하지 않는다. 예를 들어
[libtasn1-6 upstream advisory](https://gitlab.com/gnutls/libtasn1/-/raw/master/doc/security/CVE-2025-13151.md)는
한 CVE 설명에 v4.20.0이 언급돼도 실제 영향은 4.21.0 이전 모든 배포판이라고 명시한다.
버전 문구만으로 재단할 수 없으며 Debian·upstream 확인과 재현 가능한 코드/빌드 근거가 필요하다.

S1의 실제 진입점 `gpu-platform-nri-canary`는 `observation_outbox.py`의 SQLite 원장과
`kubernetes_http.py`의 TLS 연결을 사용한다. 따라서 SQLite/OpenSSL 계열을 단순히 “설치만 됨”으로
면제할 수 없다. 반대로 패키지에 포함된 Perl, mount, gzip 등의 위험 함수에 사용자 입력이
도달하는지는 아직 증명하지 못했다. 실행 파일 목록·정적 import 부재도 비노출 증명이 아니다.
CPython tarfile CPE의 제안 버전 `3.14.0b1`은 현 3.12 이미지의 안전한 수정 지시가 아니다.

네 first-party wheel은 SBOM license metadata와 해당 `pyproject.toml`의 `license` 필드가 없고
저장소 최상위 LICENSE/COPYING도 없다. 두 proto 하위 LICENSE 파일은 그 코드의 조건일 뿐
제품 전체 라이선스 결정을 대체하지 않는다. 소유자가 배포 조건을 정하고 법적 검토 뒤 wheel metadata와
artifact에 반영·재빌드해야 한다. 정책을 추정해 채우지 않았다.

[검증 JSON](../evidence/nri-s1-vendor-status-review-2026-09-22.json)은 실제 원시 재대조와 합성
누락/중복/변조 시험을 분리한다. 다음은 위 충돌 3건의 공급자 회신/패치 범위 확인, 나머지 31건의
취약 함수·입력 경로·동일 배포판 수정판/완화 증거, 제품 라이선스 결정이다. 이후 정확한 승인 범위의
registry·target/PSA/RBAC·host 영향 검증으로 넘어간다. S1은 `NotReadyForApproval`,
P1-O3/V1/V2 및 P2-D1/P3 수용은 불변이다.
