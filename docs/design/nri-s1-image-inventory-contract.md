# S1 로컬 이미지 설치 패키지 inventory — v0.128

패키지 버전 일치와 컨텍스트 파일 hash만으로 해당 image가 그 컨텍스트에서 만들어졌다는 독립적 provenance를 증명하지 않는다.

2026-09-22. [S1 이미지·토큰 계약](nri-s1-image-token-contract.md)의 lock 의존성 목록은 실제 빌드 이미지의 OS/Python 설치 목록이 아니었다. `scripts/inspect_nri_s1_image.py`는 기존 `/tmp` 빌드 컨텍스트의 파일·lock hash, 고정 Docker image ID·비-root UID·entrypoint·Linux architecture·RootFS layer ID를 확인한다. 태그를 조회한 뒤 컨테이너 실행에는 그 **image ID**만 사용하므로 태그 교체 경합이 설치 목록을 바꾸지 못한다.

검사는 개발 호스트 Docker에서 `--network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 10001:10001`로 두 번만 실행한다. mount 없이 `dpkg-query`의 installed 상태와 Python distribution metadata를 읽고, Python 패키지는 hash-pinned requirements 및 네 workspace wheel 버전에 대조한다. 유일한 추가 패키지 `pip`은 고정 base 이미지에서 온 bootstrap 도구로 따로 inventory에 남긴다. 중복·미설치 OS 상태, 누락/추가·버전 불일치, 컨텍스트 hash·image ID·사용자/entrypoint 오류는 중단한다. 기본 CLI 출력은 원문 대신 개수·정렬 목록의 digest를 내며 `--full`로 목록을 재생성할 수 있다.

현재 로컬 amd64 image ID `sha256:c0597ef030697ede62a3acd195de7d76db8cdc35bb3f9e9148b135674ccf8f0a`에는 dpkg 105개·Python 15개가 확인됐다. 이는 **설치 패키지 metadata inventory**이다. 임의 파일·OCI layer 전체, 바이너리 내 포함 의존성, 취약점, 라이선스, arm64 이미지, registry에서의 실제 pull 가능성은 증명하지 않는다. `RepoDigests=[]`이므로 manifest의 pullable digest로 사용하지 않는다. 이미지와 `/tmp` 컨텍스트는 개발 호스트의 로컬 생성물이며 실제 workstation1/cluster에는 접촉하지 않았다. S1 설치·NRI 등록, allocation/fence/full release와 중앙 회계 승인은 그대로 미수용이다.
