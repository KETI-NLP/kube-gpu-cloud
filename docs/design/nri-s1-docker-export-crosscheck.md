# S1 로컬 layer 인벤토리와 Docker 평탄화 export 대조 — v0.136

2026-09-22 KST. [v0.135 최종 파일 인벤토리](nri-s1-final-file-inventory-contract.md)는
저장소 자체 layer parser 결과였다. 이번에는 동일한 고정 image ID를 Docker engine이 별도로
평탄화한 root filesystem과 경로별 파일 내용·symlink를 대조했다. 이는 자체 parser의 일부
교차검증이지 독립 SBOM scanner, registry digest 또는 target node 증거가 아니다.

개발 호스트 `san-Precision-5820-Tower`의 Docker `default` context가 로컬
`unix:///var/run/docker.sock`이고 daemon/root가 같은 개발 호스트·`/var/lib/docker`임을 확인했다.
이미지 `sha256:6fc642cdd592f3037bf0e358b0ccf90888bcb98a62ede3c6a82b8a95beab56da`는
amd64·`RepoDigests=[]`, 정의된 Volume/ExposedPorts가 없다. [Docker create 계약](https://docs.docker.com/reference/cli/docker/container/create/)에
따라 고정 ID에서 `--pull never --network none --read-only`로 **시작하지 않는** 임시 컨테이너만
만들고, image ID·`created`/not-running·label·mount0를 검사했다. [Docker export 계약](https://docs.docker.com/reference/cli/docker/container/export/)의
평탄화 tar를 private `/tmp` 파일에 기록했다. 컨테이너 실행·클러스터/host NRI 변경은 없다.

`scripts/compare_nri_s1_docker_export.py`는 이전 private canonical 인벤토리의 SHA256·owner-only
일반 파일을 고정하고, export tar도 owner-only·단일 링크·정확한 일반 파일인지 확인한다.
tar를 추출하지 않고 모든 일반 파일/hardlink의 내용 SHA256과 symlink target을 비교한다.
중복·경로 이탈·지원하지 않는 타입·누락/기타 변조는 실패다. 첫 실제 비교에서 Docker가
물질화한 `.dockerenv`, `dev/console`, `etc/hosts` 추가와 `etc/hostname`, `etc/resolv.conf`
대체, `etc/mtab → /proc/mounts` symlink 추가만 달랐다. 비교기는 **이 정확한 경로/타입과
symlink target만** 예외로 보고하고, 다른 차이를 허용하지 않는다. 따라서 실제 일치 결과는
내용 6,106개·symlink 843개이며, 제외 6개는 일치 증거가 아니다. Docker export는 volume
내용을 내보내지 않으므로 이미지에 선언된 volume이 없음을 별도로 확인했다.

최종 코드로 두 번째 실제 export 대조도 통과했다. 두 export tar는 각각 175,800,832 byte였으나
SHA256은 서로 달랐다. Docker가 생성 시 물질화한 경로가 있으므로 export tar 전체 해시를 이미지
고정 digest로 주장하지 않는다. 각 임시 컨테이너는 검증한 정확한 ID만 `docker rm`으로 제거하고,
임시 tar·디렉터리도 지웠다. 같은 이름의 컨테이너가 남지 않았음을 확인했다. 이는 재생성 가능한
개발 호스트 임시 자료의 삭제이며 이전 v0.135 private 인벤토리는 유지했다.

합성 tar 시험은 허용한 runtime 경로와 그 밖의 추가·누락·변조/비정상 경로/출력 파일 권한을
구분한다. 실제 비교 입력 tar의 이미지 출처는 비교기만으로 증명되지 않으며, 위 생성·inspect·
export 절차와 결합해야 한다. Docker engine을 통한 대조도 독립 전체 OCI/OS SBOM, 패키지·
취약점/라이선스 검토, registry pull 가능성이나 arm64/target node 실행을 대체하지 않는다.
PSA·RBAC·host NRI socket/journal/타 workload 영향도 여전히 미검증이다. S1은
`NotReadyForApproval`, P1-O3/V1/V2는 미수용이다. [검증 JSON](../evidence/nri-s1-docker-export-crosscheck-2026-09-22.json)을 따른다.

다음은 승인된 registry 대상/보존 범위에서 실제 pull digest와 독립 scanner의 전체 SBOM·
취약점/라이선스 분석을 확보하고, 정확한 PSA/RBAC·host 영향과 승인 범위를 대조하는 일이다.
server admission과 S1 canary는 그 뒤 별도 범위에서 시험한다.
