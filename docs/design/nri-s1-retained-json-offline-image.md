# S1 보존 JSON 경계 포함 오프라인 이미지 — v0.154

2026-09-22 KST. 기준 commit `664251c`의 [보존행·source 응답 경계](nri-s1-retained-source-json-boundary.md)를
잠금 `uv.lock`과 기존 해시 검증 wheelhouse·Bookworm pcre2 보안 패치로 새 private `/tmp`
컨텍스트에서 빌드했다. 개발 호스트의 `amd64` 로컬 Docker에서 `--network none
--pull=false`로 만든 이미지 `gpu-platform-nri-s1:local-v0154-source-json`의 ID는
`sha256:b4ae06497f1426239dfc64493d0573df75866334dce1e67fc1d57e0813b87722`다.
`RepoDigests=[]`이며 registry pull digest나 대상 노드 실행 증거가 아니다.

이미지 검사기의 잠금 컨텍스트·패키지 대조는 dpkg 105개/Python 15개, USER
`10001:10001`을 확인했다. 최종 layer 인벤토리는 7,793개 엔트리 중 일반 파일
6,108·hardlink 2개였다. 설치된 agent의 `observation_outbox.py`,
`observation_archive.py`, `strict_json.py` 세 소스 SHA256이 현재 저장소와 일치한다.
`gpu_platform_client`는 이 S1 이미지에 설치되지 않는다. v0.153의 공용
`ObservationSourceClient` 변경은 별도 client 배포 경로이며 이미지 반영으로 주장하지 않는다.

digest 고정 Syft 1.52.0을 비루트·무네트워크·read-only로 실행해 최종 일반 파일/
hardlink 해시 6,110개를 자체 인벤토리와 전부 대조했다. Syft의 dpkg 105·Python
15개 이름/버전도 로컬 패키지 실측과 일치했다. Python license metadata는 11/15행으로
네 first-party 패키지의 정책 결정은 남는다. 같은 고정 Grype 0.119.0/DB v6.1.9의
보고서는 275 match row·132 고유 ID, Critical 10/High 63행이다. 이전 v0.152
보고서의 `matches` 전체 정렬 원문 hash와 같다. 스캔은 실제 취약 함수 도달성·
위험 수용이나 scanner 서명/attestation, 완전 OCI/OS 속성의 독립 증명이 아니다.

처음 Syft 실행은 무네트워크에서 앱 버전 조회를 시도했으나 결과를 최종 증거로 쓰지
않았다. 자동 업데이트를 끄고 재실행한 첫 SBOM도 검증기 고정 경로 `/image.tar`와
다른 메타데이터 이름으로 거부돼, 읽기 전용 마운트 이름을 바로잡아 다시 검사했다.
Grype도 최초 DB mount가 검증기 고정 `/cache`와 달라 거부됐고, 같은 DB를 올바른
경로로 재실행했다. 실패한 중간 파일은 승인 근거가 아니다. 최종 고정 SBOM·보고서
검증은 통과했다. 격리 이미지의 파서는 정상 보존 JSON 1건 수용, 중복 키·NaN·
float overflow 3건 거부를 확인했다. 이는 합성 입력 시험이다.

관련 이미지/스캐너/outbox 회귀 115건 통과(경고 2), 전체 4,394건은 수집만 했다.
실제 cluster/host NRI·기존 보존 DB·중앙 usage/release·원장·Credit 변경은 없다.
registry 게시/대상 architecture·PSA/RBAC·host 영향 검증도 없다. S1
`NotReadyForApproval`, P1-O3/V1/V2 미수용이다. [검증 JSON](../evidence/nri-s1-retained-json-offline-image-2026-09-22.json)에
private 산출물 해시와 실패/성공 경로를 구분했다.

다음 필수 단계는 승인된 registry/대상/보존 범위와 CVE·license 판정, 정확한
PSA/RBAC·host socket/journal·타 workload 영향 검토다. 그 뒤 별도 허용 범위에서
S1 canary를 시험하고, P1-O3의 독립 allocation/fence source와 실제 GPU 반환·
중앙 정산을 수용해야 한다. 로컬 이미지 재빌드만으로 그 순서를 건너뛰지 않는다.
