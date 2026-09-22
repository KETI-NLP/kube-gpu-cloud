# S1 outbox 변경 이미지의 오프라인 재빌드·독립 재스캔 — v0.145

2026-09-22 KST. [v0.144 SQLite 입력 경계](nri-s1-outbox-input-boundary.md)를
커밋 `0f572ea`의 현재 소스로 반영했다. 기존 잠금 wheelhouse 10개와 고정
Bookworm pcre2 보안 `.deb`, 변경되지 않은 `uv.lock`을 새 private `/tmp` 컨텍스트에
검증·복사한 뒤 로컬 Docker에서 `--network none --pull=false --platform linux/amd64`로
빌드했다. 새 image ID는
`sha256:be21e41cddab5d8e031d42c9975fad44f6d7920c687d1a951ed786226a1ef2ba`,
tag는 `gpu-platform-nri-s1:local-v0145-outbox`, `RepoDigests=[]`다. 이는 로컬
이미지 ID이지 제품 registry manifest/pull digest가 아니다.

기존 검증기에서 새 이미지의 non-root UID10001, entrypoint, 10개 layer, dpkg 105개,
Python 15개, pcre2 `10.42-1+deb12u1`과 잠긴 빌드 컨텍스트 hash를 확인했다.
Docker-save 195,954,688 byte를 추출하지 않고 접은 최종 인벤토리는 7,791개
(일반 파일 6,106·hardlink 2·symlink 843·directory 840)다. 이전 고정 이미지와
같은 경로 집합에서 447개 내용이 달랐다. 변경은 두 agent 소스,
`gpu_platform_agent` 설치 metadata `RECORD`/`direct_url.json` 2개,
빌드 시 생성 `.pyc` 443개다. 새 이미지에 설치된 두 소스의 SHA256은 현재
저장소 파일 해시와 일치한다. `.pyc` byte 변동은 동일성 보증이 아니라 빌드
재현성/metadata 차이로 분류했다.

캐시된 digest 고정 Syft 1.52.0과 Grype 0.119.0을 비루트·읽기 전용 rootfs·
capability 제거·무네트워크·호스트 소켓/자격 마운트 없이 실행했다. Syft `all`
SBOM은 dpkg 105·Python 15 및 최종 일반 파일/hardlink 6,108개 SHA256을 모두
대조했다. Python license row는 여전히 11/15로 first-party 4개 제품 정책 결정이
남는다. Grype는 기존과 같은 byte-hash 고정 DB v6.1.9(2026-09-22 06:30:41Z)를
read-only로 사용했다. 275 match row/고유 ID 132, Critical 10/High 63이며 이전
v0.139 보고서의 `matches` 배열과 정확히 같다. 이는 같은 DB 매칭 결과의
변화가 없다는 뜻이지 34개 Critical/High 위험의 해결·비노출·수용이 아니다.

첫 Syft 실행은 scanner 앱 버전 조회를 네트워크 차단 때문에 실패 로그로 남겨
`SYFT_CHECK_FOR_APP_UPDATE=false`로 재실행했다. 검증기의 고정 컨테이너 입력 경로
`/image.tar`와 DB 경로 `/cache`에 맞지 않은 시도는 사전 검증에서 거부되어,
동일한 이미지·SBOM·DB로 경로를 맞춰 다시 실행했다. 초기 시도 결과는 최종
증거로 사용하지 않는다. 재생성 가능한 임시 Docker-save tar와 초기 스캔 파일 3개는
정확한 `/tmp` 경로에서 제거했고, owner-only 최종 인벤토리·패키지 목록·SBOM·
Grype 보고서는 [검증 JSON](../evidence/nri-s1-outbox-offline-rescan-2026-09-22.json)에
기록한 private `/tmp` 경로에 남겼다.

관련 S1 공급망/outbox/archive/canary 회귀 253건 통과(경고 2), 전체 4,323건은
수집만 했다. 이미지 내부 SQLite 3.40.1에서 새 schema 객체 생성과
`trusted_schema=0`도 무마운트·무네트워크 비루트 컨테이너에서 확인했다.
scanner 서명/attestation, 완전 OCI/OS 속성, 현재 제품 registry·대상 노드/arm64,
PSA/RBAC 및 host NRI socket/journal/타 workload 영향은 미검증이다. 개발 호스트
로컬 Docker 이미지 외 cluster/host NRI·보존 DB·중앙 usage/release·원장/Credit 변경은
없다. S1 `NotReadyForApproval`, P1-O3/V1/V2 미수용이다.

다음은 남은 Critical/High 34 ID의 공급자 소스·수정판/실행 경로 판정과 first-party
license 소유자 결정이다. 이후 승인된 제품 registry/대상/권한·host 영향 범위에서
pull digest와 별도 S1 실제 수용 시험을 진행한다.
