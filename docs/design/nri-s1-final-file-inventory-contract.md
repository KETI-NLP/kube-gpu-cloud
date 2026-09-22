# S1 고정 로컬 이미지의 최종 파일 인벤토리 — v0.135

2026-09-22 KST. [v0.133 layer 무결성](nri-s1-offline-oci-build-contract.md)의 8개 tar 전체 해시에서
한 단계 더 나아가, 삭제·덮어쓰기 후 남는 **명시적 최종 경로와 일반 파일 내용 해시**를 추적한다.
개발 호스트에는 독립 SBOM scanner가 없고 이 도구 역시 제품 저장소의 자체 구현이므로, SBOM/취약점·
라이선스 검토 또는 registry에서 pull 가능한 artifact 증거로 승격하지 않는다.

`scripts/inspect_nri_s1_final_files.py`는 Docker image ID·OS/amd64·UID10001·entrypoint와
`RepoDigests=[]`를 고정하고, 임시 Docker-save를 기존 검증기로 config SHA256·rootfs diffID·모든
layer 바이트 hash에 대조한 다음 파일 엔트리를 해석한다. [OCI layer 명세](https://github.com/opencontainers/image-spec/blob/main/layer.md)의
일반 whiteout과 opaque whiteout은 하위 layer에만 적용하고, 같은 layer의 추가 경로는 tar 안의
whiteout 순서와 무관하게 보존한다. 같은 경로 중복·상위 경로가 symlink/파일인 자식·잘못된 whiteout,
불가능한 hardlink·특수 파일/경로 이탈은 거절한다. Hardlink는 생성 시점의 대상 내용 해시를 고정하고
symlink는 target 문자열만 기록하며 따라가지 않는다. 기존 파일을 뒤의 비디렉터리 엔트리로 교체하면
그 자식 경로를 제거한다.

고정 로컬 image `sha256:6fc642cdd592f3037bf0e358b0ccf90888bcb98a62ede3c6a82b8a95beab56da`에서
8 layer 재검증 후 최종 명시 엔트리 7,791개(일반 파일 6,106, 디렉터리 840, symlink 843,
hardlink 2)를 얻었다. 정렬된 canonical JSON의 SHA256은
`73d61f533f8e4cb1fc1ce7f0947d4de592028649d65a79141c4d3b552f5b8aec`다.
`--inventory-output`은 소유자 전용인 `/tmp` 하위 디렉터리의 새 파일에만 `O_EXCL`·0600으로 전체 경로/해시를 남기며
기존 파일 덮어쓰기를 거절한다. 실제 파일은 `/tmp/gpu-s1-inventory-ribC75/inventory.json`
(1,144,812 byte, mode0600)에 남겼다. 개발 호스트의 로컬 Docker image만 읽고 컨테이너는
생성·실행하지 않았다.

이 인벤토리는 명시적 tar 엔트리의 최종 경로·파일 byte hash다. 암묵적 디렉터리,
UID/GID·mode·xattr·capability, 패키지 동일성/의존성/라이선스/취약점, 런타임에서의 mount나
실제 target node 파일시스템 상태를 보증하지 않는다. `RepoDigests=[]`, arm64·registry push/pull·
cluster/host NRI·기존 DB·중앙 usage/release/원장/Credit 변경은 0이다. S1 `NotReadyForApproval`,
P1-O3/V1/V2 미수용을 유지한다. [검증 JSON](../evidence/nri-s1-final-file-inventory-2026-09-22.json)에
합성 시험과 실제 로컬 이미지 재검증을 구분했다.

다음은 승인된 registry 대상·권한·보존 정책을 확정한 뒤 pull digest와 독립 전체 OCI/OS SBOM·
취약점/라이선스 분석을 얻는 것이다. PSA 기본값, 정확한 RBAC 주체/권한, NRI socket·journal 및
다른 workload 지연/중단 영향도 별개로 현 승인 범위와 대조해야 한다. server dry-run·canary는
그 뒤의 별도 단계다.
