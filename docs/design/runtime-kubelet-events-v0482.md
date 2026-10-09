# v0.482 — 원래 두 runtime 이벤트 feed와 짧은 IPC 연결

기준 `514e5393d411fbcd767c1c3472c5501b5dd8b38f`/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-kubelet-events-v0482-2026-10-09.json).
기존 pilot/독립 설치457·image455/node471 보존·이번 소스 미배포다.

## 범위와 기존 경로

P1-O3에서 일반 runtime의 이벤트만 전달하면 원래 보호된 실행의 이벤트가 빠진다.
동결 CRI35의 GetContainerEvents를 기존 whole frontend·같은 Python owner·원래 primary FD와
원래 scoped gRPC 소켓에 연결했다. 새로운 권한 provider/출처/키/registry/journal/DB/회계기는 없다.
기존 source/중앙 current 심사·signed member resolver·Owned `state` 심사를 재사용한다.
이벤트는 조회 metadata이며 source 원문/archive/head/ACK와 GPU 사용·반환 권위를 대체하지 않는다.

기존 query8·legacy ingress15·whole35의 인덱스와 strict 생성 decoder·동결 descriptor는 유지한다.
message factory에 frozen GetEventsRequest/ContainerEventResponse만 추가한다.
legacy GPCRI1/startup v1/v2와 명시 whole startup v3는 유지한다. **GPCRID05**로 event control과
이전 unary-only04 계약을 분리하며, old/new helper 혼합은 거절한다. 현재 release pair/capsule
공급은 다음 수용이고 역사 profile을 조용히 확장하거나 부분 frontend를 actual primary로 바꾸지 않는다.

## 두 feed와 잠금·메모리 경계

Python reader는 native 원문만 capacity1 queue에 보류한다. 원래 ingress/execution lock을
native next()/수신 대기/queue backpressure/reader join 동안 잡지 않는다.
Go도 original primary relay를 재사용하며 native 원문을 capacity1 queue에 보류한다.
각 queue 이외에 reader의 한 in-flight 원문과 gRPC/IPC의 기존 bounded buffer는 있을 수 있다.
이는 이벤트 개수에 따라 무한히 쌓이는 저장소가 아니다. 첫 raw를 변경·drop/replay하지 않는다.

같은 inherited seqpacket을 짧은 control turn으로 공유한다. 최초 원래 요청의 nonce는
단일 read session의 metadata token이며 권한이나 새 allocation ID가 아니다.
turn마다 새 correlation nonce를 쓰고 전체 packet의 nonce/phase/offset/rights/한계를 확인한다.
event control은 방향별 opcode255·poll/primary/close이며 frozen method 인덱스가 아니다.
ordinary event는 token control→same nonce 입력 phase13→기존 전체 raw→검증 결과의 두 단계다.
token을 원문 앞에 붙여 ordinary **16MiB** 한계를 17byte 줄이지 않는다. scoped 승인 **32KiB**는 그대로다.
입력 전 unsolicited 성공·입력 뒤 잘못된 phase·close의 event 응답을 거절한다.
primary event의 최종 body는 처음 받은 원래 bytes와 같아야 하며 scoped/다른 원문으로 바꿀 수 없다.

idle poll 간격250ms는 조회 current/철회 관측을 위한 값이지 timeout 정산·예약 해제 권한이 아니다.
각 IPC turn에는 기존70초 관측 경계가 있고 explicit read-close는2초다.
전체 스트림에 unary70초 수명을 적용하지 않는다. native 수신의 idle 대기가 동시 unary Stop을 막지 않는다.
권한 심사/정상 unary 자체의 기존 IO 경계는 그대로이며 모든 동작이 무제한 병렬이라는 주장이 아니다.

## 원래 신원·현재 read 권한

scoped 원문은 원래 SID/CID·Pod metadata·labels/annotations·원래 container status로 검증한다.
foreign scoped store 항목만 제외한다. 원래 Pod UID를 주장하는 foreign ID·nested CID·중복 identity,
unknown field·invalid enum/timestamp·locally unissued ID의 이벤트 인수는 거절한다.
primary가 보호된 SID/CID/Pod UID/nested CID를 주장하면 routing 충돌이며 두 번째 권위로 인수하지 않는다.
일반 foreign primary 원문은 기존16MiB 경계 안에서 최초 bytes로 전달한다.

각 feed의 수신 순서를 유지한다. native timestamp를 global clock/current 권위로 삼거나
두 feed를 시각순으로 재정렬하지 않는다. source의 과거 Gap을 이벤트로 소급 증명하지 않는다.
출처 철회/실패/retiring 뒤 read에는 기존 원래 양 member의 fresh Owned `state` 심사가 필요하다.
생성이나 재실행 조건을 줄이는 새 권한이 아니다. 기존 resolver가 consumed/lost 원래 member를
확인할 수 없으면 Unknown으로 남기고 이벤트 ID로 enroll하지 않는다.
원래 socket/parent pin과 current/member snapshot을 발행 전후 확인하며 late 철회는 보류 raw를 발행하지 않는다.

primary application headers는 첫 발행 전에 확인한 것을 유지하고 transport 예약 필드는 재생성한다.
이미 scoped body를 발행한 뒤 다른 nonempty application headers가 도착하면 조용히 버리지 않고
Unavailable로 종료한다. 스트리밍에서 이미 적격 심사 후 전달한 prefix를 소급 철회하는 것은 아니다.
original primary native 오류/trailer는 유지한다. scoped 오류는 원래 sanitized refusal다.

## 종료·실패·재시작

한 feed의 EOF/오류/거절·원래 socket 교체·late current/Owned 거절은 두 feed의 성공으로 바뀌지 않는다.
다른 feed도 취소하고 primary-only fallback/자동 재연결/원문 재전송은 하지 않는다.
명시 caller 재열기는 새 조회 시도와 fresh 심사이며 과거 이벤트 replay/연속성 증명이 아니다.
caller cancellation/close는 이 read transport만 닫는다. Pod/GPU/Unknown/예약/Credit/slot/native owner는 해제하지 않는다.
직전 같은 nonce의 read-close만 멱등 ACK하고, 다른 session token/phase를 인수하지 않는다.
transport 유실은 기존 같은 채널의 lost latch다. 원래 native 실행/이력은 보존한다.
원래 owner와 feed는 metadata worker 재시작 뒤 유지하며 새 source/member/provider로 재구성하지 않는다.

생성자에서 member/current/socket 불확실성이 생기면 기존 sanitized Unavailable을 반환한다.
정상적인 원래 권위 거절을 IPC framing 실패로 바꾸어 모든 unary까지 막지 않는다.
실제 transport/nonce/phase 유실과 원래 권위 불확실성은 구분한다.

## 시험·보존과 증거 수준

최종 고정 소스의 관련27파일897건을 수집·실행하여897건 모두 통과했다.
신규44건은 정책28/연결15/Owned1이며696.32초·실패/오류/건너뜀0·기존 deprecation 경고2다.
포함 Go race35(helper1)/101·신규3/15·2패키지는 Python 수에 더하지 않는다.
amd64/arm64 offline compile만이며, 전체516파일13,986건은 수집만/전수 실행0이다.
Ruff/format12/mypy6/gofmt4/vet2/descriptor·source hash 대조를 통과했다.
검증 JSON에 최종 source hash·로그/JUnit·중간 실패·보존 검사의 private references를 기록한다.
실제 로컬 sealed Go/Python·Unix/pidfd·원래 연결 FD·scoped gRPC IO다.
중앙/native 실행 효과·signed member snapshot의 양성 포트는 명시 TEST이며 실제 GPU/fence/반환/정산 수용은 아니다.
동시 Stop의 end-to-end는 TEST native Owned effect port이고 기존 원래 Owned 심사/RPC 회귀도 함께 실행한다.

초기 집중26pass/8fail은 새 feed에 TEST snapshot alias가 연결되지 않은 문제였다.
단일 재현3회와 원문/stack을 보존했다. 제품의 불확실성 거절을 sanitized refusal로 보정했다.
이후35pass/2fail·36pass/1fail은 current 로그를 native effect로 세던 비교와 취소된 TEST
공유 큐 subscriber의 새 호출 원문 소비였다. TEST producer의 old subscriber 종료를 구분했다.
37pass→확장42pass→전체16MiB 포함43pass는 최종 관련 회귀에 가산하지 않는다.
검토에서 primary input/최종 reply/poll/close phase와 원문 동일성 검사를 보강했다.
수정 전 진행 중이던 관련 실행도 별도 보존하며 최종 고정 source의 통과로 표시하지 않는다.
관련 중간 실행 두 번은 각각896pass/1fail(746.03초/700.82초)이었다.
모두 기존 TEST가 live packet magic04를 기대하던 한 assertion이며, 새05 기대값으로 고친 뒤
새 basetemp의 전체 관련 시험을 다시 실행한다. 중간 통과 수를 최종 통과 수에 더하지 않는다.

SQL/lock63·원본11/frozen45·old native66·원래 primary/custody/retry/중앙 회계·historical signed raw·직전 private30을 보존한다.
이번 cluster/실행 host/제품·보존35DB/GPU/source/자격/외부 network 접촉·변경0이다.
DB 시험0·fresh /tmp PostgreSQL fixture parent empty다. 실제 primary/노드 설정 활성화0이다.

## 다음 필수 개발·시험

현재 소스의 모든 helper inventory/pair/capsule/tamper 수용을 연결하고 역사 계약과 새 공급을 분리한다.
actual original kubelet/effective route·두 architecture/CNI/NP와 node-global fresh exact 영향/backup/rollback을 확인한다.
동일 승인 반복 질문/NET 추가 자동 적용/source458 old455 binding 자동 인수는 하지 않는다.
기존 pilot 보존·독립 신규 설치 기준을 유지한다.

같은 설치 actual GPU·독립 source/raw/head-ACK/current·철회/물리 반환→같은 사용자 LWS 비영 기존 중앙
usage/release·원장/Credit/claim·멀티노드→same P2 완전 offline/공식 API·CLI·worker 사용자·실패/복구→
P3 운영/장애/restore/RPO/RTO/RC·최종 전체 회귀가 남아 있다. 첫 배포판 미완료다.
새 선택 기능/목표 축소/근거 없는 완료율·완성 날짜는 제시하지 않는다.
