# v0.366 — 원래 creator RPC와 source callback의 동일 member 연결

2026-10-06 KST, 기준 `429da30`, DB schema062.
[검증](../evidence/runtime-creator-source-lease-v0366-2026-10-06.json).

## 교착 원인과 구현 계약

v365의 실제 original creator ingress를 Python source의 기존 creation lease에 연결할 때,
creator가 daemon RPC 응답을 기다리는 동안 다른 thread의 source callback이 같은 일반 RLock을
기다리면 교착한다. RPC 대기와 metadata 처리를 분리하되 기존 member/current/중앙 검사를 유지한다.
별도 allocator·회계기·persistent journal·credential·timeout release는 만들지 않는다.

`runtime_creator_lease.OriginalDaemonCreator`는 실제 자기 creator와 원래 자식 daemon의
borrowed `KernelProcessHandle`을 명시적으로 받는다. 현재 PID·부모 PID·boot·namespace·cgroup·
숫자 UID/GID·같은 held object/immutable policy를 전후 대조한다. Root 권한을 새로 부여하지 않는다.
`member(target)`는 같은 NodeScope의 닫힌 `SandboxMemberTarget`을 고정한다. target SHA와 원래
owner가 callback·RPC·service에서 동일해야 한다. 숫자 PID 재열기/첫 접속 등록/fallback은 없다.

```text
동일 OriginalDaemonCreator
├─ operations Lock → member.rpc(target) → daemon 응답 대기
│                                          ↓ 다른 thread의 callback
└─ metadata RLock → 동일 member(target) → 기존 source/current/중앙 재검사
```

`lease.rpc(target)`는 모든 해당 daemon admission RPC를 직렬화하지만 daemon IO 중 metadata
lock을 보유하지 않는다. callback은 기존 callable `lease(target)`를 사용하고 reentrant metadata
검사를 수행한다. 같은 thread의 중첩 RPC는 기다리지 않고 거절한다. 동일 daemon의 여러 member는
하나의 owner/RPC mutex를 공유하지만 다른 member reference로 실행할 수 없다.

RPC 응답 유실/예외/중단이나 후검사 실패는 해당 owner의 fresh admission을 소모한다. 기다리던
RPC도 다시 검사하여 재실행하지 않는다. callback 실패는 그 member 준비를 소모하고, RPC가 그
실패를 성공으로 숨겨도 후검사에서 거절한다. 다른 member의 독립 metadata 실패를 물리 fence나
node-wide release로 확대하지 않는다. 새 admission 거절 전 kernel 오류도 고정된 typed 오류로
가리며 private 예외/credentials를 노출하지 않는다. KeyboardInterrupt 등 중단은 보존한다.

`OriginalSandboxService`는 이 구체 lease를 전달받은 경우 첫 listener 생성 전에 creator/daemon의
**동일 held object**와 member SHA를 검사한다. 기존 callable 계약·기존 installation fields·signed
descriptor·native first/central AND·CAS/멱등/원자 회계는 바꾸지 않는다. metadata worker restart는
동일 owner/lease/plan/listener를 유지한다. `close()`는 metadata admission만 닫으며 RPC mutex를
기다리거나 borrowed pidfd를 닫거나 accepted native 작업을 취소하지 않는다. 전체 manager 유실은
기존 signed Owned 복구를 사용한다. 새 coordinator로 과거 기원을 재채택할 수 없다.

이 coordinator 자체는 sole creator/native/OS/allocation/fence 권한이 아니다. trusted installer가
명시 v5 ingress를 먼저 설치하고 모든 admission RPC를 이 경로로 보내야 한다. 기존 source/native/
OS absolute deadline/중앙 권한 재검사는 계속 필수다. 다른 Root나 위임된 socket에 대한 완전한
격리 정책도 아니다. 이번에 production launcher/실제 LWS에 자동 설치했다고 주장하지 않는다.

## 실행한 검증과 보존

최종 `/tmp/gp366.0sYrWI3c` source3를 고정하여 관련11파일/5shard를 실행했다.
access134/current52/member51/source25/release92 = **354 수집/354 실행/354 통과**다.
신규19는 실제 local kernel handles·32 RPC/callback 경쟁·응답 유실 뒤 대기8개 재실행 거절·
member/policy/lock drift·중첩 거절·daemon 종료·close/borrowed FD 보존·기존 Go source Begin/Publication/
worker restart·첫 listener 전 foreign holder 거절이다. 중앙/Root/native/OS/Pod/이미지 정책은 명시적인
TEST fixture이며 이 성공을 actual authority로 올리지 않는다. accepted source는 원래 Go Finish ACK를
받고 drain한 뒤 닫는다. native first/genesis가 없음을 확인한다.

전체389파일 **9,623 수집만**이며 전체 RC 실행/통과는 아니다. static3/mypy2(import skip)·fresh offline
7wheel/31dependency/27console/585payload·wheel-only 새 module import/기본 입력 부재·보호63/11/45/
native61/manifests·historical raw·같은 fixture own process 잔여0을 확인했다. Go/native 변경·새 pair
빌드/ARM 실행0이며 v365 native race95/95·실제 ingress 결과는 이전 동일 Go 소스 증거로만 참조한다.

최초18개 중16통과/2실패는 product typed 오류 누락과 TEST 교체 전 preparation 참조 문제다.
보정 뒤18개 중17통과인 시도는 TEST가 Go Finish 전 service close를 호출해 drain 대기했다.
정확한 부모 PID/실행 경로를 확인한 disposable TEST Go oracle만 pidfd로 종료하여 원래 시험을
terminal로 만들었고 실패/teardown 오류 원문을 보존했다. 기존 product drain/timeout 정책을 완화하지
않았다. 모든 original terminal 뒤 Finish 순서를 고치고 대기 RPC 경쟁1을 추가하여 최종 재실행했다.
초기/보정 시도의 통과를 최종354에 합산하지 않는다.

## 실제 pilot의 현재 상태 — 읽기 전용

현재 cluster/subject·namespace·두 node UID/boot/Ready·API Pod UID/ReplicaSet/image350·pods/exec
권한을 전후 확인했다. 기존 product UID10001/API 역할 `gp_api`만 사용하여 API CA/leaf 일치의 TLS
health200과 기존 managed pilot DB의 verify-full TLS/password·`READ ONLY` 거래를 검증했다.
보존35DB/credentials 출력·회전/DB DML·node exec·host 변경·새 Pod 생성은 없다.
처음 private driver의 DB service 이름 오류는 연결 전 거절됐고 원래 postgres service로 보정했다.

현재 schema062·reservation Released4/Unknown1·Credit hold Released4/Unknown1·노출 tenant1·
usage0/ledger0다. serving group은 ApiAbsent1/Stopped1, 둘 다 시작·종료 기한이 지났고 workload
desired Cancel2다. Submitted+Run+기한 내라는 최소 조건을 만족하는 group은0이다. 전체 runtime
권한 endpoint를 새로 인증하거나 allocation/fence 증명을 수용한 결과는 아니다. 이미 지난 deadline/
404/Cancel을 반환으로 해석하지 않으며 Unknown을 SQL/timeout/새 project로 해제·우회하지 않는다.

실제 제품 image350/source235b910, node 설치payload9b8e9c8/site-packages, v365 전용 pair/root/
state/log/receipt는 유지된다. 새 Python coordinator는 fresh local wheel 검증까지만 완료했으며
node/product upgrade·actual source/native Create/OS unit/GPU·LWS 정산 수용은 아직 아니다.

## 다음 필수 개발·시험

P1-O3의 original source/creator 연결 로컬 구현은 이번 증분까지다. 다음은 기존 Unknown 실행의
독립 allocation/fence 및 signed Owned 복구 가능성을 실제 출처와 대조하고, 현재 중앙 권한을
만족하는 동일 LWS에 v5 ingress/이 lease/canonical CNI/native/OS/signed first를 연결하는 것이다.
과거 취소 실행을 새 admission으로 복원하지 않는다. 전체 manager 복원/단절/철회/경쟁/부하와
full CPU/absolute deadline 검증 → GPU·동일 LWS 비영 중앙 usage/release/Credit 정산·멀티노드·
진척/ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정 → P3 실제 복구/RPO/RTO·고정
전체 RC 순서를 유지한다. 기존 승인 범위는 반복 묻지 않고 변경분만 비교한다. 첫 배포판 미완료다.
