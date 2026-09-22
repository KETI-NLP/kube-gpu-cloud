# S1 registration 경계 포함 로컬 이미지 재빌드·독립 재스캔 — v0.157

2026-09-22 KST, 기준 `617e08e`, schema057. [v0.156 source 입력 경계](nri-s1-outbox-registration-boundary.md)와
[검증 JSON](../evidence/nri-s1-registration-offline-image-2026-09-22.json)을 따른다.
기존 잠금 wheelhouse와 해시 고정 Bookworm pcre2 패치를 새 private `/tmp` 컨텍스트에
검증·복사한 뒤 `--network none --pull=false`, amd64로 빌드했다. 첫 Docker 명령은
기본 `Dockerfile`을 찾지 못해 종료 코드1이었고 이미지 증거로 쓰지 않았다.
`--file <context>/Containerfile`로 재실행해 로컬 이미지
`sha256:ec3ff1f3b9b8314fde88aec575116f05f45299afecfc8d1056dba0406e214909`를
만들었다. USER `10001:10001`, `RepoDigests=[]`다.

개발 호스트의 private Docker-save 원문을 최종 layer 인벤토리로 접으면 엔트리
7,793개 중 일반 파일 6,108·hardlink 2개다. 설치된 `observation_outbox.py`의
SHA256 `91afe90334459c04bfe50fd4e53b03479cf20d415b4400197ed5b66517c349e0`은
저장소 v0.156 소스와 같고 `strict_json.py`도 일치한다. 비루트·무네트워크·
read-only 일회성 이미지에서 중복 registration 거부도 실행했다. 잠금 패키지
목록은 dpkg 105개·Python 15개다.

고정 Syft 1.52.0을 비루트·무네트워크·read-only로 재실행했다. 최종 일반 파일/
hardlink 6,110개 SHA256과 패키지 105/15개를 독립 SBOM에 모두 대조했다.
Python license 행은 11/15개로 네 first-party 패키지의 정책 결정은 남는다.
같은 고정 Grype 0.119.0/DB v6.1.9의 결과는 275 match row·132 고유 ID,
Critical 10/High 63행이며 v0.154 보고서 `matches` 배열과 정확히 같다.
이 결과는 매치 재현이지 취약점 수정·실제 도달성/위험 수용이 아니다.
scanner 서명/attestation, 완전한 OCI/OS 속성, registry pull digest나 대상
architecture 실행도 증명하지 않는다.

이미지·OCI·Syft·Grype 검증기 관련 64건 통과(경고2), 전체 4,402건은 수집만
했다. 앞선 v0.156 source/outbox 관련 160건 통과와 별도 실행이다. 기존 보존 DB,
실제 cluster/host NRI, managed DB, GPU, 중앙 usage/release·원장·Credit은
접촉/변경하지 않았다. S1은 계속 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3
미수용이다. 다음은 승인된 격리 pilot 대상/registry/managed DB 및 허용 변경
범위, first-party license·Critical/High 위험, PSA/RBAC·host socket/journal·
타 workload 영향을 대조한 뒤 별도 S1 canary와 독립 allocation/fence·정산
수용 시험이다. 현재 다른 H200 context를 임의 대체하지 않는다.
