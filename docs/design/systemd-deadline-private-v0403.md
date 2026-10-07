# v0.403 — 원래 PID1 stream의 GPU deadline unit 쓰기

기준 `189203abddd9a8656e2faa5e8cc6b5f4bb77bd1b`/schema062.
검증 자료: [원래 결과](../evidence/systemd-deadline-private-v0403-2026-10-07.json).

## 계약과 구현

기존 `SystemdDeadlineInstaller`·`RuntimeDispatchAuthority`·signed journal을 재사용한다.
marked GPU의 original kernel profile만 `PrivateDeadlineUnits`를 연결한다. 최초 trusted host
설치의 `require_gpu_kernel`과 signed GPU 이력 복원이 같은 plan/reader/private manager를 pin한다.
CPU와 unmarked legacy 이력을 GPU로 승격하지 않는다. 별도 callback/회계기/allocator/키/store/SQL은 없다.
Private manager의 `__call__` argv 표면은 계속 조회 전용이다. 범용 systemd-run/systemctl 실행을 추가하지 않는다.

실제 OS sd-bus codec을 기존 authenticated PID1 socket/pidfd에 연결한다. 새로운 bus 연결이나
busctl/systemctl fallback·경로 재탐색은 없다. exact typed installer/lease·signed Dispatch/command SHA와
plan/controller/worker/policy·reader/manager/original bus·mode/writer/현재 중앙 mask를 I/O 전후 대조한다.
manager lock 진입 전 실제 owner PID를 검사한다. 같은 journal flock/RLock 아래 한 효과 winner만 실행한다.

최초 anchor는 immutable approved plan의 고정 `env -i` anchor command, original parent Slice,
KillMode/control-group·SIGKILL·Delegate·Restart/no·TimeoutStop/1초·null 출력으로만 생성한다.
RuntimeMaxUSec은 효과 직전 현재 시각부터 원래 절대 deadline까지 남은 값으로 줄여 생성한다.
timer는 원래 절대 UTC calendar와 Accuracy/1µs·RandomizedDelay/0·Persistent·RemainAfterElapse·WakeSystem을 쓴다.
동일 StartTransientUnit의 auxiliary unit에는 원래 helper의 고정 anchor-stop command만 넣는다.
auxiliary helper 자체는 시작하지 않으며, 요청자가 executable/argv/property/PID/unit 이름을 선택할 수 없다.
첫 생성 mode는 `fail`이다. 기존 unit이나 다른 invocation을 채택하지 않는다.

ExecStart 쓰기 signature `a(sasb)`와 calendar 쓰기 `TimersCalendar a(ss)`를 닫힌 codec으로 구성한다.
calendar 조회 signature `a(sst)`와 다르다. [systemd v255 원문](https://github.com/systemd/systemd/blob/v255/src/core/dbus-timer.c)
setter를 대조했다. codec은 기존 host scope의 단일 SELF PID 형식과 empty auxiliary bytes도 유지한다.
`Timer.Unit`은 조회 속성이지 transient setter가 아니다. 쓰기에서 제외하고 고정 timer/helper basename 일치를
검사하여 [원래 systemd의 암묵적 helper 연결](https://github.com/systemd/systemd/blob/v255/src/core/timer.c)을 사용한다.
첫 고정 소스919건은 통과했지만 이 조회 속성을 쓰기 속성으로 잘못 넣었던 원문·manifest·JUnit을 보존한다.
그 통과를 실제 PID1 수용으로 보지 않는다. 원래 네 Popen 모두 종료한 뒤 보정하고 새 root에서 재검증한다.

효과 전 같은 stream의 `HostJobWatch`로 JobRemoved match·Subscribe를 완료한다.
그 느린 I/O 뒤 현재 권한/원래 stream과 stop invocation을 다시 검사한다. accepted job literal path는
완료 receipt가 아니다. 같은 unit·job/id의 원래 signal에서 `done`을 받아야 기존 installer readback으로 진행한다.
canceled/timeout/failed/dependency/skipped, 다른 job/unit/id, 관측/응답 손실은 기존 Dispatch/Unknown으로 남긴다.
원래 5초 RPC/관측 상한을 늘리지 않는다. watcher만 닫으며 새 job 조회/이름 matching/재시도는 하지 않는다.
job 관측은 일시적 IO 결과다. 내구 accepted-job 복구 권위로 주장하지 않는다.

Owned actor는 원래 member의 signed anchor/timer/helper invocation이 있는 unit만 StopUnit/fail로 중지한다.
이전 creator/shim의 생존이나 새 source/allocation/deadline grant는 필요하지 않다. helper invocation 원문이 없으면
Dispatch 전 거절한다. stop 전·Subscribe 후에도 같은 original invocation이어야 한다. optional ResetFailedUnit은
같은 original invocation이 계속 `failed`이고 이 port가 원래 stop/done을 관측한 경우에만 한 번 실행한다.
stop/reset 결과 유실은 기존 Unknown이며 actor/서비스 재시작에도 다시 실행하지 않는다.
기존 Receipt/Observation/kernel custody의 형식·record ID·중앙 usage/release/원장/Credit/CAS/원자 감사는 유지한다.

## 검증 수준과 남은 작업

TEST PID1/root/BPF/unit/job 효과와 실제 로컬 signed SQLite/harmless ELF를 구분한다.
별도로 실제 libsystemd socketpair 메시지에서 ExecStart/calendar/auxiliary bytes와 empty reply를 검증한다.
codec 수용·TEST unit의 성공은 실제 PID1 unit 설치/GPU allocation/fence/물리 반환/중앙 정산 수용이 아니다.
소스/새 설치본의 동일 사례·실패/권한 철회/경쟁/재시작·offline/새 /tmp PG/정적/보호 결과는 검증 JSON을 따른다.
전체 수집은 전체 실행/통과가 아니다. 과거 v400/v397/v396의 원인 미확정 실패도 계속 보존한다.

이번 Owned 경로는 여전히 original root 설치 원문을 보존한 member만 지원한다.
앱 device/native 정리 뒤 원래 unit을 중지하며, parent stop/root detach나 전체 반환을 추론하지 않는다.
trusted 운영 member builder의 concrete final spec/native/root/bundle/manager 입력 전체 연결과
기존 내구 이력의 전체 original member/root reference·공유 graph 복구가 다음 P1-O3다.
동일 승인 host 조합은 재요청하지 않고 실제 효과 직전 최신 대상·권한·영향을 확인한다.
actual GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/멀티노드 → 동일 actual P2 offline 여정 →
P3 배포/복구/RPO/RTO/고정 RC·최종 전체 회귀가 남는다. 첫 배포판 완료가 아니다.
