# v0.320 — 원래 rootfs mount 뒤의 인증된 최초 실행 준비

2026-10-05 KST, 기준 `a8447e5`, DB schema062.
[검증 기록](../evidence/runtime-cri-mount-inputs-v0320-2026-10-05.json)을 함께 읽는다.

## 확인한 실제 생성 순서와 보정

고정 containerd v2.2.3의 daemon `TaskManager.Create`는 NewBundle→mount.Manager.Activate→System mounts
공급→원래 shim 시작→Task.Create 순서다. **Activate의 System 목록은 최종 shim mount 입력이지 bundle/rootfs가
이미 mounted 됐다는 증거가 아니다.** 원래 shim Task.Create는 container map mutex를 잡고 runc.NewContainer를
호출하며, NewContainer는 mount.All 뒤에 init을 만들고 BinaryName의 Create를 호출한다.

따라서 기존 v0319의 이미 unpacked/mounted root 입력 검증을 pre-Task.Create hook에서 호출하면 빈 rootfs를
검증하는 선행 조건 오류가 생긴다. mount를 별도로 복제하거나 이미지 검증을 없애지 않는다.

```text
원래 daemon/creator: System mounts·독립 승인 요청 공급 / 중앙 원래 program 고정
원래 pre-Create:     origin·listener·first authorizer 보존 (rootfs 검증/lease 보유 대기 없음)
원래 shim:          mount.All → BinaryName
같은 owner worker:  held kernel caller 인증 → image/program 재검증 → 기존 handoff/factory/claim
```

실제 daemon 공급 port·설치 조립은 아직 미완료다. 위 source 순서와 로컬 제어 연결 증거를 실제 containerd mount/
sole creator/GPU 수용으로 올리지 않는다.

## 계약과 기존 경로 연결

`runtime_cri_mount_inputs.capture`는 같은 원래 creator lease/current/bundle pin·중앙 `RuntimePermissionRemote`로
원래 program을 고정한다. future rootfs를 읽거나 mount하지 않는다. archive는 기존 ImageRootfs의 regular/single-link/
size 한도에 맞춰 pin을 잡으며 모든 I/O 전후 같은 file identity를 확인한다. 데이터 archive의 추가 permission 제한은
새로 만들지 않는다. program의 private argv/env는 repr에 드러나지 않는다. typed class/intent-v2/spec=0·현재 시작 창과
원래 신원은 필수다. sandbox/legacy/warm claim/누락 provider로 fallback하지 않는다.

`DeferredCRIInputs`는 target/program/원래 archive/bundle/remote/lease/current/clock/process를 동결한다.
원래 handoff/factory와 동일한 객체·pin·lease·current/remote/clock을 요구하며 program/image를 별도로 shadow할 수 없다.
network argv/request가 plan, 이미지 이름, root 경로 또는 provider를 선택하지 않는다.

기존 `PreCreateControl`→`precreate_scope`→`CRIFirstCreateAuthorizer`가 **선택적인 설치 입력** input_plan을 전달한다.
이미 검증된 rootfs를 공급하는 기존 handoff는 그대로다. plan을 제공한 경로는 타입/원래 policy 입력을 검사하며
None/default 양성 provider나 최초 incoming 요청 채택으로 대체하지 않는다.

같은 first authorizer가 원래 parent·accepted SO_PEERPIDFD·child ELF/argv/CID·권한 scope를 인증한 **후**에만
`materialize(CRICallerScope)`를 호출한다. 반드시 process-local sealed held caller scope여야 하며 truthy callback은 거절한다.
원래 one-attempt의 started latch를 먼저 세우므로 image/권한/응답 유실 중 실패 뒤 같은 genesis를 재시도하지 않는다.

materialize는 같은 worker의 nested creator lease를 재사용하고, 원래 bundle/rootfs만 기존 v0319 prepare/
ServingProgram/ImageRootfs로 검증한다. 중앙 I/O 전후 original caller와 archive/current/boot/시간·image를 재검사하고,
worker의 **per-thread mount namespace**가 held original shim과 같은지도 I/O 전후 검사한다. 다른 namespace의
동일한 stale tree를 원래 mounted rootfs로 해석하지 않으며 setns나 추가 권한을 자동 실행하지 않는다.
현재 central program hash가 capture한 원래 program과 같아야 한다. 생성된 typed program/image만 같은 handoff에 더한다.
기존 최종 custody/central/native 현재 권한·이미지/Secret/저장소/CNI/OCI 검사와 atomic claim/bootstrap/journal은 그대로다.
이 검증 전에 config hardening이나 claim을 하지 않는다. 준비가 GPU permission이나 distributed fence를 만들지 않는다.

native Task.Create를 다른 thread에서 기다리는 동안 thread-owned lease를 잡지 않으며 원래 origin은 retained kernel
scope로 읽는다. 바쁜 shim container map mutex 안에서 Connect/State RPC를 새로 호출하지 않는다.
성공 뒤 같은 bound journal authorizer로 바꾸며 Owned cleanup에서 image/program을 새로 준비하거나 archive를 재채택하지 않는다.
새 native 권위, accounting, journal, key, SQL, source, dependency, console, mounter는 없다.

## 검증 수준과 실패 보존

고정 upstream source/order를 검증하고 실제 local image/archive·kernel parent/child/pidfd·기존 first factory/
signed bootstrap·Go/Python 제어 연결을 회귀한다. root arrival는 **TEST-owned tree rename fixture**이지 mount syscall이나
actual containerd/GPU 증거가 아니다. 중앙 프로그램/creator lease/current/양성 OS/BPF/GPU도 명시적 fixture다.
v0319의 실제 local 중앙 API/auth/OIDC/새 PG 회귀도 최종 source에서 다시 실행한다.

root 미준비·tree/원래 archive·central/current/claim 상실·foreign peer·plan 교체·옵션 변조·missing class/provider와
32경쟁·claimed 후 재준비 없음·Go prepare/finish/replay 거절을 검사한다. 이미지 검증은 늦추지만 누락하지 않는다.
초기26 실행24통과2실패는 fixture OCI를 relative root로 바꾼 뒤 old head/OS-plan의 target pin을 갱신하지 않은 오류다.
원래 target/config hash와 같은 fixture head/plan을 사용하도록 보정했으며 제품 검사를 완화하지 않았다.
한 import 수집 오류·진단 위치 추적·보정 전 source의28통과는 최종에 더하지 않는다.
보정 전 source의 관련547/443통과도 실행 중 mount-view 검사를 추가해 source hash guard가 거절했으므로
최종에 합산하지 않는다. final root에 다시 소스를 고정해 재수집·재실행한다. 기존 deprecation과 변경 program
fixture의 직렬화 경고는 검증 JSON에 별도로 기록하며 권한·이미지/current 검사를 완화하지 않는다.
실제 최종 개수와 log/JUnit/source/wheel hash는 연결된 검증 JSON을 따른다.

이번 실제 pilot 접촉/변경·node exec/host privilege/runtime restart/Secret·자격 목적지/GPU/managed DB 변경과
보존35DB 기동/migrate는 없다. SQL001..062·uv.lock·원본11·동결45·원래 capture/raw·Go manifests는 유지한다.
API404/Pod 종료/관측 누락·이 준비의 성공/실패/시간 경과로 물리 반환·Unknown/예약/Credit/slot 해제를 추정하지 않는다.

## 다음 개발·시험

다음 P1-O3는 actual daemon post-activation 공급 port와 원래 bundle/OCI/stdio/options·승인 program의 설치 조립이다.
이번 인증된 post-mount first preparation을 같은 launch owner/manager lifetime listener/held handle/custody에 연결한다.
sandbox와 GPU app의 준비·권한을 별도로 조립하고 실제 rootfs arrival·동시 호출/실패/응답 유실/재시작의 원래
one-attempt/Unknown을 수용한다. 완료한 중앙 draft 공급/post-mount first 연결·동일 승인을 반복하지 않는다.
이어 독립 allocation effect/result/Open·checksummed offline native bundle/scoped 설치→실제 GPU 전체 반환/같은 LWS
비영 중앙 정산/다중 노드/진척/ETA/중지/drain→동일 offline P2 공식 여정→P3 장애/upgrade/배포/backup/restore/
RPO/RTO·고정 전체 실행 RC다. actual 환경/권한/영향/자격 목적지/restart/rollback을 기존 승인과 대조한다.
첫 팀 배포판은 아직 미완료이며 fixture/compatibility-only 성공으로 종료 조건을 낮추지 않는다.
