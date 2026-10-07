# v0.397 — 최초 검증 완료와 worker 시작의 구분

기준 `360227c8adabdb22945283741f6f6f3f42dd8ca0`, 개발 v0.397, DB schema062.
첫 배포판은 미완료다. 이번 변경은 P1-O3의 기존 metadata 시작 경합 보정이며
새 GPU 권위·source·DB·키·회계기·선택 기능을 추가하지 않는다.

## 확인된 결함과 보정

`_ListenerOwner.run`은 `running` 잠금을 잡은 **뒤** 최초 `_accept_current` 검증을
수행하고, 성공하면 기존 `accept_ready`를 설정한다. 따라서 `running.locked()`는
최초 검증 완료 신호가 아니다. 원래 launch owner의 최초 검증을 TEST에서 잠시
보류하면 기존 `OriginalDaemonMember.prepare`가 완료 전 `current()`를 호출하는
경합을 재현할 수 있었다. 변경 전 동일 제어 시험은 1실패이며 원래 응답/Finish를
drain했다. native 효과를 시작하지 않았다.

다섯 기존 경로가 이미 있는 `accept_ready`를 기다리도록 보정했다.

- `runtime_cri_control.PreCreateControl._start`
- `runtime_daemon_supply.OriginalDaemonMember.prepare`
- `runtime_daemon_enrollment.OriginalDaemonMemberPlan.install`
- `runtime_sandbox_launch.OriginalSandboxLaunchInputs.serve`
- `runtime_sandbox_service.OriginalSandboxService.start`

같은 원래 worker·owner·리스너·plan/member를 사용한다. 기존 5초 제한,
thread 생존/실패 검사와 후속 현재 권한·kernel·lease 검사는 유지한다.
enrollment 재생 응답도 같은 source의 검증 완료와 살아 있는 worker를 요구한다.
신호는 worker 종료 시 기존 `finally`에서 지워진다. positive current cache가 아니며
allocation/fence/physical release/정산 권위도 아니다.

## 실패·경쟁·재시작

새 시험 8건은 최초 검증 보류 중 premature current/prepared/enrolled 차단,
검증 실패, worker 조기 반환, 소비된 시도 재생 거절, 원래 자원/불변 진단 보존,
같은 CPU service owner/plan/assembly/ports와 record bytes/inode의 재시작을 확인한다.
이미 수락한 작업은 원래 handle로 drain한다. TEST 관측 제한을 제품 제한 연장,
효과 취소·재실행 또는 Unknown/예약/Credit/slot 해제로 사용하지 않는다.
기존 중앙 usage/release·원장·Credit·CAS·불변 이력·원자 회계/감사는 변경하지 않았다.

## 이전 종료 실패와의 구분

v0.396의 source 회귀 2,308건 중 1건은 prepared를 통과한 뒤
`finished-denied` 관측에서 `error`가 나온 **종료 단계**였다.
[이전 증거](../evidence/runtime-gpu-host-member-v0396-2026-10-07.json)를 보존한다.
이번 변경 전 같은 사례를 원래 네 프로세스로 4회 반복했지만 모두 통과했다.
이는 unique 1사례이지 4개의 비중복 회귀 시험이 아니다. 원래 첫 모듈 문맥의
별도 4모듈/122건도 통과했다. 관측 wrapper의 timing overhead를 명시하고
원래 결과·drain·제품 제한을 유지했다. 종료 실패를 재현하지 못했으므로
컴파일 부하나 이번 시작 경합이 그 원인이었다고 결론 내리지 않는다.

예비 새 시험은 5/5 통과 후 별도 3건 중 2통과/1실패였다. 후자는 enrollment의
TEST pause가 worker 시작 전 publication 검사에 걸린 시험 주입 오류다.
`running.locked()`인 최초 worker 검증으로 주입 위치를 한정한 재시험 1건은 통과했다.
예비·반복·문맥·source·wheel 수를 합산하지 않는다. 원래 실패 자료를 보존한다.

## 실제 영향과 남은 필수 수용

이번에는 실제 클러스터 요청·exec·host/mount/RBAC/NET/BPF/GPU 효과·managed DB
접촉·Unknown 변경을 하지 않았다. 로컬 DB는 새 `/tmp` PostgreSQL만 사용했다.
기존 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·
RW platform-parent 조합 승인은 유지하며 같은 범위를 반복 승인 요청하지 않는다.
실제 효과 직전에는 원래 대상/UID/boot/권한/held resources와 구체 영향을 재확인한다.
과거 FD census와 image350/payload9b8e9c8/native pair365는 이번의 새 actual 증거가 아니다.

다음 필수 티켓은 P1-O3 설치본 CPU source publication 거절의 단계별 진단·보정이다.
이후 운영 native-current/driver-FD provider와 전체 original
owner/Owned parent/root/app 복구 연결이다. 같은 실제 GPU 집행·철회·race·재시작·
전체 반환 → 적격 중앙 비영 정산/지원 멀티노드 → 동일 actual P2 사용자 여정 →
P3 복구/RPO/RTO·고정 RC와 최종 전체 회귀 순서를 유지한다.
fixture/ACK/준비/부재를 실제 GPU 수용으로 올리거나 과거 Unknown을 강제 해제하지 않는다.

고정 소스의 최종 결과와 재현 원문은
[검증 기록](../evidence/runtime-accept-readiness-v0397-2026-10-07.json)에 둔다.

## 최종 검증과 남은 실패

고정 source1,248·관련18파일472 수집/실행/통과·실패/오류/skip0·원래 네 프로세스
모두 terminal·전후 소스 동일·728.235초다. 새 시작 시험8건도 모두 통과했다.
새 wheel-only7파일186 수집/실행 중 **185통과/1실패**·오류/skip0·244.161초다.
제품 module347은 새 prefix에서만 로드됐고 개발 제품 bridge는 없다.
새 시작 시험8건은 설치본에서도 통과했지만 설치본 관련 회귀 전체는 통과하지 않았다.
실패는 `test_actual_containerd_readonly_parent_keeps_CID_and_listeners_private[457]`
line367의 source publication `rejected=False` 기대에 `True`가 반환된 것이다.
원래 실패와 네 프로세스/원문을 보존했다. 단일 단계 진단의 첫 시도는 TEST Go
환경 누락으로 setup 오류1이었다. 올바른 기존 TEST 환경으로 새 fixture에서 수행한
단일 진단1건은 통과했고 prepare 약0.847초·assembly prepare0.650초·serve0.161초였다.
첫 native 시작은 없었고 원래 fixture를 drain했다. 이 단일 통과가 묶음 실패를
해결하거나 대신하지 않는다. 정확한 실패 원인은 미확정이다.

전체417파일10,450개는 **수집만**이며 전체 회귀 실행/통과0이다.
fresh offline7제품/31의존성/27entrypoint/609payload·새 /tmp PostgreSQL의 공식
API/CLI/worker 재시작6/dump restore·Ruff/format1,079/비증분 mypy533·보호 검사 통과다.
이는 로컬/합성 runtime 여정이며 실제 GPU 집행·반환·중앙 정산·P2/P3/RC 수용이 아니다.
