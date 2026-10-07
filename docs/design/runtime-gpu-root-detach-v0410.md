# v0.410 — 전체 original Owned·부모 Known 정리 뒤 원래 pin 링크 해제

기준 `98552c1f85359a7c1616666dd62ad0f68c14f1a2`/schema062.
[상태](status.md)/[검증](../evidence/runtime-gpu-root-detach-v0410-2026-10-07.json).

## 계약과 구현

`restore_owned_graph(..., link_pin_port=...)`는 trusted 설치 입력인 원래 포트를 최초 graph policy에 고정한다.
기존 legacy 기본 경로는 그대로이며 volatile link만 있거나 PIN profile에 원래 포트가 없으면 거절한다.
PIN profile은 원래 signed Attempt/Link/Pin/Program/Ready, destination·파일 inode·full ProgramPin을 대조한다.
root만 original inode OBJ_GET FD를 소유하고 borrower는 기존 root lease 아래 읽기 참조한다.
모든 member의 기존 중앙 Owned AND, original actor/PID1/boot/namespace·원문·directory pin을 요구한다.
FD/포트/receipt 교체를 새 정상값으로 채택하지 않는다. 새로운 allocation provider·creator는 없다.

모든 original app Receipt와 Known creator stop 뒤 기존 `OriginalGPUParentStop`을 완료한다.
이 **같은 원래 제어 세션**에서 `OriginalGPURootDetach`를 구성한다. 부모 cgroup은 없어도 된다.
현재 중앙 권한과 전체 original member heads는 계속 필요하다. 부모를 다시 열거나 fresh launch 조건을 요구하지 않는다.
ordinary graph의 native 경로는 S1 snapshot 변경으로 계속 막힌다. Root 제어가 이를 재허용하지 않는다.

기존 S1 hash chain·pinned SQLite·BEGIN IMMEDIATE에 다음을 기록한다. 새 DB/table/key/회계기는 없다.

1. `HostRootDetachIntent`: Known parent 결과 digest, exact inventory/member-head proof,
   원래 signed boundary digest, original link ID/program/cgroup/type 및 Known pin inode receipt.
2. 현재 중앙 모든 Owned mask와 original raw/actor/PID1/root/namespace/파일 pin을 재검사한다.
3. 원래 객체 FD에만 `LINK_DETACH`를 한 번 호출하고 같은 객체의 detached readback을 확인한다.
4. 같은 권한과 원문을 다시 검사한 뒤 `HostRootDetachResult`를 기록한다.

worker는 기존 파일에 자신의 rw 연결만 연다. 원래 full-member flock/borrower→root lease 순서를 유지하고,
native original-link→pin 잠금 순서를 사용한다. 결과 CAS에는 canonical JSON을 비교해 `1 == True` 수용을 막는다.
Known 결과는 멱등 재조회만 하며 `native_invoked=False`이다. `recorded_root_detach`는 현재 권위가 아닌 역사 metadata다.
Unknown intent/syscall/readback/result는 absence·404·FD close로 복구하거나 다른 controller에서 재실행하지 않는다.
결과가 실제 저장됐지만 reply가 유실되면 저장된 Known만 재조회한다. intent도 효과도 없는 동일 세션 호출과 구분한다.

제어 결과는 `original_root_detach_recorded=True`만 나타낸다.
allocation/fence·기존 GPU FD/context/DMA 종료·물리 반환·settlement 권위는 모두 아니다.
기존 중앙 usage/release·원장·Credit·예약/Unknown/slot·현재 권한/CAS/원자 감사 경계를 유지한다.

## 운영 입력

`OriginalGPUHostRuntime`의 `link_pin_directory`/`link_pin_directory_pin`은 host/runtime 생성 때 선언한다.
member/factory map이 고정된 뒤 입력을 바꾸지 않는다. 아직 없는 final target을 미리 요구하지 않는다.
최초 원래 member의 signed journal binding이 정해진 뒤 고정 leaf를 만들고 같은 installer에 native link/pin 포트를 전달한다.
기존 default는 legacy다. 이 입력을 실제 pilot 배포가 명시해야 PIN 경로를 쓴다.
constructor/포트는 mount·mkdir·unlink·shared `/sys/fs/bpf` 변경을 하지 않는다.
host-lifetime 전용 bpffs mount와 원래 root0700 child provisioning은 별도 남은 필수 설치 단계다.

2026-10-07T10:45:57Z 실제 API read2/RO exec2에서 기존 toolkit helper 두 UID를 전후 대조했다.
두 boot/PID1 host namespace/cgroup2/shared bpffs와 승인 parent의 stat·mount filesystem 종류만 읽었다.
workstation1 runtime-pilot은 기존 root0700/inode1863060이며 spark의 platform-parent/runtime-pilot은 없다.
두 link-pins 모두 없다. shared bpffs root는 sticky0700이며 전용 mount 아래 private0700 child가 필요하다.
이번 전체 실제 RO9회·host/cluster/mount/pin/BPF/GPU mutation0·Secret/managed/보존35DB 접촉0이다.
이는 provisioning 준비 자료이며 actual allocation/fence/반환·같은 새 image 수용 증거가 아니다.

## 시험과 증거 수준

고정 source1,280·관련25파일 source966/966·788.270초, 새 offline 설치본 동일966/966·798.261초다.
실패/오류/skip0·신규 root31/builder9 양쪽 통과·사례 일치·source 전후 동일이다.
원래 네 Popen씩 terminal/exit/JUnit을 보존했고 source/offline/wheel은 비중복이다.
fresh offline7제품/31의존성/27entrypoint/622payload·새 /tmp PG 공식 여정·worker 재시작6/dump restore 통과다.
주 pytest/product-service interpreter 제품 module384는 새 prefix이며 TEST peer repo imports는 남는다.
all-child wheel-only를 주장하지 않는다. 전체434파일10,927은 수집만·전체 회귀 묶음 실행/통과0이다.
Ruff/format1,111·비증분 mypy546·보호63/11/45/native62/history·현재 private118/이전 private203 SHA 대조 통과다.
첫 고정 source966/964의 구형 TEST Boundary optional keyword 누락2건과 원래 JUnit도 보존했다.
TEST mock만 보정했으며 제품 bytes는 동일하다. 전체 수집과 실행/통과·예비 이력을 합산하지 않는다.
신규 시험은 원래 pin 전체 graph·all-member 철회 전/후·parent 소실·경쟁·intent/result 유실·Unknown 비재실행,
기존 SQLite read-only 재시작·Known metadata 조회·invalid proof/Bool/반환 권위 거절과 builder 입력의 경로/신원 교체를 다룬다.
시험의 signed raw·SQLite·nofollow·harmless ELF·local process는 실제 로컬이고 PID1/BPF/bpffs/root UID는 명시적 TEST projection이다.
실제 GPU 권위/전체 반환/비영 정산·managed DB·실제 pilot 설치·RPO/RTO/RC를 주장하지 않는다.
예비 실패(TEST 중앙 철회 입력, symlink 예외 종류, S1 context-manager 기대값)와 원래 JUnit을 보존한다.
v409 legacy graph JUnit 없는 종료 및 v400/v397/v396 미확정 부채도 새 부분 통과로 해결됐다고 하지 않는다.

## 남은 조건과 다음 순서

같은 세션은 부모가 사라져도 해제할 수 있지만, **부모 Known 뒤 전체 owner가 소실된 경우의 미착수 root 제어 복구는 아직 없다.**
일반 Owned 복구가 부모를 다시 열어야 한다는 결함을 별도 control-only 복원으로 분리해야 한다.
이미 Unknown root detach가 있으면 새 복원이 실행을 재허용해서는 안 된다. Known은 metadata 조회만 한다.
Known pin 뒤 Program/Ready가 없는 제어 복구 역시 기존 v409 포트만 있으며 전체 제어에 아직 연결되지 않았다.

다음 P1-O3는 이 whole-owner control-only 복구와 승인된 persistent parent/bpffs provisioning의
원문 누락·권한 철회·경쟁·FD/inode/boot/namespace 교체·재시작 시험 및 새 설치본 수용이다.
그 뒤 실제 P1 GPU 집행/전체 반환/적격 기존 중앙 비영 정산·다중 노드 → 동일 actual P2 공식 offline 여정 →
P3 배포·장애·복구/RPO/RTO·고정 RC·최종 전체 회귀를 따른다.
이미 승인된 동일 host 조합은 다시 묻지 않는다. 다른 GPU FD 소유자를 종료/이동/whitelist하지 않는다.
첫 팀 배포판은 아직 미완료이며 선택 기능으로 종료 조건을 늘리지 않는다.
