# v0.395 — 원래 host의 GPU 첫 native worker 연결

기준 `86804e3` / DB schema062. 최신 [상태](status.md),
[검증](../evidence/runtime-gpu-host-native-v0395-2026-10-07.json),
[잔여 작업](../handoff/sol-development/04-remaining-work.md)을 함께 읽는다.
P1-O3의 필수 운영 연결 증분이다. 전체 운영 provider·owner 복구·실제 GPU/정산 수용은 완료하지 않았다.

## 계약과 효과 순서

trusted managed GPU CRI factory는 기존 `creation_lease`의 같은 owner와
`gpu_host_runtime: OriginalGPUHostRuntime`, `gpu_kernel_policy: DeviceBoundaryPolicy`를 공급한다.
두 값은 외부 CRI argv/HTTP/tenant YAML에서 받는 권한이나 truthy callback이 아니다.
`gpu_managed=True`는 두 typed 값을 모두 요구하며 반쪽/다른 타입/비관리 실행에 섞인 host 설정을
기존 handoff·claim 전에 거절한다. 기존 비관리 wire와 CPU 경로는 유지한다.
두 host 설정은 기존 `create_node` kwargs에 전달하지 않는다.

첫 caller의 kernel/current와 원래 creation lease를 확인한 뒤 다음 순서로 처리한다.

1. 기존 handoff/factory로 원래 node/bootstrap/receipt를 만들고 `CRIFirstCreateAuthorizer`에 보존한다.
2. 같은 runtime/owner에서 기존 root installer의 Attempt/Program/Ready를 사용한다.
3. 같은 signed member journal에 원래 deadline anchor와 timer를 설치한다.
4. 기존 issuer/custody로 member grant→Open→기존 source/outbox 발행을 처리한다.
5. 원래 bound CRI authorizer로 넘어간다. 실제 native Create는 기존 handler/permission 경로만 수행한다.

`prepare_native` 자체는 native Create를 호출하지 않는다. 효과 전후 caller와 host를 다시 검사한다.
root/anchor/timer/grant 또는 그 뒤 caller/current 실패는 원래 node/bootstrap·root slot·이미 내구화한
unit/grant/Open/source 이력을 남긴다. genesis를 다시 만들거나 Unknown을 지우지 않는다.
deadline 설치 전에는 issuer를 새로 등록하지 않는다. 같은 살아 있는 node의 boundary 재호출은
`rebind`하지 않으며, 닫힌 원래 journal 복원만 기존 `rebind` 계약을 사용한다.

## worker에서 같은 S1 읽기

기존 writable S1 SQLite 연결은 원래 thread에만 속한다. `check_same_thread=False`나 writable
worker 연결·추가 DB/table·이주·캐시를 만들지 않는다. `host_read`는 원래 입력/header digest와
directory/database dev/inode/uid/gid/mode/nlink, 원래 PID를 pin하고 효과 전후 재검사한다.
worker는 같은 S1을 read-only/query-only로 열어 불변 hash chain과 현재 host 상태를 다시 읽고 닫는다.
원래 thread는 원래 연결을 사용한다. 같은 bytes의 다른 inode·다른 inputs/header·fork는 거절한다.
writer가 정상 append하는 동안 바뀌는 mtime/ctime과 읽기로 바뀔 수 있는 atime은 inode custody와 구분한다.

host의 Known parent/creator는 이미 보존한 handle과 원래 birth/invocation/inode/현재 PID1 stream으로만
읽는다. matching metadata를 새 권한으로 채택하지 않는다. 새 원문/S1을 별도 소유 store로 만들지 않는다.

## deny-only admission과 잠금

`OriginalGPUHostAdmission`은 같은 runtime/owner/S1에 묶인 typed deny 검사다.
allocation/fence/deadline/물리 반환/정산의 양성 provider가 아니다. owner의 기존 current/creation lease와
원래 signed authority에 한 번 연결하고 pointer drift를 거절한다. 새로운 실행·unit 생성·device 허용은
기존 current provider의 느린 I/O와 기존 GPU proof 전후에 이 deny 검사를 추가한다.
기존 중앙 권한/원래 source/current·GPU custody 검사나 CAS를 대체하지 않는다.

잠금은 같은 creator metadata→runtime→host/원래 manager 순서다. startup 중 owner가 게시되어
worker가 기다리는 사이 lock 선택이 바뀌면 runtime lock을 풀고 원래 metadata부터 다시 잡는다.
authority가 GPU issuer/host를 처음 연결하는 경쟁도 journal mutex를 푼 뒤 원래 metadata부터 잡는다.
owner/current를 서로 재귀 호출하지 않으며 이 설치 세션을 다른 owner로 바꾸지 않는다.
runtime current는 같은 owner가 이미 호출하는 정확한 host/S1 gate를 다시 호출하지 않는다.
같은 전체 검사를 한 번 수행하며 identity/current 조건을 생략하거나 양성 결과를 캐시하지 않는다.

authority lease는 진입할 때 signed operation 부재를 원래 journal/creator lock 아래에서 고정한다.
같은 fresh 효과는 Dispatch 뒤에도 host deny를 검사한다. 나중에 보존된 Unresolved를 읽는 lease는
fresh로 분류하지 않으며 기존 lookup/intent가 재실행을 거절한다. 진입 marker의 변조도 거절한다.
이미 bound인 Known/Unresolved/Owned CRI 호출은 새 creation/source lease를 다시 얻지 않는다.
같은 bound shim/kernel caller·기존 중앙 permission·원래 signed handler/journal의 검사를 유지한다.
경쟁 첫 호출은 원래 metadata lock을 기다린 뒤 first/bound를 선택한다. native body를 실행했다가
예외를 잡아 자동 재호출하는 fallback은 없다. Owned 정리에는 새 host admission이나 GPU grant를
요구하지 않지만 중앙 소유/이력 권한을 생략하지 않는다.

## 검증과 실제 환경 경계

worker 시험은 실제 S1/SQLite·원래 ELF child·held pidfd·thread를 사용한다. root/PID1/placement 양성은
명시적 TEST projection이다. 준비 순서 시험은 기존 signed root/deadline/grant/Open/outbox/claim
구현을 사용하지만 host/PID1/privileged BPF와 driver/FD의 양성 포트는 TEST다.
이 fixture의 Open이나 source head/ACK를 실제 allocation/fence 또는 회계 수용으로 올리지 않는다.
기존 usage/release·원장·Credit 경로, SQL001..062/lock/원본11/동결45/native62/역사 원문을 보존한다.

현재 실제 pilot image/payload/native pair의 실행 경로에는 새 runtime factory 공급을 배포하지 않았다.
이번 실제 검사는 승인된 원래 cluster/node/boot/helper의 GET-only 재확인이며 exec/host/BPF/GPU/DB 변경이 아니다.
read-only host root/RW platform parent 등의 기존 승인은 반복 요청하지 않는다. 실제 root BPF 부착은
해당 노드의 parent 밖 신규 GPU open에도 영향을 주므로 배포 전 현재 원래 root/parent/host-init·권한과
정확한 영향 범위, 기존 승인 및 foreign FD 조건을 대조한다. 기존 열린 GPU FD/DMA를 root gate로
소급 철회했다는 주장은 하지 않는다.

host stop marker는 단독으로 분산 native/member fence가 아니다. 외부 stop과 native 효과의 경합도
기존 내구 Unknown과 claim을 보존하며 404/Pod 종료/누락/job done/timeout으로 해제하지 않는다.
원래 owner 전체 소실의 parent/root/app 복구와 실제 GPU 반환·중앙 비영 정산은 여전히 필수다.

## 다음 필수 개발·시험

운영 enrollment/member factory에서 이 typed runtime/policy를 공급하고 native-current·driver/FD-export를
연결한다. 같은 root/creator/daemon/member의 경쟁·current 철회·metadata 재시작·전체 owner 소실과
Owned parent/root/app 복구를 검증한다. 이후 실제 GPU 집행/전체 반환→같은 적격 중앙 비영 정산과
지원 멀티노드→동일 설치의 actual P2 API/CLI/worker 여정→P3 장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다.
선택 UI/새 기능/새 tenant/별도 회계기로 우회하지 않는다. 첫 배포판 미완료다.

## 최종 고정 검증 기록

새 DB/table/키/회계기/console 없음·기존 중앙 usage/release·원장·Credit·원래 claim/outbox/Unknown 보존이다.
고정 source1,246·관련56파일 **2,195 수집/실행/통과**·실패/오류/skip0이다.
비중복623/443/702/427·원래 네 Popen exit0·소스 전후 동일·787.029초다.
전체416파일 **10,413은 수집만**이며 전체 회귀 실행/통과0이다. 예비/이전 source/설치 수는 합산하지 않는다.
새 wheel-only494/494·unique494·제품 module361 새 prefix·development product bridge 없음이다.
fresh offline7제품/31의존성/27entrypoint/608payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore,
Ruff·format1,077·비증분 mypy532·보호63/11/45/native62/history 통과다.
실제 S1/SQLite·원래 ELF child/pidfd/thread를 쓰지만 root/PID1/배치/BPF/driver-FD 양성은 명시적 TEST다.
TEST Open/Ready/ACK/job done은 actual allocation/fence/물리 반환/중앙 정산 증거가 아니다.
actual22:04:53 UTC GET-only/exec0·원래 UID/boot/Ready2/helper 재확인·보존35DB/host/NET/RBAC/DB/Unknown 변경0다.
