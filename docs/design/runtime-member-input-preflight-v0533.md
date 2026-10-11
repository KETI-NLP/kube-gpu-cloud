# 멤버 조회 전 독립 자원·RPC 선언 검증

## 발견과 구현 계약

P1-O3의 미해석 실행 선언은 기존 `runtime_member_resolution.declaration`에서 닫힌 상위 필드, selector, allocation UUID와 RPC mode만 검사했다. CPU/memory/device 수량과 RPC 원문·socket 경로·pin·timeout 검사는 `remote.resolve_member` 이후 bound execution 검사에 있었다.
잘못된 독립 입력을 중앙 조회 뒤에야 거절하는 순서였다. 조회 자체를 예약이나 물리 권위로 해석하지 않으며, 이번 구현이 기존 예약을 해제하거나 모든 static 입력 준비를 완결했다고 주장하지 않는다.

`runtime_allocation.resource_plan`은 기존 intent의 device/자원 검사를 같은 `_device_resources`에 재사용한다. 닫힌 allocation UUID/device UUID 목록/GPU/CPU/memory만 검증하고, 미래 group/attempt/generation/rank/Pod/CID/time을 만들지 않는다. full intent는 원래 신원·세대·rank 검사와 같은 자원 검사를 그대로 실행한다.
`runtime_gpu_host_execution._rpc_inputs`는 원래 RPC 검사 블록을 순수 공통 함수로 추출한다. 닫힌 필드, 원래 deferred mode/custody, 절대 Unix 경로와 길이, parent pin, timeout, canonical base64와 bounded 원문, opaque CRI policy, termination residue, 해당 bound mode의 SHA를 동일 조건으로 검사한다.
미해석 선언이 두 검사를 `resolve_member`와 operator 자격 보유 전에 호출한다. selector의 Pod UID는 deny-only 입력이지 실제 Pod 신원 증거가 아니다. TEST receipt/Binding/time/sentinel/native 허가를 생성하지 않는다.

기존 bound execution도 같은 RPC 함수를 사용하고 실제 sandbox namespace/UID/runtime handler 및 create template 검사를 이어 수행한다. 중앙 member/permission의 현재성, 원래 graph/Pod UID와 소유 관계, effect-time 권한·CAS·원래 kernel FD·native envelope·lease·S1 재검사는 그대로다.
permission/source/private path/native의 나머지 모든 검사까지 이번 함수가 옮겼다고 주장하지 않는다. 원래 caller를 detached canonical 선언으로 검사하므로 실패나 동시 호출이 원본을 바꾸거나 허가 cache를 만들지 않는다.
DB schema/API route/source wire profile/권한·회계 경로 변경0이다. usage/release·불변 원장·Credit을 대체하는 새 회계기0이다.

## 시험과 증거 수준

신규45는 invalid CPU/memory/GPU/device 10종·RPC 경로/길이/pin/timeout/Pod 이름/필드/base64/opaque/termination policy 12종의 조회 전 거절22, 정상 선언 뒤 새 검사의 거절/원본 보존22, 32 동시 거절1이다. remote/current callback은 TEST이며 이 시험의 성공을 실제 allocation/fence/GPU 권위로 표시하지 않는다.
관련 회귀는 기존 실제 local pidfd/Unix/원래 FD, member 현재성·동시 읽기/새 reader 재시작, host startup/실패·S1 보존, deferred Run/Create·termination residue, source/head/회계 계약을 새 `/tmp` PostgreSQL fixture에서 실행한다. 개발 호스트 local kernel 시험과 실제 pilot native/GPU를 구분한다.
초기 실패 로그와 최종 같은 source의 JUnit·전체 collection·보존 감사는 [검증 자료](../evidence/runtime-member-input-preflight-v0533-2026-10-11.json)에 기록한다. 집중 시험을 최종 관련 통과 수에 중복 합산하지 않는다.

## 최종 결과

관련14파일 585 수집/실행/통과·신규45·fail/error/skip0·경고2다. `585 passed, 2 warnings in 536.12s (0:08:56)`. 전체552파일 15,283 수집만·전수 실행0이며 집중163은 중복 합산하지 않는다. 같은 final source1481·고유 case·collection/JUnit exact다.
초기 baseline45 실패/통과0과 sandbox 집중30 실패/133 통과를 보존했다. 후자의 선언 JSON tuple/list 비교22는 TEST assertion을 canonical 비교로 수정했다. 기존 kernel 신원 거절8은 같은 제품 검사로 실행 호스트의 집중163 통과를 확인했다. 제품 kernel/native guard 완화0이다.
Ruff4파일·mypy3제품 파일·설계/OpenAPI/CRI descriptor/diff 검사가 통과했다. 기존 다른 source1477/native70·SQL/lock63·원본11/frozen45/역사적 서명·직전 private343+69 hash 보존·새 /tmp PostgreSQL fixture 종료/자체 잔존0이다.

## 실제 영향과 다음 작업

이번은 제품 코드3파일과 시험1파일의 로컬 구현이다. actual Kubernetes 읽기/변경·pilot host exec/write·kubelet 신호·device BPF·source CAS·새 group/예약/GPU·수동 DB/보존35DB/old pilot DB 접촉0이다. 실제 current snapshot을 이번에 갱신했다고 주장하지 않는다.
마지막 실제 검증은 [v532 설치·source 연결](runtime-current-guard-host-supply-v0532.md)이다. image523/host532/source revision7과 coherent prefix `/var/lib/gpu-platform/runtime-pilot-f08b9ecbfab824c91bf9c0d8f4cf67ed`를 보존하며 개발533은 아직 설치하지 않았다. 이번 deny-only 사전 거절 변경을 반복 host 공급/rollout 작업으로 대체하지 않는다.
같은 기존 승인 범위는 재질의하지 않는다. 대상·권한·호스트 영향·민감 목적지 변경분은 기존 승인과 대조하고 실제 효과 직전 현재 환경/권한/UID/boot/scope/원래 FD/primary feature/공유 Pod 영향을 다시 검사한다. 범위 만료 `2026-10-11T15:08:20.940314Z`를 임의 연장하지 않는다.
다음 P1-O3는 나머지 독립 opaque/native 입력과 실제 group/Pod selector, 원래 manager FD의 유지·조건부 original 복구를 연결해 한 retained owner의 workstation1 checked first whole/Owned를 수용한다. static 준비 없이 Unknown을 만들거나 일회성 SELF probe로 parent/S1을 소비하지 않는다.
이어 실제 GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 usage/release/원장/Credit·멀티노드→같은 설치의 P2 공식 사용자·복구→P3 운영/RC/최종 전수 실행이다. 첫 배포판은 아직 미완료다. API404/Pod 종료/누락/ACK/fixture를 반환으로 취급하거나 Unknown/Credit/slot을 timeout·SQL로 강제 해제하지 않는다.
