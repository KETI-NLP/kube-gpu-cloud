# v0.517 — 현재 중앙 member 해석과 효과 전 공식 기동 연결

기준 `d5c6ef9` / v0.516 / schema062. [검증](../evidence/runtime-current-member-resolution-v0517-2026-10-11.json).
이는 P1-O3의 독립 로컬 구현 증분이다. 실제 GPU·물리 반환·중앙 비영 정산·전체 endpoint 프로세스 복구 수용이나 첫 배포판 완료가 아니다.

## 계약과 중앙 경로

기존 operator-only `POST /internal/v1/runtime-member:read`에 명시적
`gpu-platform-runtime-member-resolution/v1` profile을 추가한다.
요청은 `profile`, 새 UUID `nonce`, `reference`, `operation=create`, `phase=NewAdmission`만 허용한다.
`reference`는 실제 `group_id`, `cluster_uid`, `node_uid`, `boot_id`, `pod_uid`, `rank`(정수 0/1)만 허용한다.
호출자는 `binding`, `attempt_id`, `generation`, 시간·target SHA를 다시 작성하지 않는다.
allocation/CID/custody/Owned/실행 권한을 요청하거나 응답에 추가하면 거절한다.

기존 `RuntimePermissionService._inspect`의 같은 actor/admin·프로젝트 cancel 권한,
tenant Credit→deployment→현재 group→workload 잠금 순서 안에서 기존 admitted 바인딩을 읽는다.
현재 group·placement와 selector를 대조하고 기존 NewAdmission의 desired/generation,
Submitted/LWS UID, start-before/deadline, 원래 사용자 권한/철회,
현재 정책·원래 예약·Credit 검사와 원래 manifest/template 검증을 모두 재사용한다.
DB가 반환한 start-before는 **동일한 시각**의 UTC canonical 문자열로 변환한다. DB 원문·시간을 갱신하지 않는다.
중앙 원본 binding과 실제 attempt/generation/시간을 포함한 sandbox target,
기존 prepared member/template, nonce에 결속된 request SHA를 반환한다.
현재 권한 두 bit 이외의 기존 CEILING은 전부 false다. no-store/no-cache·기존 private 응답 헤더를 유지한다.
enrollment/commit/audit/history/예약·hold·usage/release/원장·Credit 쓰기나 새로운 상태 권위는 없다.

## SDK와 Pod 신원

`RuntimePermissionRemote.resolve_member(selector, current=...)`는 새로운 nonce로 조회하며 캐시·재시도를 하지 않는다.
기존 strict response/대상·template SHA와 시간 경계 검사를 사용하고 current를 I/O 앞뒤 및 최종 반환 전에 재검사한다.
동일 기존 `SandboxMemberTarget`과 `PreparedRuntimeMember`를 반환한다. private template/argv/env를 repr에 노출하지 않는다.
현재 중앙 결과는 Pod·boot·allocation proof가 아니다. 실제 group/Pod/node/boot selector를 이미 관측한 설치 주체가 제공해야 한다.
미래 group/Pod UID를 만들어 넣거나 Ready/CID를 선요구하지 않는다. 이 증분은 임의의 새 사용자 실행을 자동 발견하는 dispatcher가 아니다.

## 공식 whole 기동

명시적 `startup.execution.profile=gpu-platform-current-member-host-execution/v1` 입력은
`bound_profile`(기존 execution v1/v2/v3), `member_selector`, 독립 설치자가 승인한 나머지 execution 입력을 가진다.
`binding`, `start_before`는 없다. `allocation_plan`은 기존 intent의
`allocation_id`, `device_uuids`, `gpu`, `cpu`, `memory`만 갖는다. 이 계획은 실제 allocation 사실이 아니다.
v0.516 deferred Run과 v0.514 deferred Create, v0.515 원래 S1 custody를 반드시 명시한다.
opaque·image·driver·device·source·RPC·network/native 입력을 중앙 조회 결과로 재작성하거나 들어온 Run에서 채택하지 않는다.

공식 `--check-kubelet`, `--serve-kubelet`, 내부 checked activation은 다음 순서를 따른다.

1. 기존 private 설정 파일 custody를 보존하고 실제 pre-entry SELF pidfd/boot·실행 파일·UID·namespace·start-ticks를 확인한다.
   승인 host cgroup-view가 있는 경우 visible cgroup path만 pre-entry 비교에서 제외한다.
   entry 이후 기존 공식 경로의 **완전한 actor 검사**는 그대로 필수다. 새 프로세스나 변경된 PID/namespace를 받아들이지 않는다.
2. 기존 operator와 Kubernetes credential/CA 파일을 동일 custody로 보존한다. operator는 source 자격과 구분하고 원래 pinned TLS origin을 사용한다.
3. 현재 중앙 target을 해석해 기존 closed execution 입력을 구성·검증한다.
4. 기존 `OriginalMemberGraph`로 Namespace/kube-system UID·scope, Node UID/arch, RuntimeClass UID/handler,
   LWS UID/원래 template·rank, 실제 Pod UID/owner/spec를 대조한다.
   이후 같은 중앙 `prepare_member`를 다시 읽어 동일 immutable preparation을 확인하고 graph를 다시 대조한다.
   이는 효과 전 point-in-time **신원 조회**이며 creator lease·native 권위나 readiness lease가 아니다.
5. 모든 검사를 통과한 뒤에만 기존 공식 host entry·actor/current·descriptor/first-start·S1·runtime·execution 준비 경로로 진입한다.
   기존 실제 creator lease 아래 중앙/graph/native 검사는 다시 수행된다. 첫 Run/Create/Start의 기존 intent/Unknown 보호를 건너뛰지 않는다.

legacy bound 입력은 그대로 유지한다. 미해석 입력의 `--inspect-kubelet`은 네트워크/자격 사용 없이 거절한다.
first 체크는 조회 시점의 검사일 뿐 실제 checked activation/serve가 다시 검사한다.
원래 private 파일은 수정하지 않는다. 해석 결과는 같은 호출 frame의 입력이며 별도 journal이나 회계 저장소가 아니다.

## 실패·경쟁·재시작과 증거 수준

새 /tmp PostgreSQL·실제 API/auth/기존 UoW, 실제 로컬 private file/pidfd custody를 시험한다.
Pod/TLS/host/native 긍정은 TEST다. 두 rank, 닫힌 계약, 비operator 거절, nonce/SHA/시간·응답 변조,
권한 철회, exact start/deadline, Stop 후 generation 재인증 거절,
32 동시 중앙 조회·새 reader 재시작, graph/404/central-after 변경,
설정/token/CA 교체·응답 유실·잘못된 SELF를 다룬다.
조회는 RPC intent도 만들지 않는다. 결함/철회/404/timeout으로 기존 예약/Unknown hold를 해제하지 않는다.
시험 중 발견한 초기 import·기대값 오류와 UTC 변환 결함은 private 실패 기록에 보존하며 최신 통과 수에 합산하지 않는다.
정확한 최종 수집/실행/통과 및 보존 검사는 연결된 증거와 최신 status에 기록한다.

## 남은 필수 작업

실제 group·Pod UID 생성/관측을 포함한 같은 Draft의 공식 첫 기동 순서, 독립 runtime opaque 승인,
현재 source의 coherent offline whole 공급과 전체 endpoint의 signed Owned 조회/중지 복구가 남는다.
기존 restore frame의 dispatch flock을 잡은 채 외부 BinaryName RPC에 같은 lock을 재요구하는 복구를 만들지 않는다.
원래 signed S1/raw/CPU·GPU member·현재 actor를 재사용하고 효과는 기존 native owner로만 전달해야 한다.
그 뒤 승인 workstation1의 checked 전환/first whole/조건부 원복,
양 arch CNI-NP/GPU·독립 raw/head/ACK/current·물리 반환·중앙 비영 정산/멀티노드,
같은 P2 offline/API·CLI·worker 사용자/장애·재시작과 P3 복구/runbook/RC/최종 전수 회귀를 수용한다.
v513의 마지막 실제 image512 기록을 이번 개발 v517의 설치/실제 GPU 수용으로 표시하지 않는다.
