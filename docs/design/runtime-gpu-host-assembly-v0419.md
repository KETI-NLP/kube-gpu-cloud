# v0.419 — 기존 GPU member/source의 설치 소유 운영 조립

기준 `204f3e07ee817db719d01b03a658dd95de49ada0`/schema062.
[현재 상태](status.md)/[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[검증 증거](../evidence/runtime-gpu-host-assembly-v0419-2026-10-08.json).

## 닫는 누락

기존 GPU host 경로는 임의 installation `build_member` callback을 요구했다.
기존 CPU service와 달리, 원래 listener·중앙 member 준비·실제 Pod graph·endpoint receipt를
기존 GPU member/source에 조립하는 제품 구현이 없었다. 이를 `OriginalGPUHostMemberAssembly`로 연결한다.
`runtime.member_plan(member_inputs=...)`은 이 구현을 기존 host builder/동일 creation lease에 공급한다.
기존 `build_member=` API는 보존하지만 두 입력을 함께 주거나 모두 생략하는 경우는 거절한다.

입력은 설치 소유 typed API다. CLI의 startup JSON이나 들어오는 CRI 패킷이 callback/권한/경로를
선택하지 않는다. 실제 설치자가 동일 runtime/lease/native policy, 기존 factory/handoff,
세 원래 listener/pin, bundle parent/pin, launch root/pin, shim ELF/namespace 정책,
중앙 remote와 Kubernetes TLS client를 공급한다. 같은 listener를 다른 역할에 재사용하지 않는다.
원래 객체를 복제하지 않고 container 값 변경을 비교하며 비밀을 repr/diagnostic에 출력하지 않는다.

아직 없는 CID/bundle leaf/OCI/program/image를 metadata 준비 전에 요구하지 않는다.
CID는 기존 authenticated original store enrollment가 파생·고정한 값이다.
그 뒤 기존 `runtime-member:read`의 nonce·현재 권한·ownership·시각·false authority ceiling을 검증하고,
기존 `OriginalMemberGraph` 및 `OriginalDaemonEndpointReceipt`를 구성한다.
bundle 경로는 설치자가 고정한 parent 아래 정확한 원래 CID이고 endpoint 발견/Connect 재채택은 없다.
allocation intent는 중앙 I/O 전에 detached canonical 값과 원래 target digest로 검증한다.
중앙 I/O 전후 동일 lease의 loss latch와 COMPLETE host admission을 재검사한다.
기존 `OriginalDaemonMember`/`OriginalDaemonOwner`가 실제 store graph와 held creator/daemon을 다시 검사한다.
최초 native factory·signed first/restore custody·독립 GPU 집행·중앙 usage/release/원장/Credit은 기존 경로 그대로다.

## 실패·경쟁·재시작 경계

구성 시도는 중앙 I/O 전에 소비하고 지우지 않는다. 유실/거절/권한 변화는 다시 조립하지 않는다.
단계별 prepared/graph/endpoint/member/source는 같은 assembly가 보존하며,
member 생성 뒤 source 구성 실패도 member를 잃거나 speculative native cleanup하지 않는다.
metadata owner 재시작은 원래 plan/listener/member와 불변 record inode/bytes를 재사용한다.
whole creator 소실은 이 in-memory 조립을 다시 생성해 복구하지 않는다. 기존 signed custody 복구를 사용한다.
socket/파일/서명/metadata 성공은 sole creator·GPU allocation/fence·물리 반환·정산 권위가 아니다.

## 검증 수준과 남은 조건

고정 source1,289·관련10파일 source332/332·197.086초와 새7제품31의존성 prefix332/332·177.333초가 통과했다.
신규24 양쪽 통과·사례 동일·원래4 Popen씩 terminal/JUnit·실패/오류/skip0이며 제품 module379는 새 prefix다.
626payload/current7wheel 일치·Ruff/format/mypy550·보호63/11/45/native62/history가 통과했다.
전체439파일11,111은 수집만·전체 회귀 실행/통과0이다. 새 시험은 실제 로컬 Go 원래 daemon,
pidfd/socket/store/불변 record를 사용한다. host/S1/PID1/중앙/Pod/GPU 양성은 명시적 TEST다.
기존 중앙 member API 시험의 DB는 새 `/tmp` PostgreSQL이고 실제 pilot managed DB 수용이 아니다.
새 제품 wheel prefix의 제품 import와 TEST용 기존 third-party dependency site를 구분한다.
이번은 공식 완전 offline 설치/API/CLI/worker 여정을 다시 실행한 증분이 아니다.
최소 prefix의 별도 CLI 자식이 runtime 의존성을 찾지 못해332중331통과/1실패했다.
독립 child import 원문은 `ModuleNotFoundError: cryptography`를 확인한다.
부모에 추가한 TEST dependency site는 자식에게 상속되지 않는다. 실패 prefix를 보존하고
현재 uv.lock export와 hash가 동일한31의존성/7제품 wheel을 별도 새 prefix에 offline 설치했다.
테스트 harness의 pytest/pgserver 등 기존 dependency site 사용은 별도 표시하며 제품 import는 새 prefix를 대조한다.
처음 새 시험 driver가 예전 interpreter를 지정한0건 실행도 보존하고 pytest 전의 prefix assertion 실패로 구분한다.

첫 예비17건은16통과/1실패(원래 creator RPC 범위 없는 TEST 경쟁 호출)였다.
첫 회귀328건은327통과/1실패(기존 gpu_host_runtime 누락 음성 시험의 pre-builder 거절)이고
후자의 원인은 미확정이다. 후속 통과만으로 원인 해결을 선언하지 않는다.
추가 예비4건은3통과/1실패였으며 상위 Plan decode가 이미 입력을 분리하는데 TEST가 외부 alias 변경을
가정한 기대값을 수정했다. 제품 gate 완화·과거 원문 삭제는 없다. 예비 통과는 최종 수에 합산하지 않는다.

현재 pilot에 대한 새 source/S1/host/GPU/예약/SQL 효과는 없다. 마지막 실제 image350/node capsule416은
직전 기록이며 이번 소스 rollout/현재 cluster 재검사로 표시하지 않는다.
직전 실제 same tenant `CreditExposureUncertain`/기존 Unknown을 보존하며 새 tenant/project로 우회하지 않는다.
hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW 정확한 platform-parent의
동일 격리 pilot 승인은 유지한다. 다음 실제 효과 전에 원래 UID/boot/subject와 현재 권한·대상 영향을 대조한다.
이 승인을 중앙 과거 Unknown 해제 권한이나 다른 host/경로/권한의 포괄 승인으로 바꾸지 않는다.

다음 필수 착수는 **actual same 적격 중앙 LWS/source/admission/S1와 원래 signed custody를 공급하는 설치 연결**이다.
완료한 파일 설치/ACK/예약 거절을 반복하지 않는다. live-session7 journal을 legacy runtime S1 complete CREATE로
간주하거나 합성 Known/새 key/journal로 보충하지 않는다. 기존 Unknown에 대해 새 source로 과거 누락을 소급 증명하지 않는다.
이어 실제 daemon/owner 소실/GPU 집행/전체 반환/적격 비영 중앙 정산·지원 멀티노드,
같은 actual P2→P3/RC·최종 전체 회귀가 남는다. 첫 팀 배포판은 미완료다.
