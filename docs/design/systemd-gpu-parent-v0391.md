# v0.391 인증된 PID1 GPU parent 현재성 연결

2026-10-07 KST, 기준 `3a012ea`/개발 v0.391/DB schema062.
[검증](../evidence/systemd-gpu-parent-v0391-2026-10-07.json), [상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md),
[원래 root 설치](runtime-gpu-kernel-install-v0390.md)를 함께 확인한다.

## 수정 이유와 닫힌 계약

v389의 managed GPU reader는 `Service.Slice`를 읽지만 실제 `PrivateSystemdManager`의 허용
속성에는 그것이 없었다. reader.run TEST double의 성공이 실제 private PID1 adapter의 성공은
아니다. production adapter를 통과하는 예비 시험에서 거절을 재현하고 허용 표면을 보정했다.

명시적 managed GPU plan의 **원래 anchor에만** `Service.Slice:s`를 허용한다. 같은 plan의
cluster/node/boot-bound `parent_unit`만 GetUnit할 수 있으며 parent에는 기존 Unit의
Id/InvocationID/ActiveState/SubState와 `Slice.ControlGroup:s`만 허용한다. helper/timer의
Service.Slice, parent의 Service.MainPID, 임의 slice/속성/interface/method는 거절한다.
명시적 GPU가 아닌 CPU/legacy 포트는 parent 조회나 Slice 속성 읽기로 자동 승격하지 않는다.
속성 응답은 codec 뒤에서도 typed 검사를 거치며 잘못된 응답은 같은 스트림을 닫는다.

interface/속성 형식은 [systemd 원문 문서](https://github.com/systemd/systemd/blob/main/man/org.freedesktop.systemd1.xml)의
Service 및 Slice Unit Objects와 대조했다. 이 참고 문서는 pilot 설치나 권위 증거가 아니다.

## 현재성 검사와 기존 경로 연결

`gpu_parent_current(expected_invocation)`은 supplied retained invocation의 엄격한 형식과
boot를 검사하고 exact unit Id/InvocationID·active/active·exact ControlGroup을 반복해서 읽는다.
원래 PID1 pidfd/socket peer·소유 process·namespace·object path pin은 기존 private manager가
각 IO 전후 재검사한다. object path alias/교체나 peer 교체 시 재접속·새 parent 채택을 하지 않는다.
이미 보존한 원래 invocation을 비교할 수 있지만, **인자가 일치한다고 최초 설치 provenance를
발급하지 않는다**. installation/creator placement/allocation/물리 반환/정산 flag는 모두 false다.

기존 `SystemdDeadlineReader.inspect()`의 managed GPU 분기는 anchor/timer inspection 전후
같은 parent metadata를 확인한다. 여기의 invocation은 그 readback의 표본이며 설치 intent/result에서
보존한 original pin이 아니다. 이를 original custody·root Ready·allocation-current·fence/반환으로
올리지 않는다. 따라서 같은 이름의 교체 parent를 최초 설치의 원래 parent로 채택한 것이 아니다.
표본 시점 사이의 ABA나 전체 시점의 원자 snapshot을 이 읽기만으로 증명하지 않는다.

기존 deadline 응답의 닫힌 key/bytes 구조는 GPU/CPU 모두 그대로다. 기존 RuntimeDeadlineGate와
root installer/issuer/source/head/ACK·중앙 usage/release·원장·Credit을 재사용한다. 새 DB/키/
journal kind/controller operation/회계기/positive callback은 없다. missing parent/404/관측 누락은
native readback 거절일 뿐 기존 claim·Unknown·Credit·호출 slot을 해제하지 않는다.

## 검증 수준과 운영 경계

private-manager production adapter와 기존 closed deadline gate를 조립하는 새46개 시험을 추가했다.
정확한 parent·retained invocation 재조회/재접속, wrong/zero/malformed invocation, inactive/missing/
foreign group, 잘못된 reply type, original PID1 교체, parent metadata/object path 교체, inspection
도중 교체, 32 동시 호출·CPU/legacy 비승격을 검증한다. local ELF/FD/codec은 로컬 증거이며
PID1/unit/GPU/root/placement 양성 proof는 **명시적 TEST double**이다.

원래 pilot UID/boot/helper/Ready를 19:44:36 UTC GET-only로 재확인했다. actual exec/설치/attach/
task 이동·host/NET/RBAC/DB/Unknown 변경0이며 image350/payload9b8e9c8/native pair365 유지다.
FD census를 새로 하지 않았으므로 이전 workstation1 3/spark6 관측을 현재 값이라고 하지 않는다.
보존35DB 접촉0·SQL001..062/uv.lock/원본11/동결45/native62/과거 서명 원문을 보존한다.

승인된 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
범위는 유지한다.
같은 승인을 반복하지 않는다. root gate는 parent 밖 신규 GPU open에 영향을 주지만 기존 열린
FD/context/DMA를 회수하지 않는다. 기존 사용자·서비스를 무조건 종료하거나 monitor 예외/일반
system.slice fallback을 만드는 승인이 아니다. 이번 증분은 읽기 경로 보정이며 실제 부착이 아니다.

## 다음 필수 개발·시험

P1-O3 original parent/creator 최초 서비스 설치·placement intent/result·전체 owner 복구·공식
provider wiring은 아직 미완료다. 현재 root 설치기는 이미 존재하는 원래 parent/creator를 요구한다.
creator를 캡처한 뒤 몰래 다른 cgroup으로 옮기면 원래 pidfd/cgroup identity를 깨뜨린다.
CID 전 설치 기록을 나중의 target-bound journal에 효과 전 기록인 것처럼 소급하지 않는다.
이 최초 설치 순서/원문 보존을 구현하고, 같은 original root installer/issuer에 공급해야 한다.

그 뒤 운영 kubelet/native/OS-current·전체 driver/FD-export/CUDA/NCCL/Ray/멀티노드 호환성,
actual attach/access/철회/deadline/race/restart/전체 context 반환→same 적격 실행의 기존 중앙
비영 정산/멀티노드→동일 actual P2 공식 offline 사용자 여정→P3 복구/RPO/RTO/고정 RC다.
v386 source 반복 시작 안정성 조건과 전체 회귀 실제 실행도 남긴다. 첫 배포판은 미완료다.

## 최종 고정 검증 결과

관련36파일1,678 수집/실행/통과·실패/오류/skip0·비중복251/247/397/783·원래 네 Popen exit0·
source1,233 전후 동일·586.797초다. 전체410파일10,272는 수집만/전체 회귀 실행·통과0이다.
새 wheel-only299/299·제품 module337 새 prefix·development product bridge 없음이다. fresh offline
7제품/31의존성/27entrypoint/601payload·공식 로컬 API/CLI/worker 재시작6/dump restore·정적/보호 검사를
통과했다. 최초/예비 실패와 통과·설치 수는 관련 최종에 합산하지 않으며 원래 로그/JUnit를 보존한다.
