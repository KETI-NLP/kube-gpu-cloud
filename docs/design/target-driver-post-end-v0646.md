# v0.646 — 원래 allocation 종료 뒤에도 같은 관측을 유지

기준 `e5fd6d6` / DB schema062. [검증 증거](../evidence/target-driver-post-end-v0646-2026-10-16.json).
P1-O3/R2의 종료·복구·관측 연결 보정이다. **실제 GPU/물리 반환·중앙 정산·첫 배포판 수용은 아니다.**

## 발견한 실행 순서 공백

이전 controller는 `allocation-close`/`allocation-close-retired`에서 capture를 먼저 닫고 원래 kernel end를
검사했다. end 거절·응답 유실이나 아직 남은 deferred wrapper 때문에 후속 확인이 필요해도 관측 FD가
이미 닫힐 수 있었다. v645의 논리 end와 물리 반환 구분은 유지하되 자동 control 순서를 보정했다.

이제 기존 issuer가 현재 권한·원래 end/pidfd/cgroup/root/deny를 검증해 signed Close와 기존 outbox를
먼저 처리한다. Close가 없고 미전송 Open만 복구했다면 관측은 계속된다. end 자체가 실패하거나
응답이 유실되면 같은 capture/actor를 유지하며 다음 요청이 원래 Close/raw를 그대로 복구한다.
새 grant·새 timestamp·새 source/key/회계기·Unknown 해제는 없다.

## 계획된 관측 종료와 현재성

원래 Close 뒤 `retain(close=True, require_drained=True)`는 RM/UVM의 create/destroy 진입·복귀 수와
v2의 deferred 진입·복귀 및 retired_objects를 대조한다. 미완료면 `capture_closed=false` raw만 남기고
동일 actor를 유지한다. 고정 시간 대기/timeout 판정이나 capture 재생성은 없다. 반복 control 결과의
`driver_observation_closed`는 관측 종료 여부일 뿐 독립 deadline/물리 반환/정산 권위가 아니다.
완료 후 반복 요청은 원래 terminal bytes만 읽는다. 명시적 기존 `retain(close=True)`의 계획된 논리
종료 기능은 유지하며, 미완료 raw를 반환 증거로 올리지 않는다.

Close 이전에는 기존 live cgroup/anchor 검사를 유지한다. Close 이후에만 이미 보유한 같은 original
kernel custody의 명시적 live-end 또는 retired-end 검사를 사용한다. stable proof는 원래 signed Close와
같아야 하며 census hash/조회 건수만 최신 sweep 값으로 바뀔 수 있다. 경로 부재에서 자동 fallback하지
않는다. 원래 cgroup/PID가 사라진 사례도 기존 positive pidfd/end/root 검사가 있어야 한다.
현재 creator/GPUMap·권한·boot/module·같은 actor/FD 신원은 계속 재검사한다. 다른 경로/객체 재채택0이다.

## 경쟁과 기존 physical 경로의 거절 검사

controller가 journal lock을 먼저 잡고 metadata를 기다리던 순서를 원래 creator metadata→journal로
맞췄다. 직접 issuer/capture 호출과 같은 순서이며 재진입 RLock을 재사용한다. fork PID는 상속 lock을
잡기 전에 거절한다. 기존 issuer가 없는 provisioning 경로의 동작은 유지한다.

기존 `OriginalGPUPhysicalReleaseFactIssuer._native`에 관측 interlock을 추가했다. capture가 있으면
같은 원래 issuer/owner index·실패 없는 terminal·관측 map 완료가 필요하고 느린 기존 ALL/end 조회
앞뒤에 같은 retained bytes를 대조한다. 미완료/논리 end만 있음/실패/slot 불일치·두 slot 유실 후에도
남아 있는 signed target 관측 이력은 fresh physical fact를 막는다. 새 관측/물리 사실을 만들지 않는다.
관측 없이 이미 지원되던 경로도 기존 ALL inventory·원래 end/fence·독립 source/current 조건을 유지한다.
이미 commit된 fact의 recover/flush는 이 새 live 검사를 실행하지 않고 원래 raw를 보존한다.

현재 release wire는 `released_at == allocation ended_at`이다. Close 이후 완료 관측만으로 반환을
소급하지 않으며, 같은 완료 카운터/원래 capture가 Close 이전 S1에 보존된 경우만 이 interlock을
통과한다. 늦은 완료를 이전 종료시각의 physical fact로 만드는 것을 명시적으로 거절한다. 이는 전체
반환 권위가 아니라 추가 거절 검사다. 완료 관측을 원래 불변 종료시각 이전에 연결하는 전향적
control/producer 수용은 다음 필수 작업이며 기존 Close/raw를 수정해 우회하지 않는다.

관측 counter 완료는 전체 shared/export/kernel/DMA 반환 증명이 아니다. 관측 이력이 한 번도 commit되기
전 전체 metadata를 잃는 경우까지 이력 검사만으로 입증했다고 주장하지 않는다. grant 이전 durable
capture 시작/연속성 수용과 전체 owner 상실 복구는 남은 P1 조건이다. 기존580 ALL gate도 생략하지 않는다.

## 검증과 남은 작업

안정화 source1614·기존5 source 변경/새 시험1개·이전1608 SHA 불변이다. 신규29개를 포함한 관련13파일
**407 수집·407 실행·407 통과**다. collection/JUnit exact·JUnit839.203초·경고3·실패/오류/skip0·전후SHA 일치다.
문서/원본11 hash·OpenAPI·CRI proto·Ruff check/format·diff whitespace·보호 경로 불변의7개 검사도 exit0이다.
예비28pass는 lock-order/physical interlock 추가 전의 부분 시험이다. 첫405수집 실행은 signed 이력과
두 slot 동시 유실 거절 보강을 위해 정확한 pytest PID에 SIGINT로 중단·teardown error/exit1 원문 보존했다.
예비/중단/이전 source 통과를 최신 source의 통과로 합산하지 않는다. 전체 회귀 수집/실행0이다.
두 번째406수집 실행도 반환시각 소급 거절 보강을 위해 동일 pytest에 SIGINT·exit2로 중단했다.
시험은 원래 signed S1/Open/Close·outbox를 실제 사용하지만 kernel/driver/end는 명시적 LOCAL TEST다.
실제 GPU/cluster/host 변경·실제 DB 연결·새 실제 수용은0이다. v645 실제 helper 결과는 과거 증거다.
기존 offline Go cache·새 private build cache·시험 자식022/parent077·새 /tmp PG만 사용한다.
35DB·SQL001..062·uv.lock·원본11·동결/native/역사 signed raw·민감 dump·oldGap/Unknown180을 보존한다.

다음 **P1-O3/R2**는 완료 관측과 원래 불변 allocation end 시각의 전향적 연결·grant 전 durable capture
시작/연속성·원래 owner 상실 복구와 target shared/export/
deferred/DMA 완전성·기존 end/fence/전체 host FD-VMA의 적격 독립 반환 수용이다. 동일 실제 user grant 전
capture→GPU→S1/raw/archive/headACK/current→기존 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain,
같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전수를 남긴다.
