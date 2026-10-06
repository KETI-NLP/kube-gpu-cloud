# v0.355 — 원래 CRI CNI의 생성 시점과 설치 입력 연결

2026-10-06 KST, 기준 `b77c1ff`, DB schema062.
[상태](status.md)/[검증](../evidence/runtime-sandbox-cni-v0355-2026-10-06.json).
제품 pilot image는 v0.350/payload235b910이며 새 runtime은 아직 설치하지 않았다.

## 해결한 생성 순서

원래 containerd v2.2.3의 RunPodSandbox는 CID와 sandbox metadata를 만든 뒤 CNI netns를 생성한다.
원래 NetNSPath를 SandboxStore extension에 갱신한 뒤 podsandbox Controller.Start를 호출한다.
설치자가 CID 이전에 그 임의 leaf 경로를 요구하면 정상 생성이 순환한다. 따라서 설치 정책과 원래
runtime metadata를 구분한다. 사용자 OCI/annotation에서 경로를 채택하거나 namespace를 새로 만들지 않는다.

설치자는 `OriginalSandboxCNI`에 member SHA와 정확한 canonical CNI 부모·원래 device/inode/owner/mode
pin을 선언한다. 같은 CPU source plan의 최초 original-oci 요청에서 **인증된 원래 daemon**이 실제
SandboxStore의 닫힌 9필드 metadata를 보낸다. k8s.io/CID/전용 runtime/Pod namespace·UID/원문 store
hash를 대조하고, 같은 creator lease·현재 중앙 preparation 아래에서 부모의 직접 자식 하나에 결합한다.
실제 kernel NS_GET_NSTYPE=CLONE_NEWNET과 FD/path의 inode/owner/mode를 계속 대조한다.

FD를 보유하는 것은 namespace metadata custody이지 allocation/fence/native/OS 권한이 아니다.
bind는 첫 namespace I/O 전에 CID/metadata를 소비한다. 실패 뒤 다른 경로·CID·inode로 재시도하거나
새 namespace incarnation을 채택하지 않는다. 동일 CID/원문/현재 pin만 재전송할 수 있다. 같은 retained
plan의 metadata worker 재시작은 허용하나 전체 owner 손실 뒤 NewAdmission 재채택은 허용하지 않는다.
close는 자기 프로세스의 metadata FD만 닫는다. namespace 진입·unmount·GPU 반환·Unknown 해제는 없다.

## 기존 경로 연결과 호환

기존 enrollment listener/wire v1·installer record v2를 그대로 쓴다. original-oci의 명시 CPU 요청만
optional `original_network`를 받으며 null/추가 필드/외부 origin은 거절한다. 새 listener/key/authority
journal/회계기를 만들지 않는다. legacy 고정 문자열 CNI와 기존 request/reply bytes·기본 overlay v3는
유지한다. 명시 optional v4 overlay의 실제 caller만 원래 `c.client.SandboxStore()`를 공급한다.
새 caller/CNI 정책은 같은 최신 Python installer와 함께 설치한다. 이전 strict reader가 새 metadata를
받아들이도록 원문을 trim/재서명하거나 legacy 요청으로 fallback하지 않는다. readonly 부모 pin에는
기존 `BundleParentPin`을 이 명시 CNI 역할로 재사용하며 private listener/leaf 조건은 유지한다.

Go `FetchOriginalSandboxFromStore`는 원래 sandbox record의 runtime options·podsandbox·Spec 미삽입·
versioned CRI metadata를 검사한다. labels/timestamps/extensions를 포함한 원래 record의 identity를
해시하고 같은 pinned enrollment 전후에 다시 읽어 변경을 거절한다. 실제 ensured image program/env/
cwd와 CNI가 승인 OCI와 일치해야 기존 NewContainerOpts를 반환한다. 원래 accepted post-store receipt,
image blob/rootfs·shim/native·현재 중앙 권한·독립 absolute OS·sole creator의 후속 검사는 그대로다.

`SandboxOCIApproval`은 CID가 정해진 뒤 그 한 경로를 같은 renderer에 사용한다. launch/capture는
accepted CID에 결합된 **문자열 경로**만 기존 설치자에 전달한다. incoming OCI를 승인값으로 쓰지
않으며 canonical Spec의 기대 hash·원래 receipt·CAS/current/원자 회계·감사를 유지한다.

## 실제 설치 범위와 남은 필수 작업

부모는 symlink 없는 canonical 경로여야 한다. 전용 isolated daemon에는 upstream의
`netns_mounts_under_state_dir=true`를 명시하고 그 private state/netns 부모를 설치자가 pin한다.
기존 `/var/run` alias를 따라가거나 ordinary containerd의 설정/노드 전체 CNI 부모를 변경하지 않는다.
전용 daemon/socket/root/state·shim/installer/source/control·동일 image content/rootfs를 설치하는
구체적 영향과 복구는 이미 승인된 격리 pilot의 현재 host 범위와 대조해 진행한다. 같은 승인을 반복하지 않는다.

이번 actual 작업은 현재 pilot identity/Ready/image의 읽기 전용 대조뿐이다. TEST 양성은 원래 store와
namespace type의 명시 double이며 실제 allocation/fence/CPU/GPU 수용이 아니다. 실제 Linux kernel의
namespace type 읽기·일반 파일 거절, Go/Python pinned peer transport, original helper 호출, offline
daemon/shim cross-build도 실제 설치/ARM 실행과 구분한다. 관련 시험의 정확한 수집/실행/통과·초기 실패와
최종 고정 소스·원래 terminal은 검증 자료에 기록한다. 전체 collection은 RC 실행으로 올리지 않는다.

다음 P1-O3은 **전용 runtime의 동일 승인 image/content/rootfs와 concrete sole-creator 설치**다.
우선 full CPU/native·absolute OS·client/agent 단절·전체 manager crash/Root 복원·철회/경쟁/부하를
수용한다. 이어 실제 GPU allocation/fence/Open·같은 사용자 LWS 비영 중앙 정산·멀티노드 결과/진척·ETA/
중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제 장애/복구/RPO/RTO·고정 전체 RC다.
SQL001..062/uv.lock·원본11·동결45·원래 Go manifests/history와 보존35DB를 보존한다. 첫 팀 배포판은 미완료다.
