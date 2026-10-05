# v0.329 — pause CPU 실행 입력과 기존 native journal 연결

2026-10-05 KST, 기준 `ead309c` / v0.328 / DB schema062.
[검증](../evidence/runtime-sandbox-execution-v0329-2026-10-05.json)을 실제 결과의 기준으로 사용한다.
첫 팀 배포판은 미완료다. 이번 범위는 P1-O3의 독립 로컬 실행 연결이며 actual pause daemon 설치/GPU 수용은 아니다.

## 계약과 구현

`runtime_sandbox_execution.py`의 `SandboxExecutionTarget`은 원래 allocation-free member,
accepted store receipt hash/실제 CID, exact OCI bytes hash와 installer policy hash를 고정한다.
GPU allocation ID/hash/GPU0나 engine image를 대체 입력으로 쓰지 않는다. 신규 profile로 target hash를
domain-separate하며 기존 GPU target/journal binding/운영 bootstrap bytes는 변경하지 않는다.
중첩 WorkloadBinding을 native 전에 분리·재검증한다.

`prepare`는 기존 `OriginalSandboxMemberPreparation`의 같은 metadata lock와 original creator lease에서
중앙 준비/current/TLS owner graph를 전후 확인한다. accepted 원래 receipt 없이는 진행하지 않는다.
installer가 공급한 pause image reference·archive/config·materialized rootfs는 기존 `ImageRootfs`로 검증하고
config raw bytes hash를 해당 image descriptor에 대조한다. 명령/env/cwd를 image config에 그대로 대조한다.
이는 caller argv·OCI hash만으로 실행 내용을 승인하는 경로가 아니다. 입력·graph 유실은 기존 lost latch를
고정하며 receipt를 새 신원으로 재채택하지 않는다. pull/extract/OCI 수정은 없다.

이번 닫힌 CPU profile은 readonly rootfs, 비-TTY/noNewPrivileges, 빈 capability 집합,
별도 mount/pid/ipc/uts/cgroup namespace 및 installer가 지정한 원래 CNI network namespace,
자기 CID cgroup `/gpu-platform/pause-<CID>`를 요구한다. CPU 1..1000 millicores·memory 4..256MiB의
명시적 installer 한도에 exact period/quota/memory를 대조한다. 이 수치는 **사용자 GPU 프로그램의 새 quota가
아니라 이번 pause profile의 지원 범위**다. deny-all 및 여섯 표준 character pair의 rw만 허용하며
GPU/wildcard allow/device creation/host bind/hook/추가 OCI 필드·bool/float 위장은 거절한다.

**현재 이 profile은 mounts/devices가 비어 있는 제한된 OCI만 지원한다.** 원래 containerd 기본 pause OCI의
mounts/capabilities/추가 필드를 자동 승인하거나 silently rewrite하지 않는다. 실제 설치자는 원래 CRI 생성
경로에서 이 profile과 맞는 pause image/OCI를 독립적으로 공급하고, 원래 namespace/cgroup/rootfs의
kernel custody와 read-only snapshot 수명을 보장해야 한다. 기존 store record hash의 image와 공급한 image의
concrete 연결 및 production hook/transport 조립은 다음 필수이며 이번 helper 성공으로 수용하지 않는다.

## native 실행·복구의 재사용

기존 `scoped_runtime_guard.invoke`에 명시적으로 구별된 `CurrentSandboxRuntime`을 연결한다.
pause에 GPU `allocation_current`는 없지만 현재 native permission/ownership/source/독립 deadline/boot,
원래 start-before/binding expiry/fence 검사는 그대로 필수다. 중앙 준비 자료·ACK가 true native 권한으로
변환되는 reader는 없다. GPU `CurrentRuntime`을 pause에 쓰거나 그 반대를 하는 것은 거절한다.

기존 `RuntimeDispatchAuthority`/`SignedDispatchJournal`을 그대로 사용한다. 동일 member/accepted receipt와
installer lease/policy를 pin하며 그 lease를 current→durable intent→native I/O→result까지 보유한다.
새 journal/key/allocator/fence/SQL/회계기는 없다. pause에는 allocation snapshot/device/systemd-unit 작업을
허용하지 않는다. NewAdmission에만 같은 원래 central/store/TLS graph를 반복 검증하고 GPU allocation reader/
GPU device gate를 붙이지 않는다. 독립 native current/deadline reader는 installer의 명시적 필수 책임이다.

기존 `ScopedRunc`의 pinned binary/root/bundle·sealed ELF·고정 argv/FD/env·bounded output/timeouts를 재사용한다.
CPU policy 없는 pause adapter와 GPU policy를 섞은 adapter는 거절한다. Create/Start의 native 전후에는
exact OCI 및 original image/rootfs를 다시 검사한다. 실패·timeout·signal·post-effect 변화는 원래
Dispatch를 Unresolved로 보존하고 재실행하지 않는다. 성공 receipt의 Known replay는 current permission/
ownership을 검사하되 NewAdmission graph/image/source/expiry를 다시 요구하지 않는다.
Owned kill/delete/State에도 잃은 준비 graph를 강요하지 않는다. 종료/State가 물리 반환이나 GPU fence 증거는 아니다.

## 실제 시험과 경계

최종 시험 결과는 연결된 JSON을 따른다. 개발 중 focused 30/37/38 통과와 readonly 타입 보완 전 소스의
중간 결과/source gate 실패는 최종 회귀 합계에 더하지 않는다. immutable manifest를 실행 전후 대조한다.
최종 관련30파일 수집/실행/통과 **1,189/1,189/1,189**·실패/오류/건너뜀0·비중복250/170/232/142/395 exit0다.
전체357파일8,667은 수집만이다. fresh offline wheel7/dependency31/console27·5개 주요 module의 wheel-only import,
전체566 runtime payload source bytes 일치·Ruff/format5/mypy4와 보호63/11/45를 확인했다.
`test_runtime_sandbox_execution.py`는 실제 offline image bytes/rootfs·sealed local ELF/subprocess·기존 signed
SQLite journal의 create/start/Known reopen/timeout/signal/32경쟁/commit-response loss/Owned cleanup,
image·OCI·graph 변조/intent 후 철회/window expiry/원래 lease 전 구간 보유를 시험한다.
ELF는 기존 C fixture이며 **runc/container/pause/GPU 실행이 아니다**. 중앙/native 권한/Pod/TLS/CNI/creator는
명시적 fixture다. 관련 기존 API 시험은 새 /tmp PostgreSQL을 사용한다. API fixture와 실제 pilot 수용을 구분한다.
native Go/overlay/Go manifests는 변경하지 않으며 이전 v0.328 race/build 결과는 이번 재실행이 아니다.
SQL001..062/uv.lock/원본11/동결45를 보존하고 보존35DB는 시작·migrate하지 않는다.

## 다음 필수 개발·시험

1. 원래 daemon pause store hook/transport에서 approved image/config/OCI와 concrete CPU native current/deadline을
   이 같은 member/installer/lease/dispatch에 연결한다. 실제 upstream OCI와의 지원 차이를 명시적으로 조립하고
   host bind/capability/default-positive 우회 없이 scoped CPU Create/Start 및 실패·철회·Owned 복구를 수용한다.
   현재 `native/daemonport/source.go`의 Begin/CompileOriginalCreate와 `runtime_daemon_supply.OriginalDaemonMember`는
   GPU container 전용이며 pause용 `WithOriginalSandbox` reader는 아직 그 공급 port에 등록하지 않았다.
   이 실제 연결부가 다음 수정 지점이다. 기존 GPU decoder에 CPU target/가짜 allocation을 넣는 방식은 사용하지 않는다.
2. 전체 manager listener/held handles/custody 수명·기존 signed bootstrap/Known/Unresolved 복구와 GPU native
   current/allocation effect/result/Open, RC 부하·지연을 완결한다. 이미 완료한 CID/grouping/build-pair·중앙 준비와
   CPU dispatch 연결을 반복하지 않는다. 기존 exact pilot 승인·영향 범위와 대조해 관련 실제 작업을 진행한다.
3. offline 실제 GPU 전체 반환/같은 LWS 비영 정산/다중 노드/진척·ETA/중지·drain → 같은 offline P2 공식
   API/CLI/worker 사용자 여정 → P3 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC를 완료한다.
   404/관측 누락/timeout/fixture로 Unknown 예약·Credit·slot을 해제하지 않는다.
