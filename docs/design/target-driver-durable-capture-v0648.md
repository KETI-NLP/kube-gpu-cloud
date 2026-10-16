# v0.648 — grant 전 원래 capture 시작·준비를 signed S1에 보존

기준 `3457f8f` / DB schema062. [증거](../evidence/target-driver-durable-capture-v0648-2026-10-16.json).
P1-O3/R2의 grant 이전 내구 관측 시작이다. **Start/Ready는 관측 의도·준비 이력이며,
관측 연속성이나 GPU 전체 반환·fence·실행·정산 권위가 아니다.** 실제 cluster/host/GPU 변경은 없다.

## 기존 빈틈과 순서

v647은 첫 `GPUDriverObservation`이 기록된 뒤의 capture slot 유실을 거절한다. 그러나 첫 raw 전
두 메모리 slot이 모두 유실되면 관측하지 않은 기존 실행과 구분할 내구 이력이 없었다.
기존 member signed S1에 두 record를 추가해 이 빈틈을 닫는다. 별도 journal/key/DB/회계기는 없다.

1. 원래 creator metadata→authority lease 안에서 기존 deadline identity와 original custody를 검사한다.
2. tracing FD를 열기 **전에** `GPUDriverCaptureStart`를 commit한다. observation profile(v1/v2),
   target·creator·GPUMap/device·original cgroup/ancestor·원래 prefix sequence/head를 고정한다.
3. 같은 actor 또는 기존 main-only FD owner가 probe를 준비한다. exact compiled driver와 zero-miss
   coverage 및 원래 현재 권한·slot을 검사한 뒤 `GPUDriverCaptureReady`를 commit한다.
   Ready는 같은 Start SHA와 완전한 원래 capture descriptor를 참조한다.
4. 기존 allocator는 claim/attempt 이전, native device effect 이전, Open commit 이전에 같은 살아 있는
   capture와 Ready뿐 아니라 **현재 probe coverage**도 다시 읽고 전후 현재성을 재검사한다.
   probe 조회 불가/missed 증가면 claim/attempt 전에 거절한다. 이후 기존 grant→Open→S1 관측/
   outbox/중앙 경로를 그대로 사용한다.

```text
원래 deadline → durable Start → SAME trace setup → durable Ready → 기존 attempt/grant/Open → 기존 관측
```

Start는 probe가 모두 붙었다는 주장이 아니다. Ready 서명만으로 살아 있는 actor를 대체하지 않는다.
느린 I/O 뒤 원래 현재성·신원·slot 검사를 생략하지 않으며 metadata worker는 기존 잠금 순서에서만
같은 actor를 조회한다. 초기화 시 native create나 사용자 GPU 프로그램은 실행하지 않는다.

## 실패·owner 상실·이전 원문

Start 응답 유실이면 tracer를 열지 않는다. Ready 응답 유실이면 원래 tracer를 닫고 failed/closed를
보존한다. commit 여부와 관계없이 같은 실패 객체를 재기동하지 않는다. signed Start가 있으면
두 메모리 slot이 모두 없어져도 새 capture를 생성하지 않는다. 첫 관측 raw 전에도 새 grant·Close·
physical 승격을 거절하며 기존 Open·claim·Unknown은 보존한다.

Start가 commit되지 않았고 tracer도 열지 않은 경우를 이미 실행된 GPU의 Gap으로 오인하지 않는다.
기존 Open/Close의 원문 복구는 재실행이 아니므로 기존 raw-copy 경로를 유지한다. 단, Open-only나
새 owner가 원래 tracing FD/maps를 잃은 상황에서 연속성·반환을 재구성했다고 주장하지 않는다.
전체 owner 상실 뒤의 적격 독립 반환·정산/복구 수용은 여전히 미완료다.

replay는 Start/Ready의 단일성, 원래 deadline 이후·allocation attempt/첫 native effect 이전 순서,
unit stop 이전, prefix hash, 고정 profile·identity·zero-miss coverage, Start→Ready→Open→관측의
동일 descriptor를 검사한다. 임의 fields/authority flags·늦은/중복 Ready·Ready 없는 attempt를 거절한다.
새 record가 없는 역사 journal은 기존 replay shape를 유지하며 기존 원문을 rewrite하지 않는다.

새 S1 record kind 2개는 의도적인 내부 계약 확장이다. 서버 API·DB/SQL001..062·중앙 release wire·
usage/release·원장·Credit 계산은 변경하지 않는다. 기존 ALL/first-driver/end/fence/전체 host FD-VMA
조건과 v647 완료 raw→불변 Close→terminal 순서를 유지한다.

## 시험·보존·남은 수용

source1616·기존6 source 변경/새 시험1개·이전1609 SHA 불변. 관련21파일 **666 수집/실행/통과**,
실패·오류·skip0·경고3·JUnit1659.393초다. 수집 목록/JUnit exact·전후 SHA가 일치한다.
새 시험40개는 양 profile, Start/Ready commit 전후 응답 유실·원래 FD 정리,
첫 raw 전 두 slot 상실/issuer 교체, 같은 actor와 metadata worker 교체/경쟁, prefix/identity/coverage
변조·순서·중복·과거 shape·grant 전 live coverage 상실을 검사한다. 커널/BPF/end는 명시적 TEST이고
signed S1/outbox는 실제다.

예비 통합11pass, 첫 계약31개 중17fail/14pass, 다음36개 중2fail/34pass, worker 보정2fail→2pass는
서로 다른 예비 소스 결과다. hash가 바뀐 시험용 복제와 잠금 없는 시험 호출 등을 수정했으며 이
수들을 최종 통과에 합산하지 않는다. 최종은 소스 고정 후 수집 목록/JUnit·전후 SHA를 대조한다.
662개 수집의 첫 회귀는 live coverage 보강을 위해 명시적으로 중단했다(exit130·JUnit 없음).
관측 timeout에 따른 재시작이 아니며 해당 부분 실행은 최종 통과에 합산0이다. 보강 예비6pass도 별도다.
설계 링크·OpenAPI·CRI proto·Ruff 검사/format·diff 공백·보호 경로 불변의 정적 검사7개도 통과했다.
실제 cluster/host 변경·GPU workload·제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 회귀 수집/실행0이다.
별도 읽기 전용 preflight는 기존 cluster/product/system namespace UID·조회 권한, 노드3개 Ready·
보고된 GPU allocatable2를 확인했다(유휴 GPU/물리 반환의 증거가 아님).
Spark는 kernel7.0.0-1019-nvidia/GB10/driver580.178.04다. 배포/호스트 변경·
GPU workload 실행0이며 이 조회를 실제 GPU·반환·정산 수용으로 합산하지 않는다.
offline Go cache·새 build cache·시험 자식022/parent077·새 /tmp fixture만 사용한다.
35DB·uv.lock·원본11·동결/native·역사 signed raw·민감 DB dump·oldGap/Unknown180을 보존한다.

다음 **P1-O3/R2:** 전체 owner 상실 뒤 원래 Gap을 보존한 적격 독립 반환/복구, target shared/export/
deferred/DMA 완전성 및 동일 실제 user grant 전 capture→GPU/S1/raw/archive/headACK/current 수용이다.
기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain→같은 설치 P2 공식 offline/TLS/분리 역할/
API·CLI·worker/복구→P3 운영 runbook/RC·고정 source 전수로 이어간다. 첫 배포판은 미완료다.
