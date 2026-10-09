# v0.503 — 확정 SELF 배치와 원래 actor custody 연결

schema062. [직전 인계](runtime-kubelet-handoff-v0502.md), [현재 상태](status.md),
[남은 작업](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-actor-self-custody-v0503-2026-10-09.json).
작업 일자는 한국 시간 2026-10-10이며 증거 파일명은 UTC 2026-10-09다.

## 수정할 결함과 최소 계약

기존 host.install(parent/creator)는 새 실행자 **자신**을 확정 SELF cgroup에 배치한다.
이후에도 이전 cgroup까지 고정한 actor handle.inspect를 요구하면 정상 최초 기동을 거절한다.
cgroup 검사를 없애거나 actor 선언을 다시 작성하는 대신 기존 S1 Known creator 응답의 계약을 재사용한다.
새 profile, 입력 필드, observer/source, journal, 회계기, SQL 또는 권한을 추가하지 않는다.

기존 `_Custody.approve`는 최초 actor를 한 번만 승인하고 원래 pidfd와 incarnation을 보유한다.
기존 runtime.start가 parent와 creator 설치에서 정상 반환한 뒤에만 `place_self`를 호출한다.
원래 concrete HostInstaller, 원래 plan/controller, 같은 S1의 parent/creator Known 응답과 현재 metadata를 검사한다.
기존 `runtime_gpu_host_plan.response`가 PID/start/parentPID/UID/GID/boot/ELF/namespaces는 동일하고
cgroup만 **그 plan의 creator 경로**로 달라졌는지 검증한다. 임의 경로는 허용하지 않는다.

원래 handle의 pidfd pin/owner PID/fdinfo PID/POLLIN 부재를 대조한 뒤 SAME fd를 duplicate한다.
새 handle의 실제 kernel 전체 identity가 확정 응답과 같아야 한다. 새 PID 검색/pidfd_open이나 matching owner 인수가 아니다.
원래 actor/handle의 identity, private wire/파일, plan 및 S1 기록은 변경하지 않는다.
배치 후에도 이전 handle.inspect 자체는 이전 cgroup 불일치로 거절한다. 그것을 느슨하게 만들지 않는다.

기존 creator_handle도 명시적인 concrete held KernelProcessHandle을 받아 SAME fd를 duplicate할 수 있다.
인자가 없는 기존 경로는 그대로다. 일반 Owned 검사/cleanup은 SELF를 자동으로 추정하거나 바인딩하지 않는다.
기존 kubelet command만 자기 ExitStack의 동일 custody를 runtime.start에 전달한다. 외부 JSON에 새 플래그는 없다.
`self-custody`는 기존 closed startup diagnostic의 단계명이며 실행/GPU authority가 아니다.

## 현재성·권한·실패·수명

배치 후 current는 원래 private 파일/actor fd, concrete host/plan/peer/view,
parent/creator 응답 hash와 현재 metadata, duplicate pidfd의 전체 incarnation을 다시 검사한다.
daemon intent 전과 기존 현재 bootstrap 권한 검사 뒤 spawn 직전에도 custody.current를 호출한다.
기존 subject/access/UID/boot·user/native·중앙 현재 권한 검사를 대체하지 않는다.
이 결과는 permission lease나 allocation/fence/물리 반환/중앙 정산 권위가 아니다.

바인딩은 하나의 immutable tuple이며 한 번만 발행된다. 경쟁하는 16개 연결 중 하나만 성공한다.
current는 바인딩 pin을 전후 대조하되 custody mutex를 잡은 채 host/manager를 읽지 않는다.
이미 host.lock을 보유한 bootstrap callback과의 역순 lock 대기를 만들지 않는다.
현재 판정은 privileged 비협조 writer의 이후 변경까지 원자화하는 CAS가 아니다.

creator intent가 Unknown이면 현재 matching unit/cgroup이 있어도 거절한다.
Known 기록의 반환이 유실되면 runtime은 attempted 상태를 유지하고 SELF binding/daemon spawn을 진행하지 않는다.
동일 startup 자동 재시도, 새로운 guard의 post-SELF actor 인수, journal/Unknown 수정은 없다.
발행 전 duplicate 검증 실패는 자기 duplicate만 닫는다. 발행 뒤 current 실패는 binding을 지워 재승인하지 않는다.
원래 PID가 아니면 inherited mutex 진입 전에 거절한다. 옛 FD/S1를 새 실행자의 권위로 승격하지 않는다.

duplicate와 원래 actor FD는 기존 command ExitStack의 수명을 따른다.
불확실 drain의 기존 pop_all은 둘 다 보존하며 정상 drain만 자기 descriptor를 닫는다.
daemon child exit가 SELF 종료나 GPU 반환을 뜻하지 않는다. source epoch/Gap 및 중앙 예약·Credit·slot은 변경하지 않는다.

## 증거 수준과 다음 단계

이번 시험의 실제 요소는 /tmp 파일·동일 S1 SQLite의 불변 이력·pidfd/fdinfo·로컬 original daemon child,
16개 바인딩 경쟁/현재 조회·파일 교체·신원/FD/peer 유실·응답 유실·기존 whole Go/Unix transport 회귀다.
SELF cgroup 이동, root/PID1/systemd metadata와 HTTP 권한 및 lifecycle 긍정은 **TEST 투영**이다.
모의 foreign PID 거절은 실제 controller crash 후 GPU 회수 증거가 아니다.
실제 클러스터 작업은 제품/node/configz 및 이미 완료된 GET-only 역할 2개의 UID/정책 GET만 수행했다.
host/Pod exec/서비스/권한/source/epoch/DB/GPU 변경은 없다. 이 코드 조합은 아직 실제 node에 공급되지 않았다.

초기 시험 fixture의 예외 유형/namespace 값/모의 PID 정리 오류 원문은 private root에 보존한다.
제품 guard 완화나 실제 mutation 재실행은 없으며 초기 통과는 최종 회귀에 합산하지 않는다.
최종 고정 source의 실행/통과·전체 수집만 수치는 검증 기록과 최신 상태에 기록한다.
관련18파일657 수집/실행/통과·신규 SELF44/기존 stage parameter1·JUnit482.224초·fail/error/skip0·경고2다.
전체527파일14,429 수집만/전수 실행0·PostgreSQL 시험/접속0·fixture parent empty·보존35DB0이다.

다음 필수 P1-O3는 이 안정된 transition/handoff/SELF 조합을 기존 whole builder/wheel/v6 capsule로 공급하고
동일 source4 official material/current CAS로 결속하는 것이다. 중간 helper별 공급/CAS를 반복하지 않는다.
이후 실제 한 node 전환/공백/pass-through/실패 원복·RuntimeClass/full packet/양 arch CNI·NP·지원 GPU/독립 원문/반환,
same-user LWS 비영 기존 정산·멀티노드, 같은 설치 P2/P3/RC와 최종 전체 회귀가 남아 있다.
새 kubelet.conf.d RW/SETPCAP·NET_ADMIN·NET_RAW/한 node 재기동·공유 Pod30/42 영향은 적용하지 않았다.
이미 승인된 SYS/mount/RBAC 범위는 재질문하지 않는다. 새 영향은 적용 전 기존 승인·원본 backup/rollback과 대조한다.
첫 배포판은 아직 미완료다.
