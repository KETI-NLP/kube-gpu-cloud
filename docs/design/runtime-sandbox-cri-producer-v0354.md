# v0.354 — 실제 CRI 생성 지점의 원래 CPU OCI 연결

2026-10-06 KST, 기준 `ad32f73`, DB schema062.
[상태](status.md)/[검증](../evidence/runtime-sandbox-cri-producer-v0354-2026-10-06.json).
실제 pilot 마지막 수용 image는 v0.350/payload235b910이며 이번 native pair는 **미설치**다.
이 변경은 [v0.353 인증 전달](runtime-sandbox-oci-transport-v0353.md)의 실제 호출 지점을 구현한다.

## 계약과 구현

같은 installer-owned enrollment record의 명시적 v2에 `member_sha256`만 추가한다. 기존 wire v1,
legacy record v1의 bytes/기본값과 CID native-launch record는 유지한다. Go는 같은 held record·kernel
peer/pidfd·ELF·현재성을 검사해 member reference를 얻는다. 사용자 annotation·응답·Task/OCI의 값으로
그 기준을 채택하지 않는다. 이 reference는 CPU 선언의 식별자이지 native/OS/allocation/fence 권한이 아니다.
새 listener·key·authority journal·회계기는 없다.

고정 containerd v2.2.3의 `podsandbox.Controller.Start`에 공식 optional v4 build overlay를 연결한다.
원래 creator의 CID/Pod UID·runtime options·ensured image의 program/env/cwd/user/OS/architecture·원래
CNI NetNSPath를 동일 pinned enrollment로 검사한다. 독립 승인 OCI와 program/env/cwd 및 정확히 하나의
network namespace 경로가 같아야 표준 `NewContainerOpts`를 반환한다. private socket 원문은 기존 bounded
채널을 재사용하며 spec/hash/current/CID 검증은 그대로다.

이 호출은 controller의 directory/snapshot/container-store/NewTask 효과보다 앞선다. 바깥
`RunPodSandbox`가 앞서 생성한 **원래 sandbox metadata/lease/CNI**와 container-store 삽입은 구분한다.
일반 runtime은 입력 검사를 시작하기 전에 nil/nil로 반환하고 원래 WithSpec/옵션 순서를 유지한다.
전용 runtime은 같은 approved bytes를 원래 store option으로 공급한다. incoming spec rewrite나 기존
store Spec 수정, default runc fallback은 없다. 이미지의 program 일치는 blob/rootfs 전체 승인이나
GPU allocation 증명이 아니다. 후속 accepted receipt·독립 image/rootfs/native·중앙 current·절대 OS
deadline·sole creator 조건은 모두 기존 경로에서 계속 검사해야 한다.

전용 실패에는 원래 controller의 critical cleanup과 바깥 RunPodSandbox의 자동 CNI teardown/name/
lease/store 삭제를 하지 않는다. metadata 생성 이후의 실패는 기존 CRI store에 Unknown으로 보존한다.
metadata 생성 이전에는 실제 존재하는 name/lease만 보존하고 새 receipt/Unknown 실행을 만들지 않는다.
원래 source/current/journal의 승인된 조사·정리 경로가 후속 처리한다. 보존은 성공·물리 반환·재실행 차단
증명이 아니며 timeout/404/Pod 종료/ACK로 Unknown·Credit·slot을 해제하지 않는다.

## 공식 빌드와 재현

`scripts/build_runtime_daemon_overlay.py --original-sandbox-producer`만 v4를 생성한다. flag 없는 기존
v3는 유지한다. original controller/run과 기존 세 runtime 파일을 exact SHA로 고정한다. 전체 CRI 빌드는
upstream go.mod/go.sum의 exact pin으로 별도 build view를 파생하고 기존 producer sum을 합친다.
원래 Go manifests·uv.lock·module cache source를 편집/tidy하지 않는다. 바뀐 upstream 또는 manifest는
출력 생성 전에 거절한다. 기본 공급 provider를 자동 설치하지 않는다.

실제 컴파일에는 module cache 밖의 **pristine source copy**를 쓴다. Go는 GOMODCACHE 아래의 overlay
replacement를 거절하므로 cache를 --upstream으로 지정한 artifact generation만으로 빌드 수용하지 않는다.
private 신규 output을 지정해 `--build-architecture amd64 arm64`로 같은 overlay의 daemon/shim pair를
GOPROXY=off/GOSUMDB=off/readonly로 빌드한다. partial/실패 artifact는 보존하고 새 output에서 재시도한다.
native package 시험은 기존 `ociproducer/build.mod`와 `-race -p=1`을 사용한다.

## 검증 수준과 영향

실제 두 architecture의 daemon/shim compilation, 원래 helper의 ordinary/opaque-negative 호출,
Go/Python pinned kernel transport와 TEST container store option을 구분해 검증 JSON에 기록한다.
신규 program/env/CNI/user/legacy reference 및 record replacement/closed fields, upstream input 변조와
기존 CID/ACK 유실/metadata restart/32 경쟁·installer/current 회귀를 함께 검사한다. TEST Root/PID1/
native/OS 양성은 실제 권한이 아니다. cross-build는 ARM 실행 수용도 아니다.

실제 cluster/host/node/runtime/helper/RBAC/Secret/PVC/managed DB/GPU 변경은 없다. 로컬 DB는 새 /tmp
fixture만 사용하고 보존35DB를 시작/migrate하지 않는다. SQL001..062/lock·원본11·동결45·역사 raw와
원래 Go manifests를 보존한다. 실제 도입 전에 전용 runtime 대상·host 영향·복구를 현재 승인된 격리
pilot와 대조하며 같은 승인을 반복해서 묻지 않는다. v2 record를 strict v1 loader로 되돌려 읽도록
trim/재서명하지 않는다. 새 record를 읽는 조사/정리 도구를 보존해야 한다.

## 다음 필수 작업

P1-O3의 다음 착수는 **원래 CNI metadata와 승인 image/rootfs를 읽는 실제 sole-creator 설치 입력**이다.
현재 서비스가 요구하는 사전 고정 CNI 경로와 실제 CNI의 생성 시점을 연결해야 한다. 임의 incoming
경로/OCI를 승인값으로 채택하거나 mismatch 거절을 정상 실행 수용으로 표시하지 않는다. 이 artifact를
전용 격리 runtime에 설치해 full CPU/native·absolute OS·단절/전체 manager crash/Root 복원·철회/경쟁/
부하를 수용한다. 실제 GPU allocation/fence/Open·같은 사용자 LWS의 비영 중앙 정산·멀티노드 결과/
진척·ETA·중지/drain → 같은 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정
전체 RC가 남는다. 첫 팀 배포판은 미완료다.
