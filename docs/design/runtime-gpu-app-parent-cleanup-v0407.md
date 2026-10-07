# v0.407 — 전체 original app 정리와 original parent 종료

기준 `6397864f80c8e5a5c6d878b0ef0e58a4add1f227` / DB schema062.
[현재 상태](status.md) / [잔여 작업](../handoff/sol-development/04-remaining-work.md) /
[검증](../evidence/runtime-gpu-app-parent-cleanup-v0407-2026-10-07.json).

## 계약과 구현

`runtime_gpu_app_cleanup.cleanup_apps`는 v406의 닫힌 exact original graph만 받는다.
기존 원래 journal flock과 모든 member의 기존 reentrant authority lease를 유지한다.
borrower들을 먼저, root를 마지막에 잡아 기존 borrower→root 읽기 참조와 같은 순서를 쓴다.
새 global mutex/store/key/schema/회계기를 만들지 않는다.

원래 서명 이력에 해당 설치/dispatch가 존재하는 member만 기존 installer로 정리한다.
순서는 timer stop → 알려진 helper stop → device deny → native kill/delete → anchor stop이다.
원래 native dispatch는 실패 exit여도 부분 효과 가능성이 있어 kill/delete를 요구한다.
원래 unit의 같은 invocation stop과 device/native Receipt를 확인한다. 원래 intent가 없는
member에는 효과를 보충하지 않는다. 이는 기록된 dispatch 없음이지 GPU FD/context 없음의 증명이 아니다.
모든 member의 현재 중앙/native Owned mask를 시작 및 각 효과 전후 재검사한다.
실패/Unknown은 원래 경로에서 조회만 하고 재실행하지 않는다. 기존 부분 Receipt를 남긴다.
원래 creation Unknown은 다른 정리가 통과해도 지우지 않으며 전체 완료 prerequisite를 만족하지 않는다.

`OriginalGPUParentStop`은 같은 graph/현재 독립 root actor와 원래 PID1 recovery manager만 받는다.
먼저 전체 app 정리와 원래 creator stop의 정확한 `JobRemoved: done` 기록이 있어야 한다.
전체 exact inventory digest·모든 member의 원래 signed head/sequence를 기존 S1 events/hash chain에
`HostParentStopIntent → HostParentStopJob → HostParentStopResult`로 보존한다. 새 테이블/DB/key는 없다.
BEGIN IMMEDIATE·원래 plan/operator/job·전체 head refs CAS와 불변 replay를 유지한다.

원래 parent의 unit Id/Description/InvocationID·active 상태·Slice ControlGroup·cgroup inode와
현재 actor/PID1 birth/boot/namespace를 검사한다. 원래 인증된 private PID1 stream에서
parent 전용 JobRemoved listener를 효과 전에 Subscribe하고 exact parent `StopUnit(..., fail)`만 허용한다.
creator listener를 parent에 재사용하거나 새 bus에서 결과를 발견하지 않는다. typed manager는 같은 unit을 재호출하지 않는다.
내구 intent 뒤와 모든 느린 I/O 전후 원래 참조·bootstrap·signed heads·현재 중앙 Owned 권한을 대조한다.

parent가 종료된 뒤에는 기존 graph의 native 경로가 원래 S1 snapshot mismatch로 계속 차단된다.
이 exact control session은 원래 actor/PID1와 원래 중앙 Owned mask를 검증해 같은 job 결과만 수용한다.
이는 parent가 사라진 뒤의 GPU/native 양성 provider가 아니며 allocation/source/deadline grant를 만들지 않는다.
동일 actor의 일시적인 관찰 timeout은 같은 원래 listener/job에서만 계속 기다릴 수 있다.
전체 actor 재시작·reply loss에서는 없어진 unit/404/inactive를 완료로 해석하거나 StopUnit을 반복하지 않는다.
`recorded_parent_stop`은 알려진 과거 job의 metadata 조회만 제공하며 현재 권위나 native 복구를 제공하지 않는다.
terminal failed/canceled/timeout/dependency/skipped는 done과 구분해 그대로 보존한다.

## 물리 반환과 root detach 경계

app/parent 정리 기록은 GPU FD/context/DMA 종료·전체 fence·물리 반환·정산 권위가 아니다.
모든 physical release / settlement / allocation authority 비트는 false다.
API404·Pod 종료·관측 누락·빈 original app journal·합성 fixture로 이를 승격하지 않는다.
기존 중앙 usage/release·원장/Credit·예약/호출 slot은 변경하지 않는다.

root detach는 이번 구현에 포함하지 않았다. 다음 단계는 같은 원래 root journal의 intent/result와
원래 프로그램 FD/ID/load time/owner/tag·root inode를 연결하는 control-only 복구다.
Linux v6.8 cgroup detach는 MULTI에서는 original program을 찾아 제거하지만 legacy slot에서는
입력 program과 무관한 첫 entry를 고른다. cgroup detach syscall에 attach flags/expected revision을
지정해 이 mode 경쟁을 CAS로 막을 수도 없다. 따라서 마지막 query와 syscall 사이에 다른 privileged
actor가 mode를 바꾸지 않는 소유/직렬화 경계와 지원 커널을 실제로 검증해야 한다.
단순 query 두 번을 non-cooperative host-root 경쟁에 대한 원자적 안전이라고 보고하지 않는다.
[Linux cgroup 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/cgroup.c),
[Linux syscall 구현](https://raw.githubusercontent.com/torvalds/linux/v6.8/kernel/bpf/syscall.c).

같은 승인 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
조합은 재요청하지 않는다. 실제 효과 직전 최신 namespace/node UID·boot/권한/영향을 대조한다.
외부 GPU FD 소유자의 종료/이동/whitelist나 root 프로그램의 임의 교체로 시험을 통과시키지 않는다.
보존35DB는 접촉하지 않고 로컬 DB 시험은 새 /tmp PostgreSQL만 쓴다.

## 검증과 필수 다음 작업

실제 로컬 S1 SQLite·signed 원래 member journals·harmless ELF와 TEST host/PID1/BPF/job port를 구분한다.
신규 app/parent 계약·철회·invocation/head drift·경쟁·응답 유실·whole actor 재시작과 기존 manager 회귀를 검증한다.
고정 source1,270·직접 관련17파일 source576 수집/실행/통과·350.170초·실패/오류/skip0이다.
fresh offline7제품/31의존성/27entrypoint/619payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore가 통과했다.
새 설치본 동일17파일576 수집/실행/통과·350.191초·실패/오류/skip0이다. 원래 네 Popen씩 모두 terminal이다.
신규 app20/parent18/typed parent protocol1 양쪽 통과·사례 정확히 일치·source 전후 동일·세 단계 비중복이다.
주 interpreter 제품 module379의 새 prefix를 확인했다. 기존 TEST peer repo import는 남고 all-child wheel-only는 아니다.
전체427파일10,766은 수집만·전체 회귀 묶음 실행/통과0이다. 예비/소스/설치 수를 합산하지 않는다.
Ruff/format1,101/비증분 mypy543·보호63/11/45/native62/history·private77/이전 v406 private78 SHA 대조 통과다.
예비 TEST query dispatcher 오류와 실제 S1 worker SQLite thread 경계를 보정하고 원래 JUnit을 보존했다.
제품 admission 조건을 완화하지 않았다. 기존 의존성/TEST fork deprecation 경고도 보존한다.
v400 source 재시작·v397 publication·v396 종료의 미확정 실패는 이번 부분 통과로 덮지 않는다.
원래 pilot의 UID/boot/Ready/GPU와 Pod 생성 권한을 RO 대조하고 기존 helper의 RO exec2 FD 표본3/6을 보존했다.
미독0·spark vanished3이며 반환/권위 증거가 아니다. 실제 변경/BPF/GPU/Secret/보존35DB 접촉0이다.
agent wheel SHA256 `d45bd1ea33264f86a8c9cc8c3149082c0cd2b555bcd6ae7ba799d98c992aa9da`,
설치 parent module SHA256 `1ca21e54467a3d5c90c6bf4173ebc23a45e991824393e8e300cdae8fd47992a5`다.

다음 P1-O3: original root의 stop-detach/control 복구와 위 mode 경쟁 경계 검증 → 실제 PID1/GPU 집행·
전체 반환·적격 기존 중앙 비영 정산·멀티노드 → 같은 actual P2 offline 공식 API/CLI/worker 여정 →
P3 배포/장애/복구/RPO/RTO/고정 RC·최종 전체 회귀다. 선택 UI나 부가 기능을 추가하지 않는다.
첫 배포판은 미완료다.
