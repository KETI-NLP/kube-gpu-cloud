# S1 독립 Syft 패키지·전체 일반 파일 해시 대조 — v0.137

2026-09-22 KST. [v0.136 Docker 평탄화 대조](nri-s1-docker-export-crosscheck.md)에 이어,
저장소 밖 독립 도구인 [Anchore Syft v1.52.0](https://github.com/anchore/syft/releases/tag/v1.52.0)을
고정 GHCR digest `sha256:8b1c0cdeaa859b4553a1f499ef30f5173f5b4deb0f6e7ce5849632c7ac4b9c1b`로
개발 호스트에 pull했다. scanner image는 linux/amd64·nonroot이고 `RepoDigests`가 이 digest를
포함했다. 서명/attestation 검증은 하지 않았으므로 공식 digest pin과 공급망 서명 검증을 구분한다.
제품 image 자체는 여전히 로컬 ID
`sha256:6fc642cdd592f3037bf0e358b0ccf90888bcb98a62ede3c6a82b8a95beab56da`, `RepoDigests=[]`다.

제품 Docker-save archive SHA256
`16e2757ac5689f96e1b2b049f62a8135db960ee5d256cf7a0a2f0dea29754aa8`을 private `/tmp`에 만들고,
Syft를 비루트 UID1000·`--network none --read-only --cap-drop ALL --security-opt no-new-privileges`
와 읽기 전용 archive bind만으로 실행했다. 첫 실행은 128MB tmpfs 부족으로 결과 0바이트에서 실패했고
컨테이너는 `--rm`으로 정리됐다. 1GB tmpfs/3GB 메모리 상한 재시도는 CycloneDX1.7 SBOM을 생성했다.
초기 기본값은 파일 해시 3,270개만 포함한다. [Syft 파일 선택 문서](https://oss.anchore.com/docs/guides/sbom/file-selection/)대로
`SYFT_FILE_METADATA_SELECTION=all`로 재스캔하니 파일 component 6,108개를 생성했다.

`scripts/verify_nri_s1_syft_sbom.py`는 private JSON 각각의 SHA256·owner-only 일반 파일을 확인하고
SBOM의 Syft 버전/형식, dpkg·Python 이름/버전을 실제 고정 image에서 재조회한 목록과 대조한다.
독립 Syft는 dpkg 105개·Python 15개를 모두 같은 이름·버전으로 찾았고, `all` SBOM의 일반 파일·
hardlink SHA256 6,108개는 [v0.135 자체 인벤토리](nri-s1-final-file-inventory-contract.md)의
같은 경로/내용과 모두 일치했다. 기본값 SBOM은 2,838개를 빠뜨렸다는 실패 경계도 보존한다.
`all` SBOM 2,046,237 byte의 SHA256은
`f234db865756cb13224771d2216c9e7a9e5bdfe18ec4101fedd42cd796f305f7`이고
`/tmp/gpu-s1-syft-2ILZbL/sbom.all-files.cdx.json`(0600)에 남겼다. 원시 SBOM은 커밋하지 않았다.

이 결과는 **독립 도구의 패키지 목록과 최종 일반 파일·hardlink 내용 해시 전수 대조**다.
Syft SBOM 자체의 `metadata.component.version`은 제품 로컬 image ID가 아니므로 SBOM 파일만으로
image provenance를 증명할 수 없고, 별도로 기록한 고정 archive/save/실행 절차에 의존한다.
최종 symlink 843개는 v0.136 Docker export에서 target을 대조했지만 CycloneDX file component
6,108개에는 포함되지 않는다. UID/GID·mode·xattr/capability, 임베디드 바이너리 구성이나 scanner의
완전성은 검증하지 않았으므로 완전 OCI/OS SBOM 수용으로 표시하지 않는다. Syft의 package license
항목은 dpkg 105/105, Python 11/15에 있었지만 네 개의 first-party `gpu-platform-*`에는 없고,
표기된 license의 적법성도 심사하지 않았다. 취약점 DB 스캔/판정은 0이다.

scanner image는 개발 호스트 캐시에 남겼다. 일회성 scanner 컨테이너와 재생성 가능한 194MB
Docker-save archive/첫 실패의 0바이트 파일은 제거했고 private SBOM·패키지 대조 JSON만 유지했다.
제품 registry push/pull, arm64/target 실행, cluster/host NRI, 기존 DB·중앙 usage/release·원장·
Credit 변경은 0이다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용을 유지한다.
[검증 JSON](../evidence/nri-s1-independent-syft-sbom-2026-09-22.json)에 합성 실패 시험과 실제
로컬 스캔을 분리했다.

다음은 네 first-party 패키지의 license 정책 결정과 독립 취약점 scanner/DB 시점·예외 심사,
승인된 제품 registry의 pull digest/대상 아키텍처 검증이다. 정확한 PSA/RBAC·host NRI 영향도 별개다.
