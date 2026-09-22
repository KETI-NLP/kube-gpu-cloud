# S1 Kubernetes JSON 경계 변경 이미지 오프라인 재빌드·재스캔 — v0.150

2026-09-22 KST. 기준 commit `38a3b55`의 현재 소스(v0.148 JSON 경계 포함)를 기존
잠금 `uv.lock`, 검증된 제3자 wheel 10개, Bookworm pcre2 보안 `.deb`로 새 private
`/tmp` 컨텍스트에서 빌드했다. 로컬 Docker 빌드는 amd64, `--network none`,
`--pull=false`였다. 새 tag `gpu-platform-nri-s1:local-v0150-json`의 image ID는
`sha256:b0317e050e1f5cc0f64a29a33b6cdab0475d954757bebdae8cc1f28352d4ace5`이고
`RepoDigests=[]`다. 이는 registry manifest/pull digest나 배포 가능성의 증명이 아니다.

이미지 검사기는 전체 패키지 목록을 stdout에 노출하지 않고 새 private `/tmp` 파일로
배출하는 `--packages-output`을 지원한다. 대상 파일은 배타 생성·owner-only mode이며
이미 존재하면 덮어쓰지 않는다. 새 이미지의 dpkg 105개·Python 15개, 사용자
`10001:10001`, 10개 layer를 확인했다. Docker-save의 최종 인벤토리는 7,791개
(일반 파일 6,106·hardlink 2·symlink 843·directory 840)다. v0.145 이미지와
경로 집합은 같고 446개 entry가 바뀌었다: `.pyc` 443개, 설치된
`gpu_platform_agent/kubernetes_http.py` 소스 1개, agent wheel 설치 metadata 2개.
설치 소스 SHA256은 현재 저장소 파일과 일치한다. `.pyc` 변동은 동일 소스 증명이 아니다.

캐시된 digest 고정 Syft 1.52.0·Grype 0.119.0을 비루트·읽기 전용·무네트워크,
capability 제거, host socket/자격 마운트 없이 실행했다. Syft `all` 설정으로
최종 일반 파일/hardlink 6,108개 해시와 dpkg/Python 패키지 수를 독립 대조했다.
Python license metadata는 11/15행으로, 네 first-party 패키지 정책은 미결정이다.
Grype는 기존 해시 고정 DB v6.1.9(생성 2026-09-22 06:30:41Z)를 사용했다.
새 SBOM 입력에 대한 보고서는 275 match row·132 ID, Critical 10/High 63이며
v0.145의 `matches` 원문 배열과 정확히 같다. 처음 Docker archive를 직접 Grype에
입력한 보고서는 같은 match key 수라도 artifact/location 표현이 달라 원문 비교
기준이 아니었다. 처음 Grype cache-dir 누락 시도도 보고서 생성 전에 실패했다.
이 두 시도는 최종 비교 증거에 포함하지 않는다.

새 이미지의 agent/evidence 소스 82개 해시와 canary/identity import 모듈 15개를
archive probe로 다시 확인했다. 활성 import 범위의 직접 archive/프로세스 참조는
없지만, 범위 밖 `node_runtime.py`의 `subprocess` import와 설치된 gzip/perl/tar,
Python tarfile은 그대로다. 동적/native 도달성 및 archive CVE 6건 위험은 미해결이다.
격리 컨테이너에서 Kubernetes JSON 중복 UID·NaN·overflow 숫자를 거부하고 정상
중첩 JSON을 수용했다. 이는 합성 입력 시험이지 실제 NRI/클러스터 신원 검증이 아니다.
동일 DB·패키지 metadata를 근거로 Critical/High 34개 검토 내용도 새 이미지에
재생했지만 위험 수용이나 설치 권한은 생기지 않는다.

관련 로컬 회귀 127건 통과(경고 2), 전체 4,347건은 수집만 했다. 첫 기본 샌드박스
실행은 117건 통과, loopback/socketpair·새 `/tmp` PostgreSQL 차단으로 1건 실패·
9건 오류였고, 허용된 로컬 범위의 동일 선택군 재실행은 전부 통과했다. 스캐너 서명/
attestation, 완전 OCI/OS 속성, 남은 Critical/High 수정·실제 도달성·license 정책,
제품 registry·대상 architecture/PSA/RBAC·host NRI socket/journal 영향은 미검증이다.
개발 호스트 로컬 Docker 외 기존 보존 DB·실제 cluster/host NRI·중앙 usage/release·
원장/Credit 변경은 없다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

[검증 JSON](../evidence/nri-s1-json-offline-rescan-2026-09-22.json)에 해시·private
경로·검사 구성을 고정했다. 다음은 남은 Critical/High의 같은 배포판 수정판과 실제
입력/도달성, first-party license 소유자 결정을 검증하고, 별도 승인 범위의 registry
pull digest·대상 권한/host 영향을 대조하는 일이다.
