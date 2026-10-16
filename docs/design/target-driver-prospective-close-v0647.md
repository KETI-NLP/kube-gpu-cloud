# v0.647 — 완료 관측 → 새 불변 allocation Close → 관측 terminal

기준 `ad787f6` / DB schema062. [증거](../evidence/target-driver-prospective-close-v0647-2026-10-16.json).
P1-O3/R2의 producer 시각 연결이다. **관측 map 완료는 물리 반환·중앙 정산 권위가 아니며,
이번 LOCAL 시험은 실제 사용자 GPU/첫 배포판 수용이 아니다.**

## 새 Close를 만드는 순서

v646은 늦은 완료를 이전 allocation 종료시각의 반환으로 소급하지 못하게 했지만, 자동 producer가
Close를 먼저 만들면 이후 지연 정리가 끝나도 그 새 실행의 시각 연결을 충족할 수 없었다.
이제 기존 `OriginalGPUAllocationIssuer._close`가 original end를 명시적 live/retired 방식으로 검사한 뒤
같은 capture에서 완료 raw를 먼저 보존한다. 미완료면 `driver_observation_pending=true`와 기존 publication
status만 반환한다. 원래 Open·시작시각·outbox·claim·actor를 유지하고 Close/종료시각을 만들지 않는다.
timeout·관측 누락·Pod/API 부재에서 완료를 추정하지 않는다.

완료가 확인되면 현재 권한/원래 slot·claim을 다시 검사하고 **그 뒤 읽은 원래 clock**으로 한 번만
기존 signed `GPUAllocationClose`와 기존 allocation outbox를 기록한다. node control은 그 Close를 확인한
뒤에만 같은 capture의 terminal을 남기고 자기 FD를 닫는다. 정상 이력은 다음 인과 순서를 가진다.

```text
같은 capture의 completed nonterminal raw → 원래 immutable Close → 같은 counter의 terminal raw
```

원래 end가 확인돼도 driver 정리가 미완료면 해당 자원의 allocation은 계속 열린 상태다. 과거 native
프로그램 종료시각으로 비용을 잘라내거나 Close를 미리 기록한 뒤 UPDATE하지 않는다. 기존 중앙
usage/release·원장·Credit이 이 종료 구간을 처리하며 새 회계기는 없다. 이미 commit된 Close는 기존
recover 경로에서 원문 그대로 복사한다. 예전 늦은 완료·Gap·Unknown을 새 시각/관측으로 소급 정정하지 않는다.

## 종료 후이되 Close 이전인 관측의 원래 custody

`OriginalTargetDriverLifecycle.retain_ended(retired=...)`는 같은 creator metadata→journal lock 안에서
고정 boolean end mode와 **현재 호출 thread**만 잠시 보유한다. 호출자가 proof·시각·새 경로·provider를
전달하지 않는다. 매 binding 검사마다 기존 original kernel custody의 `inspect_end` 또는 명시적
`inspect_retired_end`를 재호출하고 Open boundary·원래 anchor invocation/hash·같은 held group/owner·
creator/GPUMap/boot/module/권한을 대조한다. live path 실패를 retired 성공으로 바꾸는 fallback은 없다.

따라서 원래 cgroup/anchor의 live path가 사라졌어도 **원래 보유한 pidfd/end/root의 positive readback**이
있으면 같은 actor로 관측할 수 있다. 신원/권한 상실, source 오류, 다른 호출 thread scope는 거절한다.
end mode는 finally에서 해제하며 새 launch/provider bit가 아니다. 관측 append 실패는 기존과 같이
failed/close를 보존하고 재관측·재생성하지 않는다. 원래 claim과 Unknown은 유지한다.

producer는 선택된 capture를 느린 I/O 뒤 다시 확인한다. early planned terminal·failed capture·slot/index
유실·signed target 이력이 있는데 두 slot이 사라진 경우 새 Close를 거절한다. 관측이 설정되지 않은
기존 경로는 기존 kernel/end/current 계약을 유지한다. 첫 raw 이전 전체 metadata 유실을 검출하는
grant 전 durable capture 시작과 전체 owner 상실 복구는 여전히 남은 작업이다.

## 반환 거절 검사와 호환성

기존 physical producer의 deny-only interlock은 같은 완료 nonterminal이 Close 이전에, 같은 counter의
terminal이 Close 이후에 있어야 통과한다. 수가 맞더라도 Close 이전에 관측을 종료한 이력은 연속성을
보장하지 않으므로 거절한다. counters·서명·ACK가 physical/fence 권위로 승격되지는 않는다.
ALL inventory·first-driver preflight·독립 end/fence/전체 host FD-VMA·중앙 현재 심사 조건은 유지한다.
schema/SQL·서버 API·source/key·wire·내부 Credit 및 원장 계산 변경0이다.

## 시험·보존·남은 수용

안정화 source1615·기존5 source 변경/새 시험1개·이전1609 SHA 불변이다. 관련15파일 **473 수집/실행/통과**,
실패·오류·skip0·경고3·JUnit1039.681초다. 수집 목록/JUnit exact·시험 전후 SHA가 일치한다.
신규24개와 기존 end 시험의 early-terminal parameter1개를 포함한 신규25개다.
명시적 양 end mode, 지연 중 Open 보존/11초 뒤 Close, worker pool 교체/경쟁, 권한·slot 상실,
S1 append 유실·Close/AllocationSnapshot/outbox 응답 유실 전후·불변 종료시각·scope 해제/다른 thread 거절,
historical Close 복구와 physical interlock을 검사한다. 커널/driver/end는 명시적 TEST이고 S1/outbox는 실제다.

예비39pass와 새 producer 예비22pass는 별도 실행이며 최종 통과에 합산하지 않는다. 예비 producer 뒤
추가한 scope/positive-end 상실2개를 포함한 안정화 source 전체 관련 결과를 최종 증거에 기록한다.
설계 링크·OpenAPI·CRI proto·Ruff 검사/format·diff 공백·보호 경로 불변의 정적 검사7개도 통과했다.
실제 cluster/host/GPU/제품 배포·실제 DB 접속/새 실제 수용0·전체 프로젝트 회귀 수집/실행0이다.
기존 offline Go module cache·새 build cache·시험 자식022/민감 parent077·새 /tmp PG만 사용한다.
35DB·SQL001..062·uv.lock·원본11·동결/native/역사 signed raw·민감 dump·oldGap/Unknown180을 보존한다.

다음 **P1-O3/R2:** grant 전 durable capture 시작/연속성·전체 owner 상실 복구 및 target shared/export/
deferred/DMA·원래 end/fence/전체 host FD-VMA의 적격 독립 반환 검증이다. 이어 동일 실제 user GPU/
S1/raw/archive/headACK/current와 기존 중앙 비영 정산·다중노드 학습/추론·진척/ETA·중지/drain,
같은 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker/복구→P3 runbook/RC·고정 source 전체 회귀다.
