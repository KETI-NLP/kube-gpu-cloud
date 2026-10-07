# v0.399 — 원래 GPU deadline의 서명 커널 custody

기준 `fa9280396fa1308a42d3f7086ed6a5eace45e60e`/DB schema062.
[현재 상태](status.md)/[검증](../evidence/runtime-gpu-deadline-kernel-v0399-2026-10-07.json).

## 문제와 범위

P1-O3의 운영 GPU current 연결에는 원래 독립 deadline의 provenance가 필요하다.
기존 CPU 경로에는 최초 anchor 커널 snapshot과 timer 연결이 있지만 GPU에 CPU profile을
적용하거나 unit 이름/InvocationID만으로 이를 대체할 수 없다. 이 증분은 GPU용 최초 producer를
기존 OS installer와 signed dispatch journal에 연결한다. GPU current/driver-FD의 전체 provider나
물리 반환·중앙 정산 수용을 완료하는 증분은 아니다. 새 observer/권위/DB/키/회계기는 만들지 않는다.

## 원래 설치와 효과 순서

`OriginalGPUHostRuntime.prepare_native`는 원래 host admission·caller/current 검사 뒤,
root/unit/grant 효과 전에 `require_gpu_kernel(runtime, original_shim)`을 호출한다.
이는 trusted 설치 연결이며 사용자 요청에서 선택하는 flag가 아니다. 다음을 검사한다.

- 같은 gpu_managed·비진단 plan/target scope와 authority의 원래 host admission.
- exact PrivateSystemdManager, 같은 원래 host의 승인 policy, original creator와 shim worker.
- 같은 private stream/peer의 현재성 및 reader 참조. read/write 모두 같은 manager를 사용한다.
- 기존 unit 이력이 모두 GPU kernel 필수 marker를 갖는지. 과거 unmarked GPU를 승격하지 않는다.

기존 lease/intent/CAS로 첫 dispatch를 한 번 소비한다. 원래 service InvocationID·MainPID·boot·
실제 ShimIdentity와 cgroup2 inode를 capture하고 original pidfd/group handles를 보존한다.
GPUDeadlineAnchor를 기존 journal에 먼저 기록한 뒤 Receipt를 기록한다. timer는 이 원래 anchor의
동일 핸들을 성공 검사 뒤 이관하며 GPUDeadlineKernel → Receipt 순서를 따른다. 다른 프로세스나
같은 이름의 새 unit을 capture하여 retry하지 않는다. 느린 I/O 뒤 manager/reader mode와 권한을 재검사한다.

## 닫힌 계약과 CPU 호환

GPU profile은 `runtime-gpu-deadline-anchor/v1`, `runtime-gpu-deadline-kernel/v1`다.
pid/birth/boot/root/executable/cgroup/namespace 필드 문법만 CPU 계약에서 재사용하고,
GPU managed parent의 service 경로를 별도 검증한다. custody는 plan.anchor_group과 정확히 대조한다.
snapshot 디코딩은 구조 검사일 뿐이며 설치 복원은 검증된 원래 signed journal에서만 수행한다.
anchor와 timer profile/plan/target/service/kernel 필드가 일치해야 한다. GPU event의 record ID는
별도 domain을 사용한다. CPU 기존 profile·record ID·operation state 모양은 유지한다.
공통 저수준 pidfd/cgroup mechanics의 type policy도 pin하여 CPU/GPU target fallback을 거절한다.

## 손실·경쟁·복구 경계

첫 winning dispatch만 capture한다. publication/Receipt 손실·권한 철회 뒤 원래 handles와
Unresolved 이력을 유지하며 재실행/새 capture/Unknown 해제를 허용하지 않는다. timer intent가
남은 경우 이를 timeout으로 성공/반환으로 바꾸지 않는다. close는 획득한 로컬 handles만 닫는다.
재시작은 기존 key/target/journal의 원래 signed snapshot을 읽고 원래 PID birth·cgroup inode·
namespace·invocation을 재검사한다. exit/replacement/변조는 deny다. 이것은 metadata journal 복구이며
전체 original creator/owner/Owned parent/root/app 복구나 새 owner 채택은 아니다.

`launch_gate`와 GPUDeadlineKernelCustody는 기존 권한 ceiling을 false로 유지한다.
현재 concrete GPU provider·allocation issuer/driver-FD·source head/ACK와 중앙 권한의 AND 연결이
완료되지 않은 동안 kernel readback/fixture/OS receipt만으로 독립 deadline 또는 실행 권한을 주지 않는다.
API404/Pod 종료/관측 누락/ACK/job done을 fence·물리 반환·정산 권위로 해석하지 않는다.
중앙 usage/release·원장·Credit·불변 감사·원자 회계·Unknown 보존은 그대로다.

## 검증 수준

새 전용 시험은 real signed journal/locks를 사용하되 PID1/root/private stream/S1/cgroup/pidfd의
양성은 명시적 TEST ports다. host unit/BPF/GPU/driver-FD effects는 없다. 기존 root→deadline→grant
순서 시험의 TEST-only OS ports는 이 필수 연결을 별도 mock하고 새 전용 시험에서 실제 제품 계약을 검사한다.
32건: 최초 capture/이관/서명 복원, anchor/timer 경합, exit/birth/inode/namespace 손실,
publication 전후 실패, 닫힌 profile/필드, 원래 worker/controller/policy/plan mismatch,
legacy 승격·CPU/GPU 혼용·type-policy 변경 거절, kernel 기록 직후 권한 철회/Unknown 보존.
고정 소스1,251·관련21파일732 수집/실행/통과·708.235초, 새 wheel-only 동일732 수집/실행/통과·394.181초다.
추가32건 양쪽 통과·실패/오류/skip0·원래 네 Popen씩 모두 terminal·소스 전후 동일이다.
설치본 제품 module372는 새 prefix이며 개발 제품 bridge가 없다. 같은 고정 소스 JUnit fixture 포함
시간으로 wheel 묶음만 균형 재배치했다. 동일21모듈/732사례·파일 내부 원래 순서/권한/timeout은 유지했다.
전체418파일10,513은 수집만이며 전체 회귀 묶음 실행/통과0이다. 예비/소스/설치 수를 합산하지 않는다.
새 offline7제품/31의존성/27entrypoint/611payload·새 /tmp PG API/CLI/worker 재시작6/dump restore,
Ruff/format1,082/비증분 mypy535·보호63/11/45/native62/history 통과다.
이번 actual 요청/exec/host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경0·보존35DB 접촉0이다.
과거 FD census/image350/payload9b8e9c8/nativepair365는 새 검증/배포가 아니다.
예비 TEST parent InvocationID 누락의 13통과/12실패 원문은 보존하며 보정 후 통과 수에 합산하지 않는다.

## 다음 필수 작업

처음 node/bootstrap 전 concrete GPU native-current binding을 설치하고 같은 원래 kernel/deadline,
기존 issuer/driver-FD, source provenance, 현재 중앙 권한을 연결한다. 전체 owner/Owned 복구도
별도 trusted 원래 정리 경로로 구현한다. 과거 v396 종료/v397 publication 실패는 원인 미확정으로 보존한다.
실제 효과 직전 최신 UID/boot/현재 권한/영향을 기존 승인 범위와 대조한다. 같은 승인 재요청 없이
actual GPU 집행/철회/race/restart/전체 반환 → 같은 적격 중앙 비영 정산/지원 멀티노드 →
동일 actual P2 공식 offline 여정 → P3 복구/RPO/RTO/고정 RC·최종 전체 회귀를 따른다.
SQL001..062/uv.lock·원본11·동결45·native62·역사 원문을 보존하고 보존35DB는 사용하지 않는다.
