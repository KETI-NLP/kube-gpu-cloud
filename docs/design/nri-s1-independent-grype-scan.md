# S1 독립 Grype DB 취약점 스캔 — v0.138

2026-09-22 KST. [v0.137 Syft SBOM](nri-s1-independent-syft-sbom.md)의 고정 CycloneDX 1.7
원문 SHA256 `f234db865756cb13224771d2216c9e7a9e5bdfe18ec4101fedd42cd796f305f7`을
독립 취약점 입력으로 사용했다. [Anchore Grype v0.119.0](https://github.com/anchore/grype/releases/tag/v0.119.0)
nonroot linux/amd64 manifest digest
`sha256:06b263f0348d53c5fca19b0e64798247b6e92eed30f642c7cf0680dfdf9d1f44`를
개발 호스트에 pull하고 local image ID
`sha256:099f965cc636a59ef7c807fdbfb49bce689a5b4439a16eb4378087ad6b679c9c`를 확인했다.
digest pin은 scanner 서명·attestation 검증이 아니다.

[Grype DB 문서](https://oss.anchore.com/docs/guides/vulnerability/database/)에 따라 공개 DB만
새 private `/tmp/gpu-s1-grype-6Sxnwg` 캐시에 네트워크로 다운로드했다. 최종 DB schema v6.1.9,
`built=2026-09-22T06:30:41Z`, `valid=true`, SHA256
`0cec2b963a4c348c5a3bb7cc0b5181113b25d85cdb79eb29f1fe4c9f4cec41f2`, 2,245,820,416 byte다.
실제 SBOM 스캔은 이 DB와 SBOM을 read-only bind하고 비루트 UID1000, `--network none`,
read-only rootfs, capabilities ALL drop, no-new-privileges, 4GB memory, 256MB tmpfs에서 했다.
`GRYPE_DB_AUTO_UPDATE=false`, `GRYPE_CHECK_FOR_APP_UPDATE=false`로 외부 조회를 끊었다.
첫 오프라인 스캔은 앱 버전 확인을 시도해 네트워크 오류 로그를 냈으나 exit 0이었다. 위 두 설정을
모두 적용해 오류 없이 재실행한 최종 JSON은 private
`/tmp/gpu-s1-grype-6Sxnwg/report.offline.json`(0600), 1,228,762 byte, SHA256
`4bf175283fc6789bef2f755dfca31d1770f36155e06eabb4baeaeb9aeee8fda7`이다.
원시 SBOM·DB·보고서는 커밋하지 않았다.

`scripts/verify_nri_s1_grype_scan.py`는 세 원문의 exact path/owner-only/일반 파일/해시를 확인하고,
보고서의 Grype 버전·비갱신 설정·기본 4 ignore 외 추가 필터 부재·DB validity/age·source·
매치된 패키지 이름/버전/type의 SBOM 존재를 검사한다. DB 상태는 Grype 출력이며 별도 DB
byte SHA256도 확인한다. 다만 DB feed 자체의 정확성·scanner 서명·SBOM provenance를 독립
증명하는 것은 아니다. 기존 Syft 보고서의 local image ID 비내장 한계도 그대로다.

최종 결과는 281 **match rows**, 고유 취약점 ID 138, 매치 패키지 삼중항 51이다. 심각도별
Critical 10/High 66/Medium 99/Low 10/Negligible 80/Unknown 16이고, fix state는
fixed 22/not-fixed 158/wont-fix 99/unknown 2다. match detail은 중복 세부항목을 포함해
exact-direct 40/exact-indirect 229/CPE 24이므로 281 rows와 합산하지 않는다. 기본 4개
header-package ignore는 Grype 내장값이며, 사용자 추가 ignore/경로 제외/VEX는 없었다.
이는 DB 매칭일 뿐 실제 노출·악용 가능성이나 배포 수용 판정이 아니다.

우선 검토 대상은 고정 이미지의 `libpcre2-8-0=10.42-1`에 대한 High 세 건
(`CVE-2026-86145`, `CVE-2026-89157`, `CVE-2026-89161`)이다. Grype DB는
`10.42-1+deb12u1`을 fixed로 표시하며 [Debian 보안 추적기](https://security-tracker.debian.org/tracker/source-package/pcre2)도
Bookworm security 버전을 별도로 제시한다. 이를 즉시 새 이미지에 적용했다는 뜻은 아니다.
또 하나의 High `CVE-2026-82049`는 SBOM binary `python=3.12.14`의 CPE match로,
DB의 `3.14.0b1` 표시만으로 해당 런타임 업그레이드를 승인할 수 없다. 이 둘 모두
대상 경로/실제 실행·수정 artifact·재스캔으로 심사한다. Critical 10건과 나머지 High 등도
개별 triage가 남아 있다.

제품 registry push/pull, target node, cluster/host NRI, 기존 DB 및 중앙 usage/release·원장·
Credit 변경은 0이다. 새 scanner cache는 개발 호스트 `/tmp`만 차지한다. S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다. [검증 JSON](../evidence/nri-s1-independent-grype-scan-2026-09-22.json)에
합성 실패 시험과 실제 로컬 스캔을 분리한다.

신규 합성 14시험과 S1 관련 회귀 묶음 205시험이 통과했고 경고 2개다. 전체 4,273개는
수집만 했다. 첫 샌드박스 관련 시험의 11개 합성 Unix socket `bind` EPERM은 같은 관련 시험을
허용된 로컬 실행 환경에서 다시 실행해 모두 통과했다. 전체 suite 실행은 아니다.

다음은 고정 이미지의 pcre2 수정판을 lock된 오프라인 빌드 경로에 반영하고 같은 Syft/Grype
검사를 재실행하는 일, Python CPE/critical match의 근거별 triage, 네 first-party Python
license 정책 결정이다. 제품 registry 대상·보존 범위와 PSA/RBAC·host NRI 영향/승인은 별개다.
