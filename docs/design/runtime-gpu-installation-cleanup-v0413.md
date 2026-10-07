# v0.413 초기 Known pin 설치 실패의 기존 전체 정리 제어

2026-10-07 KST, 기준 `8e47db04b65bc2d521fd03f3670bfc198f5a0173`/schema062.
[검증](../evidence/runtime-gpu-installation-cleanup-v0413-2026-10-07.json),
[현재 상태](status.md), [필수 티켓](../handoff/sol-development/04-remaining-work.md),
[기존 root 복구](runtime-gpu-root-recovery-v0411.md),
[실제 전용 mount](runtime-link-mount-v0412.md)를 함께 따른다.

## 생성 수용과 정리 제어의 구분

기존 생성 경로는 Attempt→Link→PinIntent→Known pin→Program→Ready이며,
Program/Ready가 없으면 정상 Owned/native/State/allocation 복구는 계속 거절한다.
Known pin을 기록했지만 그 뒤 중단된 설치는 실제 객체를 정리할 필요가 있다.
그 객체의 신원을 새 Program/Ready 원문으로 보충하거나 다른 현재성 provider로 승격하지 않는다.
정리 전용 reader의 ProgramPin은 같은 signed 원래 Link.Program에서만 읽는다.

새 trusted `restore_installation_parent`는 원래 closed inventory/bootstrap/journals,
Known creator stop, 미착수 parent stop, Known pin/link, 모든 현재 CENTRAL Owned를 요구한다.
전체 원래 flock/leases와 같은 S1InstallJournal를 재사용하고 기존 OriginalGPUParentStop을 반환한다.
새 key/store/schema/회계기·console entrypoint·tenant/RPC 선택 provider는 없다.
이미 있는 parent/root Intent나 Unknown을 새 controller로 재실행하지 않는다.

## 느린 IO·전체 member·원문 현재성

초기 제어는 모든 member의 원래 operations가 비어 있어야 한다. root의 원래 boundary와
borrower의 boundary 부재도 고정한다. 이는 이 원래 실행의 기록된 app 효과가 없다는 조건이지
외부 GPU context 부재나 물리 반환 증거가 아니다. 실제 운영 prepare_native는 root 설치 뒤에만
deadline/device/app 효과를 시작한다. TEST도 처음부터 이 순서의 부분 이력을 만들며 기존 signed
records를 제거해서 실패 상태를 흉내 내지 않는다.

root raw digest·reader의 고정 boundary pin·전체 binding/head를 느린 PID1/권한 IO 뒤 다시 대조한다.
유효한 signed Program/Ready/borrower Attempt/Dispatch가 늦게 들어와도 현재 세션에 채택하지 않는다.
모든 current 중앙 Owned·actor/boot/namespace·기존 invocation/cgroup inode 조건은 유지한다.
control mode를 변경해 정상 실행 권한을 켜는 것도 고정 policy와 충돌하여 거절한다.

## 같은 parent→root 정리와 Unknown 보존

기존 parent Intent→exact original stream/job→Result와 CAS/불변 이력을 그대로 쓴다.
Known parent 뒤 이 graph를 닫고 기존 restore_root_detach를 별도 context에서 연다.
그 복구는 Known parent proof에 고정된 동일 원문·현재 모든 member·원래 pin inode를 요구한다.
사라진 parent를 재열지 않고, 느린 원래 OBJ_GET 전후 전체 원문/권한을 재검사한다.
exact original link만 기존 S1 RootDetachIntent/Result에 한 번 기록한다. pin은 삭제하지 않는다.
부모 reply/Result나 root Intent/native/Result 유실은 Unknown이며 원래 효과를 다시 내지 않는다.
detach·FD close·parent stop·ACK·404·Pod 종료는 GPU 반환/fence/정산 증거가 아니다.

## 이번 실제 관측과 남은 수용

2026-10-07T12:12:33.056716Z API read7/RO exec2로 두 node/helper UID·boot·Ready/GPU각1,
원래 system/product namespace UID를 확인했다. system namespace의 Pod 목록은 비어 있었다.
두 host의 runtime-custody는 없었고 Spark에는 platform-parent/capsule/전용 mount도 없었다.
workstation1의 이전 capsule과 v412 전용 bpffs mount-ID4635/root inode1/private inode170930924는
같은 original object였으며 첫 실패 부분 inode1868683도 보존됐다. 이번 조회의 host/cluster/BPF/GPU
변경·Secret/managed/보존35DB 접촉은 0이다. 이는 GPU current authority가 아닌 시점 관측이다.

12:24:42.994384Z 두 original helper의 별도 RO exec2로 현재 GPU FD 영향 표본도 갱신했다.
workstation1/spark에서 FD owner3/6·읽기 거부0을 관찰했다. FD 발견/driver device stat만 했으며
driver query/context 생성·GPU grant·소유자 종료/이동/whitelist는 0이다. 이 표본의 완전성은 그 시점의
읽기 완전성이지 GPU 반환이나 allocation/fence 권위가 아니다. 이전 v404 표본을 현재 값으로 재사용하지 않았다.

추가 Spark mount 사전 조회는 ARM64와 실제 PID1 start_ticks=0·기존 helper image/host Python·권한·출력 부재를
확인했다. v412 mount plan은 이 PID1 birth도 양수만 받아 호환되지 않는다. host 효과 전에 발견했고
실제 설치는 시도하지 않았다. 기존 ShimIdentity는 root PID1/parent0의 birth0을 이미 허용한다.
고정 설치본 회귀 종료 뒤 그와 일치하는 mount PID1 숫자 경계 정정·실제 Spark provisioning을 이어간다.

새 부분 이력·철회/경쟁/재시작 시험은 TEST PID1/BPF 포트다. 실제 host owner crash나 GPU 정산으로
표시하지 않는다. 이번 fresh offline 설치본도 actual image350/기존 capsule9b8e9c8/native pair365와 다르다.
다음 필수 P1-O3는 공식 등록/admission/S1·현재 source credential·최신 runtime/capsule의 실제 설치,
원래 private directory pin의 builder 선언, 실제 owner 소실/GPU 집행·전체 반환·적격 기존 중앙 비영
정산·Spark/멀티노드다. 같은 actual 설치의 P2 공식 API/CLI/worker 여정과 P3 장애/복구/RPO/RTO·
고정 RC·최종 전체 회귀가 뒤따른다. 새 fixture journal/KubeKnown/source grant를 실제 권위로 쓰지 않는다.
과거 미확정 실패·Unknown 예약/Credit/slot·보존35DB는 유지한다. 같은 승인 조합은 재요청하지 않는다.

최종 수집/실행/통과·원래 Popen/로그/XML·offline/static/protected/SHA는 연결된 검증 자료에 구분한다.
첫 팀 사용 배포판은 아직 미완료다.
