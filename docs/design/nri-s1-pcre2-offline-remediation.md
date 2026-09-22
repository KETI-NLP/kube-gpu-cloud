# S1 pcre2 고정 보안 수정·오프라인 재빌드/재스캔 — v0.139

2026-09-22 KST. [이전 Grype DB 스캔](nri-s1-independent-grype-scan.md)은 고정 로컬 S1 이미지에서
`libpcre2-8-0=10.42-1`의 High 3건과 Medium 3건을 확인했다.
[Debian 보안 추적기](https://security-tracker.debian.org/tracker/source-package/pcre2)와
[공식 amd64 패키지 페이지](https://packages.debian.org/bookworm/amd64/libpcre2-8-0/download)는
Bookworm security `10.42-1+deb12u1`과 `.deb` SHA256
`81c5502941118a24d47af69a17b8b0b9548d75cc6d72b3eb3fe01047b46fa10e`를 제시한다.
고정 base `python:3.12-slim-bookworm@sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef`
컨테이너의 APT가 서명 검증된 Bookworm security 인덱스에서 같은 버전을 후보로 조회하고
261,352-byte `.deb` 하나를 새 `/tmp`에 받았다. 첫 두 번의 축소 capabilities 시도는 APT의
`_apt` 권한 전환/파일 이동에서 실패했다. 최종 다운로드는 표준 비privileged Docker capabilities,
read-only rootfs와 tmpfs APT state에서 성공했다. 호스트 APT 상태는 바꾸지 않았다.

`deploy/nri-s1/Containerfile`은 정확한 `.deb` 하나를 COPY하고 amd64·SHA256·설치 버전·
`dpkg --audit`를 확인한다. 기존 `uv.lock`과 Python 제3자 wheel 10개/제품 wheel 4개를 유지한다.
`scripts/prepare_nri_s1_image.py`의 `stage_os_patch`는 파일명·크기·SHA256·dpkg Package/Version/
Architecture를 검증해 새 private build context에만 넣고 provenance를 갱신한다.
`scripts/inspect_nri_s1_image.py`는 context hash/patch를 재검사하고 실제 설치된 dpkg 버전을
대조한다. 합성 변조/메타데이터/설치 버전 실패 시험을 추가했다. 현재 patch 파일은 amd64 전용이며
arm64에 그대로 적용하거나 수용하지 않는다. 준비기의 기본 UV 캐시는 저장소의 `.local/uv-cache`로
고정해 읽기 전용 홈 캐시 환경에서도 오프라인 빌드를 반복할 수 있게 했다.

현재 소스·기존 lock wheelhouse·고정 Debian package로 `docker build --network none --pull=false
--platform linux/amd64`를 실행해 로컬 image ID
`sha256:f18dab7dbb317c080de6a29f4db5f188702ccc9809a42fd8ad947eb733f91f92`를 얻었다.
실제 dpkg는 105개 중 pcre2가 `10.42-1+deb12u1`, Python은 15개다. local
`RepoDigests=[]`. 10개 layer 검증 후 최종 엔트리 7,791개(일반 파일 6,106, hardlink 2,
symlink 843, directory 840)다. 원시 private build context는
`/tmp/gpu-nri-s1-context-tk91ck1o`, package는 `/tmp/gpu-s1-pcre2-vlozLm`, 최종 인벤토리/
SBOM/보고서는 `/tmp/gpu-s1-pcre2-scan-VUAHLl`에 보존했다. Docker-save tar SHA256
`51a6f98fbc0c6d3c9233a4768b30d4fe6593fad6efd8f96cea7caee70dbe31ff`은 검사 후
정확한 파일만 제거했다. 다시 생성할 수 있으며 registry manifest digest가 아니다.

고정 Syft v1.52.0의 `all` CycloneDX1.7을 무네트워크 재실행해 dpkg 105·Python 15와 최종
일반 파일/hardlink 6,108개 SHA256 전부를 image 자체 인벤토리와 대조했다. 같은 고정 Grype
v0.119.0/DB v6.1.9(`built=2026-09-22T06:30:41Z`, DB byte SHA256
`0cec2b963a4c348c5a3bb7cc0b5181113b25d85cdb79eb29f1fe4c9f4cec41f2`)로 SBOM을
무네트워크 재스캔했다. 취약점 매칭은 281→275 rows, 고유 ID 138→132, Critical 10→10,
High 66→63, Medium 99→96이다. 사라진 6 rows는 모두 pcre2의
`CVE-2026-86145`, `CVE-2026-89157`, `CVE-2026-89158`, `CVE-2026-89156`,
`CVE-2026-89160`, `CVE-2026-89161`; 신규 매칭은 없다. 이는 **같은 DB의 매칭 차이**이지
취약점 전체 소멸이나 배포 승인 근거가 아니다. 남은 Critical 10/High 63과 Python binary CPE,
네 first-party Python license 정책은 별도 심사 대상이다.

로컬 amd64 Docker build/스캔 이외에 제품 registry push/pull, target node, cluster/host NRI,
기존 보존 DB·중앙 usage/release·원장·Credit 변경은 0이다. package 원본의 APT 서명 사슬과
고정 SHA를 확인했지만 scanner 이미지 서명/attestation, 원본 image의 registry provenance,
전체 OCI/OS 속성/라이선스·노출 분석을 증명하지 않는다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용을 유지한다. [검증 JSON](../evidence/nri-s1-pcre2-offline-remediation-2026-09-22.json)에
실제 로컬 빌드/스캔과 합성 시험을 분리한다.
관련 로컬 회귀 207건 통과(경고 2), 전체 4,275건은 수집만 했고 전체 suite는 실행하지 않았다.

다음은 남은 Critical/High의 matcher·실행 경로/수정 가능성과 Python binary CPE를 개별 triage하고,
first-party license 정책을 결정하는 일이다. 그 뒤 승인된 제품 registry/보존 범위·target pull digest,
PSA/RBAC·host NRI 영향과 별도 실제 canary/반환·정산 수용을 진행한다.
