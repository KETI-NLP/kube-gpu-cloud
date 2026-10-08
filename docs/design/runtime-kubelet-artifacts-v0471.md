# v0.471 — 같은 release의 frontend ELF를 offline 빌드·capsule·설치기에 연결

기준 `01158b396ef3f0a3efd38d15c73fc5b400652a5c`/schema062.
기존 pilot 보존·독립 신규 설치457의 P1→same P2→P3 기준을 유지한다.
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-kubelet-artifacts-v0471-2026-10-09.json).

## 설치 누락을 기존 도구에서 보정

v470 공식 launcher가 필요한 Go kubelet frontend는 기존 offline pair/capsule에 없었다.
개발 호스트에서 컴파일한 테스트 ELF만으로 실제 설치 경로가 완성됐다고 볼 수 없다.
기존 `build_runtime_daemon_overlay.py`·`prepare_runtime_pilot_inputs.py`·
`install_runtime_pilot_inputs.py`를 확장하고 별도 설치기/회계기를 만들지 않았다.

| 계약 | 고정 산출물·검토 |
| --- | --- |
| 기존 pair v1/capsule v1..v4 | 기존 daemon/shim 두 ELF·기존 파일 집합/명시 prefix 계약 보존 |
| 명시 pair v2 | 같은 original creator overlay·offline dependency graph의 daemon/shim/frontend 세 ELF |
| 명시 capsule v5 | 세 ELF·같은 current source에 일치하는 일곱 wheel·기존 image/dependency/runtime config |

빌드에는 `--original-sandbox-producer --original-creator-custody --kubelet-frontend`
및 `--build-architecture amd64 arm64`를 명시한다. 실제 source overlay를 위한 upstream은
GOMODCACHE 밖의 **분리된 pinned v2@v2.2.3 읽기 사본**이어야 한다. cache/원래 Go manifests를
수정하거나 `go mod tidy`·network download·현재 host runtime을 변경하지 않는다.
새 capsule은 `--profile gpu-platform-runtime-pilot-offline-input-capsule/v5`다.
legacy pair를 v5로, 새 세-ELF pair를 legacy capsule로 조용히 바꾸지 않는다.

## 같은 Python/Go release와 불변 산출물

새 pair는 원래 native Go source/build manifests와 frontend/command/ingress/query/Owned/outcome·
execution/host-runtime의 원래 Python8개 모듈을 고정한다. 각 ELF 빌드 전후 전체 inventory를
재검사하고, 새 capsule의 wheel/current source payload와 비교한다. 새 source를 검사한다고
operator 승인·native/allocation/fence/current 권위가 만들어지는 것은 아니다.

architecture별 artifact attempt marker는 O_EXCL이다. 같은 output의 경쟁 compiler는 한 번만
시도하며 실패/partial ELF·marker·원문을 보존한다. native journal/Unknown의 새 상태 권위가 아니라
build-only 파일 덮어쓰기 방지다. 원래 실패 output을 adopt하거나 자동 retry하지 않는다.

ELF64/little-endian/type/version·amd64 또는 arm64 machine을 빌드·capsule 준비·설치 검토에서 확인한다.
파일 SHA/크기와 current source를 output 소비 전/복사 후 재검사한다. source/ELF/architecture/
profile/required marker 혼합·symlink·callback/추가 권위 필드를 거절한다. 해시는 의미 승인이나 GPU 권위가 아니다.

새 v5도 기존 전체 package payload SHA 기반의 정확한 `/var/lib/gpu-platform/runtime-pilot-…`
prefix를 사용한다. 같은 이름의 기존/부분 설치를 overwrite/adopt하지 않는다. 새 임의 host path,
listener bind/FD provider·source/key/journal/SQL/회계·node primary 전환은 추가하지 않았다.
capsule에는 secret/key0·execution/allocation/fence/GPU bit false다.

## 이번 실제 로컬 산출물과 시험

같은 creator overlay에서 **amd64/arm64 각각 세 ELF, 총6개를 실제 offline 컴파일**했다.
Go의 cache 내부 overlay 금지로 첫 attempt는 ELF 생성 전 실패했다. 그 output/marker/log를 보존하고,
분리된 pinned upstream 사본과 별도 새 output에서 완료했다. 원래 module cache를 고치지 않았다.
actual arm64 node 실행은 아직 아니다. amd64 frontend는 이 실제 pair의 승인 hash를 고정해
원래 product launcher/pidfd/HTTP2·같은 local TEST member의 세 단계에 연결해 시험했다.
native/source/중앙 권한 양성은 TEST이며 actual GPU·physical/fence/정산 권위가 아니다.

현재 source **674개와 일치하는7 wheel**·31 dependency wheel·기존 검증된 amd64 pause image·
새 pair를 기존 공식 도구로 capsule v5에 포장했다. SHA는 검증 자료를 따른다.
143,134,720 bytes·46 regular files·secret/key0이다. 기존 설치기로 새 `/tmp`에 불변 staging하고
전 항목 SHA를 검토했다. 이것은 host prefix 설치/native 기동이 아니다.
공식 `verify_release_install`이 fresh wheel-only environment에서 모듈7 import·콘솔 도움말27·
offline31 dependency/7 product wheel 설치를 수용했다. 로컬 Python은 **3.12.3**이며 actual pilot의
3.12.14 환경 수용이나 새 installed node runtime/RC 수용으로 합산하지 않는다.

최종 관련7파일 **215 수집/실행/통과**(신규32 포함·단일 안정화 실행·fail/error/skip0·50.23초)다.
전체496파일 **13,374 수집만/전수 실행0**·installed node pytest0·PG/API/UoW 실행0이다.
새 /tmp PG parent는 종료 후 empty다. Ruff/format4·scoped mypy3·CRI descriptor·설계/OpenAPI/diff를 확인했다.
기본 mypy가 기존 imported journey7파일에서24 진단을 냈다. 변경3파일은 follow-imports=silent 범위에서
통과했으며 전체 static 성공으로 표시하지 않는다. 초기 helper package 경로 setup18error/5pass와
보정23pass는 최종 수에 합산하지 않는다. SQL/lock63·원본11/frozen45/native64/reader/history/직전 private17을 보존했다.

## 현재 실제 클러스터와 다음 필수 수용

2026-10-08 **17:46:47 UTC** 원래 승인 cluster/주체·두 node UID/boot/helper를 전후 검토했다.
새 제품/scope/Queue UID는 원래 값이고 새 API·worker4개는 각각 ready1·scope Pod0이다.
공식 configz GET2에서 두 node primary는 `unix:///run/k3s/containerd/containerd.sock`,
cgroupDriver=systemd다. 정확한 `gpu-platform-scoped` RuntimeClass는 **Absent**다.
이 결과는 node 장애/GPU 부재·native/fence/physical 권위가 아니다.
조회/self-review만·Pod exec/DB/resource/host/source/credential/GPU 변경0이다. actual 설치457/image/node455는 유지했다.

1. **P1-O3 다음 개발·시험:** 사전 Pod/member 실제 wire·원래 inherited FD provision을 연결한다.
   effective scoped kubelet handler와 현재 route/CNI/NP·두 architecture 노드 실행을 검증한다.
   scoped class 생성만으로 primary→원래 native 연결을 수용하지 않는다. 전역 RKE2/kubelet/containerd
   변경은 private-prefix 승인에서 추정하지 않고 정확한 영향/rollback 범위를 먼저 한정한다.
2. 같은 새 설치 actual GPU/source raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·
   멀티노드→same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

NET_ADMIN/NET_RAW 추가 미답변/적용0·기존 동일 승인 재질문 없음이다. 보존35DB와 기존
pilot/Unknown/source437/S1/PVC는 보존한다. 첫 배포판은 미완료이며 일정/완료율을 확정하지 않는다.
