# GPU 초기 설치 실패의 원래 CPU sandbox 정리 연결

2026-11-03 KST · 기반 `8a803a17` · v0.829 후속 / schema066 · P1-O3/R2.
[직전 부모/root 공식 명령](original-parent-control-cli.md) · [검증](../evidence/initial-joint-cleanup-2026-11-03.json).

## 실제 결함과 구현

기존 공동 `--cleanup-owned`는 정상 GPU Program/Ready가 있는 실행 graph를 복구해야
CPU 정리에 도달했다. 초기 GPU 설치가 Known pin까지만 진행된 뒤 실패하면 CPU의
기존 deadline/app 정리가 남아 있어도 이 입구에서 거절됐다. 부모 종료는 미정리 CPU를
올바르게 거절하므로, 부모를 먼저 정지하는 방식으로 해결해서는 안 된다.

기존 명령에 **원래 signed GPU 경계로 결정하는 초기 실패 경로**를 연결했다.

```sh
python -m gpu_platform_agent.runtime_gpu_host_runtime --cleanup-owned /PRIVATE/original-owned-recovery.json
python -m gpu_platform_agent.runtime_gpu_host_runtime --stop-owned-parent /PRIVATE/original-owned-recovery.json
python -m gpu_platform_agent.runtime_gpu_host_runtime --detach-owned-root /PRIVATE/original-owned-recovery.json
```

승인된 실행 노드의 원래 host view/설치 Python에서 운영한다. 원래 creator의 Known
종료와 닫힌 원래 member 목록을 먼저 확인하고 해당 snapshot을 승인한 기존 Owned
선언을 쓴다. CPU 정리는 S1 snapshot을 바꾸지 않으며 후속 부모3/root2 인계는 직전
공식 계약 그대로다. 새 flag, profile, 상태 권위, allocator나 회계기는 만들지 않는다.

| 원래 이력 | 정리 경로 |
| --- | --- |
| 정상 GPU Ready와 원래 CPU | 기존 정상 공동 복구·GPU app→CPU 정리 |
| GPU NotReady·원래 Known pin/link·빈 GPU app 이력·원래 CPU | 기존 control-only graph + 기존 CPU handler의 정리만 수행 |
| pin/원문/creator/목록 누락, Unknown pin, 다른 workload 또는 GPU app 기록 존재 | 초기 실패 경로 거절·발견/대체/Ready backfill 없음 |
| CPU 정리 Intent만 남은 Unknown | 기존 handler의 Unknown lookup·재실행 금지·부모 정리 권한 없음 |

`needs_initial_cleanup`는 원래 root journal의 서명 검증 결과로 경로만 선택한다.
일반 복구 실패를 잡아 다른 current provider로 fallback하지 않는다. NotReady 선택은
GPU 권한이 아니다. 기존 `_restore_graph(..., _installation_control_only=True)`가
원래 Known pin/link·creator Known `done`·닫힌 inventory·빈 GPU app 이력을 실제
lock 아래 재검증한다. 이 경로는 정상 Ready graph로 위장하거나 GPU handler에
state/create/start/device/kill 권한을 주지 않는다. 부모/root 종료도 자동 호출하지 않는다.

## 원래 공동 소유권과 현재성

새 concrete `OriginalInitialSandboxCleanup`은 원래 control-only GPU graph와
`restore_owned_sandbox`의 CPU owner만 결합한다. 같은 S1/plan/현재 actor/원래
snapshot과 workload binding·group/generation/rank/boot/Pod/start-before/scope를
검사한다. GPU CID들은 서로 다르고 CPU CID와도 달라야 한다. 비슷한 속성의 임의 객체나
다른 workload의 CPU를 결합하지 않는다.

GPU의 기존 flock 집합을 먼저 얻고 CPU의 원래 flock을 얻는다. cleanup lease는 기존
borrower→GPU root→CPU 순서이며 CPU 정리 전체 동안 유지한다. 원래 GPU member
head/sequence를 proof로 고정하고, GPU app 이력·모든 현재 CENTRAL Owned·원래
SELF/PID1/boot/namespace·pin/커널 경계 검사를 재사용한다.

CPU는 자기 기존 `InstalledSandboxCurrent`와 handler의 실제 native/current·연산별
Owned 검사를 통과해야 한다. 기존 `cleanup_sandbox`의 typed owner 허용에 이 구체
초기 실패 owner만 추가했으며, 임의 callback이나 일반 CPU-only 경로의 GPU 검증
생략은 허용하지 않는다. 정상 `OwnedHostRecovery`의 GPU Ready 요구는 유지했다.

CPU의 기존 checked clock에도 GPU control proof를 결합해 느린 CPU HTTP/native IO
전후의 GPU 철회·head/이력 변경을 거절한다. GPU 권한 reader는 기본 custody clock을
유지하므로 CPU→GPU→CPU 재귀 권한 검사를 만들지 않는다. owner/참조/proof·현재
snapshot 변경은 거절한다. 기존 중앙 runtime-permission, journal, handler가 각 효과와
멱등성·Unknown을 소유하며 이 wrapper는 새 효과 구현이나 긍정 권위가 아니다.

입력은 기존 v1의 다섯 필드뿐이다. 초기 실패 공동 정리에서만 `actor="current-self"`를
원래 recovery plan의 새 정리 SELF로 사용할 수 있다. 현재 root/boot/namespace와 원래
parent 밖 위치, pidfd 및 파일/자격 custody를 검사한다. 정상 Ready·CPU-only·GPU-only
정리에 대한 기존 SELF 제한은 유지한다. CRI/keeper/원래 native-FD 인계 옵션을 이
특수 경로에 섞어 다른 graph로 해석하지 않는다.

## 내구 결과와 판정 경계

새 helper는 원래 S1을 빌려 읽으며 새 S1 DB/이력·worker·부모/root effect를 만들지
않는다. CPU 효과는 원래 CPU journal에 기존 Dispatch/Receipt로 기록한다. GPU
journal과 S1은 CPU 정리 동안 불변이다. 종료 시 자동 정리나 새 실행은 하지 않는다.

출력만 잃고 CPU Receipt가 durable이면 같은 입력으로 다시 검사해 Known 효과를
건너뛰고 남은 기존 정리만 수행한다. Dispatch/Receipt 유실의 Unknown은 새 native
효과로 재시도하지 않는다. 원래 Unknown create가 다른 cleanup 뒤에도 남으면
`original_app_cleanup_recorded=false`/CLI exit2이며 부모 종료를 허가하지 않는다.
정리 명령의 재시도는 현재 GPU/CPU 권한과 모든 원래 이력을 다시 검사한다.

`OriginalInitialInstallationSandbox`와 `GPU_native_effects=0`은 이 명령의 범위다.
빈 원래 GPU app 이력은 호스트 전체 GPU 사용0/물리 반환/NeverAllocated의 증거가
아니다. 기존 usage/release·원장·Credit·Unknown 예약은 바꾸지 않는다. 이 정리가
완료됐다고 물리 반환/fence나 새 사용자 실행을 허가하지 않는다.

## 실제 시험·공급 수준

최종 관련22전체파일 **472수집/472실행/472통과·신규30**(library20/CLI10)이다.
별도collect472/실행0과 JUnit의 모든 ID를 대조했다. 파일별 독립 로컬 프로세스·최대6
worker이며 실패/오류/skip/중복/잔여 임시 PG pidfile0·기존 deprecation 경고는 실행당2다.
Ruff check/format6·mypy4(`--follow-imports=skip`)·최종 시험22/후보944파일 SHA를
검증했다. 제품 소스는 최종 관련 회귀 동안 고정됐다. 현재 프로젝트 전수 수집/실행0이다.

원래 S1/서명/SQLite/파일/flock과 API38개의 인증/UoW/새 /tmp PostgreSQL은 실제
로컬 구현이다. PID1/cgroup/BPF/native/권한 HTTP 양성은 TEST이며 실제 GPU 권위가
아니다. 같은 선언 CPU 정리→부모→root, GPU native 거절/Raw 불변, 정상 Ready의 SELF
제한, 다른 workload 거절, GPU/CPU 철회, Intent/효과 직후 철회, Unknown create와
정리 Receipt 유실·재시작·Known 출력 유실·동시 호출·현재 입력/자격 CAS를 검증했다.

초기 CLI fixture는 부모용 `state` 응답만 허용해 CPU 정리의 실제 연산별 Owned 조회에서
실패했다. TEST wire를 보정했고 제품 권한 조건은 완화하지 않았다. library 파일의 첫
20개 중15통과/5실패는 기존 GPU context가 unwind 때 거절을 `GPUCurrentError`로
바꾸는데 TEST가 `HostOwnedRecoveryError`만 예상한 결과다. 두 닫힌 원래 거절을
인정하는 동시에 CPU journal 불변을 추가 확인하도록 강화하고 전체20개를 다시 실행했다.
초기/진단/선택 통과와 직전280개는 최종472에 더하지 않았다. 관찰 timeout으로 시험을
중단·재시작하지 않았다. 정상 CPU/공동 복구·CRI와 기존 부모/root·권한·정산 보호 파일도
새 제품 소스에서 전체 재검증했다.

고정 도구161개로 offline agent wheel439파일을 빌드하고 repository product source
bridge 없이 다섯 모듈 import·실제 `-m` help exit0/없는 cleanup 입력 거절 exit1·파일
생성0을 확인했다. 후보944는 실제940 대비 신규4/기존 변경3/불변937/제거0이며 전체 새
capsule/image의 실제 공급은 아직 하지 않았다. 실제 두 노드/중앙940·source7 유지·새
경로 실제 설치/실행0이다. fresh 공식 GET4/원문92·node/boot/helper/API/가드/gateway·
Unknown6/보류180/청구0/exposure blocked·quota6개 cap2/reserved2·host/GPU/RBAC/
업무 DB 변경0을 대조했다. SQL001..066/uv.lock/원본11/동결45/보존35DB 비기동과
private audit206/직전175 참조를 확인했다. 새 실제 GPU/물리 반환/비영 정산 수용은0이다.

## 남은 실제 수용

현재 실제 R2의 누락된 원래 S1/parent/root 이력에는 이 경로를 적용할 수 없다.
원래 기록을 새로 만들어 과거 누락을 증명하거나 과거 Unknown을 강제 해제하지 않는다.
다음은 필요한 전체 보정의 공식 offline 공급·현재 원래 native/독립 제어의 실제
수용이다. 완료한 CPU/author/packet 준비를 별도 반복 gate로 만들지 않는다. 이어 적격
실제 GPU/LWS·관측/기존 중앙 비영 정산/다중노드→동일P2 공식 사용자 여정→P3 운영·
장애·복구/RC·고정 소스 전체 회귀를 수용한다. 첫 배포판은 아직 미완료다.
