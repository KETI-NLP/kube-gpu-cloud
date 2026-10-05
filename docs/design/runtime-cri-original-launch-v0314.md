# v0.314 — 원래 승인 요청 전달·CID별 생성 연결

2026-10-05 KST, 기준 `0a0e041`, DB schema062. [검증 기록](../evidence/runtime-cri-original-launch-v0314-2026-10-05.json).
실제 sole creator/양성 allocation·production entrypoint·pilot GPU 수용은 아직 미완료다.

## 실제 startup/grouping 계약의 보정

공식 고정 containerd v2.2.3 source에서 original manager의 `Start`는 sandbox/group label에 따라 같은 shim endpoint를
재사용하고, shim은 Task service가 serve되기 **전에** plugin을 초기화한다. [original manager](https://github.com/containerd/containerd/blob/77c84241c7cbdd9b4eca2591793e3d4f4317c590/cmd/containerd-shim-runc-v2/manager/manager_linux.go),
[shim startup](https://github.com/containerd/containerd/blob/77c84241c7cbdd9b4eca2591793e3d4f4317c590/pkg/shim/shim.go).
따라서 v0313의 단일 target Factory를 그대로 InitFn에서 live Connect에 연결하거나 첫 요청을 snapshot으로 채택하면 안 된다.
이 보정은 선택 호환 기능이 아니라 원래 containerd 생성에 붙이기 위한 필수 계약이다.

`scopedshim.GroupFactory/RegisterGroup/RunGroup`은 초기화에서 원래 creator의 resolver만 받는다. 실제 원래 승인 member
조회/Connect는 native Task.Create의 container map mutex **전**으로 지연한다. 기존 upstream Task plugin과 manager의
Start/Stop/Info/bootstrap/group label을 그대로 사용하며 다른 Task service나 shim manager를 만들지 않는다.
기존 static Factory는 포트로 보존하지만 일반 grouped CRI 수용 경로로 표시하지 않는다.

`crihook.Group`의 입력 CID는 lookup 주소일 뿐 enrollment가 아니다. resolver에 incoming BinaryName/rootfs/stdio나
전체 request를 넘기지 않는다. 반환 hook은 `NewNative`로 생성한 **원래 전체 승인 request**와 같은 CID/bundle이어야 한다.
단순 routing `New` hook은 거절한다. 이후 native 전에 모든 원래 options/rootfs/stdio/unknown fields를 그대로 대조한다.

원래 member 조회는 CID별로 하나만 수행하고 동시 요청이 같은 결과를 기다린다. group mutex는 원래 creator/Connect
I/O나 native effect를 기다리는 동안 잡지 않는다. 다른 CID는 계속 생성할 수 있다. 성공적으로 조회한 hook은 같은 object로
고정하며 실패/불확실 이후 새 hook으로 바꾸거나 재실행하지 않는다. cancelled waiter가 원래 lookup/native를 취소하지 않는다.
설치자의 고정 lifetime member limit(1..256)을 적용하고 임의로 확대하거나 만료된 member를 자동 제거하지 않는다.
거절된 **metadata 조회**는 member enrollment/native effect/Unknown이 아니므로 그 임시 pending entry만 닫는다.
이는 quota/Credit/call slot·원래 journal 삭제나 timeout 해제가 아니다.

## 원래 creator → 동일 control 연결

`runtime_cri_launch.OriginalLaunch`는 설치된 원래 manager가 이미 가진 typed PreCreateControl·active retained group origin과
별도로 승인한 **전체 native protobuf 원문**(최대32768byte)을 받는다. first-client request나 CID/UID만으로 원문을 만들지 않는다. 이 모듈은 protobuf의
OCI/할당 내용을 승인하는 decoder나 allocator가 아니며 원문은 외부 sole creator가 공급해야 한다.

manager가 기존 소켓에서 accept한 원래 연결의 lookup은 닫힌 `{profile,container_id}`만 허용한다. 원래 lease와 endpoint
origin/pidfd, accepted SO_PEERPIDFD와 exact original shim identity를 검증한 **뒤** 원래 승인 bytes를 반환한다.
다른 peer/CID/field/rights에는 원문을 공개하지 않는다. 원문/target/control/pid가 바뀌면 거절한다.

`crihook.LoadOriginalLaunch`는 installer가 이미 연결한 original Unix seqpacket connection·고정 target·필수 held-peer/current
callback을 받는다. dial/discovery/bind나 재연결은 하지 않는다. canonical JSON/닫힌 schema/request SHA/base64/size/rights,
원래 native CID/bundle과 안전한 BinaryName/root, I/O 전후 현재성을 확인하고 같은 연결의 OriginalControl/NewNative로 이어진다.
잘못되거나 유실된 lookup은 owned connection만 닫는다. scope/원래 bootstrap/journal/중앙 회계는 만들거나 교체하지 않는다.

shared shim의 origin은 첫 Create **전** 원래 manager가 endpoint.scope로 인증해 보존한다. 이후 CID는 member_scope로 같은
active origin/pidfd/listening FD를 사용하고 자기 original bootstrap/bundle pins를 별도로 검사한다. lookup/precreate에서
**새 Connect RPC를 하지 않는다**. origin/endpoint/boot/exe/namespaces 교체·종료는 거절하고 새 PID를 채택하지 않는다.
다른 CID의 Create가 native map mutex를 잡은 동안 creation lease를 가진 Connect가 대기하면 BinaryName worker와 교착할 수
있기 때문이다. grouped launch profile은 retained origin이 필수이며 legacy Connect fallback이나 새 serializer/authority lock은 없다.
member scope 종료는 manager의 group origin을 닫지 않는다. 원래 manager는 group 전체 수명과 bootstrap 보존을 소유한다.
전체 group current 뒤 member 원문/receipt를 검사하고 **같은 보존 pidfd**의 kernel-only process_current로 I/O 후 신원을 확인한다.
member마다 중복 pidfd를 열고 전체 origin current를 중첩해 반복하는 비용을 줄였다. process_current는 endpoint/중앙 권한 검사를
대신하는 API가 아니며 원래 sealed origin/reader policy와 kernel identity가 필수다. reader 교체·종료는 거절한다.

lookup 뒤에는 원래 thread-owned creation lease를 놓고 **동일** PreCreateControl/CRIOwner/first factory를 호출한다.
기존 kernel caller·중앙 NewAdmission/Owned·creation lease·signed journal·이후 bound authorizer를 재사용한다.
새 allocation/fence key/source/state store/회계기/SQL/console은 없다. 승인 bytes/metadata ACK만으로 물리 권위를 주지 않는다.
공통 canonical record 수신은 CLOEXEC로 rights를 받아 전부 닫고 거절하며 기존 control의 모든 회귀도 다시 실행한다.

## 검증 수준

신규 Python28은 실제 Go→Python original wire/kernel peer→기존 owner/factory, 잘못된 approved protobuf·foreign lookup·
fields/rights·bytes/hash/pid 변경·lookup 응답 유실/응답 후 교체를 검사한다. 원래 GPU 권위가 없는 native 요청은 거절되는 것이
정상이다. 성공 lookup 자체를 사용자 GPU 실행이나 비영 정산으로 올리지 않는다. 기존 finish ACK 유실/원래 bootstrap 복원과
기존 origin/peer/owner/first-create 회귀도 포함한다.
member의 다른 CID·bootstrap/endpoint/pid/boot/exe/namespaces/reader와 closed origin을 거절하며 이후 lookup/precreate에서
Connect를 금지한 상태로 동일 factory/owner를 검증한다. 실패에서 factory 중 child pidfd 종료가 관측됐다. 기존5초 fixture 수신
제한과 중복 검사 비용을 원인으로 판단하고 fixture를 제품의 **기존10초** I/O 계약과 일치시키며 중복 검사를 줄였다.
제품 제한이나 pidfd 종료/교체 검사는 완화하지 않았다. 초기 tuple assertion 오류와
child 종료 거절·진단·중간 통과는 JSON에 분리하고 마지막 고정 소스 결과에 더하지 않는다.

native race는 전체 승인 handoff, 초기화 때 Connect 없음, CID별 원래 enrollment, generic/foreign/limit/bypass 거절,
원래 불확실 hook 유지·32경쟁/조회1회/native1회·다른 CID 비차단/cancelled waiter와 실제 plugin ABI를 검사한다.
kernel/Go/Python wire는 실제 로컬이며 creator/current/양성 중앙 정책·OS/BPF/GPU는 fixture다. dev controlfixture는 production이 아니다.
amd64/arm64 archive는 library compilation일 뿐 runnable production shim·arm64 실행·offline node 설치 수용이 아니다.
이번 실제 pilot 접촉/변경·host/runtime restart/권한/Secret/자격 목적지/GPU/managed DB 변경0·보존35DB 기동/migrate0이다.
공식 source는 이미 checksum 검증한 cache를 사용했고 이번 새 의존성·network download/uv.lock/SQL 변경도 없다.

## 다음 필수 작업

완료한 CID lookup/전체 승인 전달/control과 startup metadata를 반복하지 않는다. 다음은 **실제 sole creator의 승인 request
공급·original endpoint/connected control/custody 수명 조립과 runnable original-manager entrypoint**다. group resolver에는
원래 enrolled member/hook을 공급하며 권한 없는 placeholder/first-client snapshot/provider를 production default로 쓰지 않는다.
lookup 실패/미사용 connection은 원래 manager가 소유·정리하고 original signed bootstrap/journal을 그대로 복원해야 한다.
GPU app와 sandbox의 서로 다른 native 준비/권한을 실제로 수용하기 전에는 일반 sandbox/app lifecycle 완료라고 표시하지 않는다.

이어 독점 allocation effect/result·원래 Open→완전 offline native artifact/scoped pilot 배포와 실제 GPU 전체 generation/thread/
FD/context/DMA 반환·같은 LWS 비영 중앙 정산·다중 노드/진척/ETA/중지/drain→동일 설치 P2 공식 API/CLI/worker 사용자 여정
→ P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 실행 RC다. exact node/권한/자격 목적지/restart/영향/rollback은 기존 승인과
직접 대조하며 같은 승인에는 다시 질문하지 않는다. 첫 팀 배포판 종료 조건을 local fixture로 낮추지 않는다.
