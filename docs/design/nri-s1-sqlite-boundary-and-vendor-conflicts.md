# S1 이미지의 무해한 FTS5 원장 입력과 공급자 범위 충돌 — v0.146

2026-09-22 KST. [v0.145 재스캔 이미지](nri-s1-outbox-offline-rescan.md)의 정확한
로컬 ID `sha256:be21e41cddab5d8e031d42c9975fad44f6d7920c687d1a951ed786226a1ef2ba`를
사용했다. `scripts/probe_nri_s1_sqlite_boundary.py`는 합성 등록·서명 키를 비루트
일회성 컨테이너의 private tmpfs에만 만들고 정상 outbox를 닫은 뒤 **무해한** FTS5
가상 테이블을 추가한다. 기존 원장의 재개방은 `OutboxSchemaChanged`로 거부됐고
거부 전후 DB SHA256은 같았다. 이미지의 SQLite는 3.40.1, 해당 연결의
`trusted_schema=0`이다. 실행 옵션은 무네트워크·읽기 전용 rootfs·capability 제거·
권한 상승 금지이며 호스트에서 읽기 전용 probe 파일 외 소켓/자격/DB 마운트가 없다.
일회성 DB는 종료 시 삭제된다.

이는 **정상 FTS5 스키마가 outbox의 고정 스키마 계약에 맞지 않음을 확인**한 시험이다.
손상된 FTS5 페이지나 `MATCH`를 만들거나 실행하지 않았다. SQLite가 파일의
`sqlite_schema`를 읽는 단계의 취약 가능성, 같은 UID 경로 교체 경쟁, 공급자
보안 수정 여부는 여전히 미확인이다. [Debian의 CVE-2026-11822](https://security-tracker.debian.org/tracker/CVE-2026-11822)와
[CVE-2026-11824](https://security-tracker.debian.org/tracker/CVE-2026-11824)는
Bookworm SQLite 3.40.1을 vulnerable로 유지한다. 합성 거부를 CVE 수정이나
allocation/fence 권한으로 해석하지 않는다.

같은 이미지의 `dpkg-query`는 `perl-base=5.36.0-7+deb12u3`, `libc6=2.36-9+deb12u14`,
`zlib1g=1:1.2.13.dfsg-1`, `libsqlite3-0=3.40.1-2+deb12u2`를 확인했다.
2026-09-22 08:52 UTC의 공급자 재조회에서 아래 세 충돌은 해소되지 않았다.

| ID | 현재 공식 기록·소스 관찰 | 결론 |
| --- | --- | --- |
| `CVE-2026-13221` | [Debian](https://security-tracker.debian.org/tracker/CVE-2026-13221)은 Bookworm vulnerable인 동시에 문제 변경이 v5.37.10에 도입됐다고 적고, [Perl upstream 이슈](https://github.com/Perl/perl5/issues/23388)는 5.36.0 비영향이라고 적는다. | 공급자 상태와 도입 범위 불일치. pending |
| `CVE-2026-19499` | [Debian](https://security-tracker.debian.org/tracker/CVE-2026-19499)은 Bookworm glibc 2.36 vulnerable이지만 설명은 2.38–2.44를 지목한다. [Bookworm `strfmon_l.c`](https://sources.debian.org/src/glibc/2.36-9%2Bdeb12u14/stdlib/strfmon_l.c/) 원문에는 `memmove` 문자열이 없다. | 관련 파일의 텍스트 관찰만으로 패치/바이너리 범위를 확정할 수 없음. pending |
| `CVE-2026-85091` | [Debian](https://security-tracker.debian.org/tracker/CVE-2026-85091)은 Bookworm zlib 1.2.13 vulnerable이지만 설명은 1.3.1.2–1.3.2의 `gz_vacate()`를 지목한다. [Bookworm `gzwrite.c`](https://sources.debian.org/src/zlib/1%3A1.2.13.dfsg-1/gzwrite.c/) 원문에 `gz_vacate` 문자열은 없다. | 관련 파일의 텍스트 관찰만으로 패치/바이너리 범위를 확정할 수 없음. pending |

세 항목 모두 해당 이미지의 취약점 보고서에서 제외하거나 waiver 처리하지 않았다.
`sources.debian.org` 파일 열람은 이미지의 설치 바이너리와 소스/패치 내용을 byte로
대조한 것이 아니다. Debian 상태 정정 또는 고정 소스·빌드 증거와 소유자 위험 심사가
있어야 판정을 바꿀 수 있다. 네 first-party wheel의 license 정책도 여전히 소유자
결정 전이며 임의로 채우지 않았다.

[검증 JSON](../evidence/nri-s1-sqlite-boundary-vendor-conflicts-2026-09-22.json)은
합성 로컬 probe·이미지 실행·공급자 수동 재조회와 한계를 분리한다. 관련 회귀
86건 통과(경고 2), 전체 4,324건은 수집만 했다. 실제 cluster/host NRI·보존 DB·
중앙 usage/release·원장/Credit 변경은 0이다. S1 `NotReadyForApproval`, P1-O3/V1/V2
미수용이다. 다음은 남은 CVE의 동일 배포판 수정/완화와 실제 입력 경로를 좁히고,
제품 license 소유자 결정 및 승인된 registry/target·PSA/RBAC·host 영향에 대조하는 일이다.
