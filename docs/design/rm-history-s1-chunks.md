# v0.759 — 같은 S1의 native 이력 원문과 제한 분할 전달

P1-O3/R2의 [native 이력](rm-native-dispatch-history.md)을 기존 원문 보존·전달 경로에 연결하는 증분이다. [검증 기록](../evidence/rm-history-s1-chunks-2026-10-19.json)은 로컬/합성, 기존 실제 byte의 로컬 재생, 과거 기준 소스의 실제 전수를 구분한다. 새 cluster capture나 적격 physical/LWS 정산 수용이 아니다.

## 원래 소유권과 원문

기존 `OriginalGSPRawJournal`·`SignedDispatchJournal`에 `rm-dispatch-history` mode를 추가했다. Open/Ready·creator/source·중앙 Owned·현재 module/cgroup·lease/CAS·현재 PID·불변 이력을 그대로 재검사한다. `dispatch_scope()`의 cluster/node/boot/source/revision/attempt/capture/group/level은 같은 signed S1에서 유도하며 JSON의 임의 source/handle을 받지 않는다. labels의 원래 소유권 결속과 sensor의 전체 범위·source/key attestation은 다르므로 기존 false 권위를 유지한다.

Begin은 관측 FD/효과 전에, Read intent는 단회 sample 전에, Raw는 semantic decode 전에 commit한다. frame80+65536byte와 completion link1개의 원문을 기존 S1에 온전히 보존한다. frame의 의미가 잘못돼도 버리지 않는다. stable/sealed는 copy metadata뿐이며 모든 kernel dispatch 의미의 완전성·전체 RM·물리 end의 증거가 아니다. intent/Raw commit 응답 유실은 재관측 권한을 주지 않으며, 원래 Raw의 정확한 재반환과 불확실 read의 거절을 유지한다. owner loss에서는 기존 recovery가 이미 commit된 signed bytes만 복사한다. native key·runtime·sensor를 재구성하거나 과거 Gap을 바꾸지 않는다.

## 전송 계약

기존 observation의 **batch/서명 envelope 한도32768byte**, 원래 S1의64MiB 한도와 observer/source 권한은 그대로다. 새 `gsp-diagnostic-chunks-v1`은 같은 `NativeDiagnostic`·관측 source/epoch·같은 capture session·API·outbox·archive·head/ACK 안에서만 동작한다. SQL/table·새 journal·accountant는 없다.

- 원래 native signed record의 canonical bytes를8KiB씩 분할한다. record 최대196608byte/24조각, diagnostic session 최대29개 batch다. metadata는 원래 record의 hash/전체 길이/offset과 같은 pod/scope/journal key이며 임의 payload/추가 필드/대문자 hex·boolean 정수·상한 초과는 거절한다.
- 큰 Raw만 조각화한다. 작은 Begin/Ready/Read/End/Cleanup은 원래 signed record 그대로다. 조각의 observer 서명은 그 조각의 전달만 인증한다. 조각들은 원래 native key·서명·native history를 인증했다고 표시할 수 없다.
- 중앙은 현재 source 권한 아래 원문을 기존 불변 저장소에 보존한다. 연속 transport prefix의 offset·hash/길이·identity·순서·중복·종료를 검사하고 마지막 조각에서만 전체 원래 native signature와 닫힌 record/FSM을 검증한다. 부분 prefix는 `transport_pending`일 뿐 Raw/End/Cleanup이 아니다. 원래 native record의 timestamp·서명·bytes를 갱신하지 않는다.
- 뒤 조각이 먼저 도착하면 기존 Gap/빈 head와 불변 receipt를 유지한다. 앞 조각이 채워지면 원문에서 연속 head를 전진시키되 과거 ACK는 바꾸지 않는다. 잘못된 원래 서명/조립/순서/섞인 프로토콜은 기존 Conflict다. 일부 조각의 Accepted/ACK는 native 완결·현재 physical 권위가 아니다.
- 로컬 복사 commit 응답 유실에는 같은 결정적 조각 prefix를 재사용한다. HTTP ACK 유실/서명자 없는 outbox 재시작은 기존 lookup-before-retry, 동일 envelope/receipt·archive 검증 경로를 따른다. 철회 뒤 새 source/key/목적지로 우회하지 않는다.

기존 allocation-request/free-copies의6-step wire 형식은 유지한다. 같은 입력으로 이전 v758 projector와 canonical batch 및 서명 envelope의 byte 일치를 별도 검증한다. 모든 source/key/history/whole GPU/physical/accounting/release/execution 관련 권위는 계속 false다.

## 실제 시험과 보존

최종 **관련17파일531수집/실행/통과·신규37·실패/오류/skip0·warning3**, 정적7+관련2명령 actual exit0다. 원래 S1의 큰 Raw commit/응답 유실·source/attempt/group 유도·같은 S1→API, 부분 outbox commit·owner loss/원래 native key 없는 두 번의 복구, 중앙의 순서 역전/경쟁 중복/불변 ACK·부분 ACK 뒤 source 철회·비영 Credit hold/원장 불변, HTTP ACK 유실/서명자 없는 재시작·archive 검증을 수용했다. GPU/kernel/권한 입력은 TEST이고 DB/API/SQLite/서명·복구는 실제 로컬 fixture다.

최신 source1762의 **전체710파일22734수집만·최신 전수 실행0**이다. 기존1758 중6개를 보정·module1/TEST3을 추가했으며 나머지1752·SQL001..062/uv.lock·동결45/원본11은 동일하다. 초기 집중36건의34통과/fixture2실패(없는 context-manager 사용, early-End 시험 객체 alias)·타입1진단을 보정했고, 중간 pure168·이전904를 최종531에 더하지 않는다. malformed JSON의 별도 비변경 점검도 ValueError 거절이며 새 actual capture가 아니다.

기존 실제 frame65616byte의 로컬 wire 재생은 **TEST native signed record132613byte→17조각/총22batch, 최대 signed envelope17956byte**, 전체 frame byte 일치다. TEST 키를 enroll하거나 기존 actual을 새 original S1 증거로 바꾸지 않았다. 기존2mode/각6batch의 canonical 및 signed envelope는 이전 v758 projector와 동일했다. 감사9afe58/결과442066/raw45이며 세부 원문은 별도 private 경로에 보존한다.

## 증거 수준과 다음 필수 작업

실제 새 `/tmp` PostgreSQL·API·SQLite·서명·archive로 같은 원래 S1의 큰 Raw→outbox→중앙 prefix까지 검증한다. kernel/authority/source 입력은 명시적 TEST fixture이며 실제 사용자 LWS·GPU·비영 정산으로 표시하지 않는다. 기존 Spark15dispatch의 frame65616byte도 SHA를 대조해 새 전송에 로컬 재생한다. 이때 사용한 키/registration은 로컬 TEST-only이고 enroll하지 않는다. 과거 실제 bytes를 새 원래 source/S1의 실제 포착으로 재명명하지 않는다.

기준cd649fd/source1751의 원래 전수는 8구간 모두 actual terminal·Python22448수집/실행/teardown/통과·실패/오류/skip0을 nodeid/JUnit/원문/hash로 감사했다. Go 일반/race는 각각 동일 고유664통과다. 전수 감사 뒤에만 기존 descendant v758까지 main을 fast-forward했다. 이는 source1762의 최신 전수 통과가 아니며 최종 RC 고정 소스 전수는 여전히 필요하다.

다음 P1-O3/R2는 기존 original actor의 고정 history port·단회 arm/seal/raw-before-decode/정리 인계를 같은 prospective S1에 실제 연결하고, GSP allocation/Free/queue와 client/object의 **causal** 결속을 검증하는 것이다. 현재 collector는 내부 구현이며 공식 actor/public CLI에서 새 mode의 live 설치·sample·rollback 수용은 아직 아니다. 완료 순서를 RM linearization으로 가정하지 않고 DUP/SHARE/legacy/XFER/위임/지연·유실/상한의 명시적580 전체 범위·독립 allocation/end/fence/FD-VMA를 닫아야 한다. 같은 ALL3/OS를 반복하거나 기존 부적격 gate를 삭제·부분 mode 합집합/diagnostic 승격으로 우회하지 않는다.

그 뒤 같은 사용자GPU/LWS·기존 중앙 **비영** usage/release/원장/Credit 정산/지원 다중노드→동일 설치P2의 공식 여정→고정 지원 범위P3/RC·안정 소스 최종 전수로 종료한다. 보존35DB/Unknown/oldGap·SQL001..062/uv.lock·동결45/원본11/역사적 서명은 유지하며 첫 배포판 미완료다.
