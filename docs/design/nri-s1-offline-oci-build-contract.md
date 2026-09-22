# S1 현재 소스의 오프라인 amd64 이미지·layer 무결성 — v0.133

2026-09-22 KST. [이전 패키지 inventory](nri-s1-image-inventory-contract.md)는 v0.128의 로컬
이미지에 대한 시점 증거였다. 그 뒤 agent reviewer가 변경돼 해당 image ID를 현재 소스의 artifact로
재사용할 수 없다. 이번 묶음은 공급망 선행 조건을 로컬에서 재검증하되 S1 설치·registry 배포 권한은 만들지
않는다.

첫 현재 소스 빌드는 `--network none`에서 `annotated-types` wheel 부재로 실패했다. 기존 컨텍스트는
제품 wheel 4개만 포함하고 제3자 requirements를 빌드 안에서 외부 index로 해결하도록 남겨두었기
때문이다. `Containerfile`은 이제 `COPY deps/`와 `pip --no-index --find-links=/tmp/deps --require-hashes`
를 강제한다. `prepare_nri_s1_image.stage_dependencies`는 `uv.lock`에서 내보낸 pinned requirements의
패키지 이름·버전·허용 SHA256과 wheelhouse를 일대일 대조하고, 누락·추가·변조를 거절해 파일 hash를
컨텍스트 provenance에 추가하고 `offline_wheelhouse_verified`를 true로 바꾼다. `prepare()`만 실행한
빈 `deps/` 컨텍스트는 이 값이 false이고 안전하게 빌드 실패한다.
이번 amd64 wheel 10개는 공개 PyPI에서 pip `--require-hashes --only-binary=:all: --no-deps`로
`/tmp`에 다운로드했다. [pip download 계약](https://pip.pypa.io/en/stable/cli/pip_download/)과
[hash 검증 계약](https://pip.pypa.io/en/stable/topics/secure-installs/)을 따른다. arm64 wheel 선택은
이번 amd64 wheelhouse로 검증하지 않았다.

현재 소스·고정 base·잠긴 10개 제3자 wheel·4개 workspace wheel로 `docker build --network none
--pull=false`가 성공했다. 로컬 amd64 ID는
`sha256:6fc642cdd592f3037bf0e358b0ccf90888bcb98a62ede3c6a82b8a95beab56da`다.
기존 패키지 inventory가 dpkg 105개·Python 15개 및 컨텍스트 hash를 다시 대조했다.
`inspect_nri_s1_oci_layers.py`는 정확한 image ID의 Docker-save archive에서 config SHA256과
config 내부 rootfs diffID, 8개 layer의 전체 tar 바이트 SHA256을 대조하고 7,900개 layer member를
추출 없이 센다. 중복 archive member·경로 이탈·config/layer 변조·크기 상한 위반은 거절한다.
출력은 파일 경로나 원본 archive가 아닌 hash·개수만 담으며 임시 archive는 `/tmp` 실행 종료 시 제거한다.

이는 **로컬 config/layer 바이트 무결성·패키지 inventory**이다. layer member 수는 최종 overlay
filesystem의 파일별 SBOM, 패키지/라이선스/취약점 분석이나 image가 특정 build context에서 만들어졌다는
독립 provenance가 아니다. 독립 scanner는 개발 호스트에 없고 local image의 `RepoDigests=[]`다.
registry에 게시·원격 pull, arm64·workstation1 실행, 현재 PSA 기본값/RBAC·host socket/journal/타
workload 영향은 검증하지 않았다. 로컬 Docker image만 새로 생성했고 cluster/host NRI/기존 DB/중앙
usage·release/원장/Credit 변경은 0이다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용을 유지한다.

[검증 JSON](../evidence/nri-s1-offline-oci-build-2026-09-22.json)에 실제 로컬 빌드와 합성 부정
시험을 분리했다. 다음은 배포 registry/권한/retention을 확정해 정확한 pull digest와 독립 전체 OCI·OS
SBOM을 확보하고, 별개로 PSA 기본값/RBAC·host 범위와 승인 영향을 검토하는 것이다. 새 registry 게시나
server CREATE dry-run은 이 로컬 빌드로 자동 승인되지 않는다.
