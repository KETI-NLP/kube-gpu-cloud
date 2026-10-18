# 원래 관측 actor의 terminal 정리 인계 경쟁 보정

2026-10-19 KST·v0.751·schema062·기준 `d2ea520`. P1-O3/R2의 **원래 source/S1 정리 경로 보정**이다. [원래 actor 계약](gsp-original-actor-install.md)·[observer 전달](gsp-official-observer-binding.md)을 재사용한다. 실제 클러스터/BPF/GPU 수용이나 전체 allocation/end/fence·중앙 비영 정산 완료를 이 로컬 수정으로 대신하지 않는다.

## 실제 로컬 재현과 원인

한 worker의 `origin_call`/`close_trace`는 `finished`를 확인한 뒤 mailbox mutex를 획득했다. 그 사이 다른 worker가 같은 원래 actor를 종료하면, 실제 FD 정리는 성공했어도 `_exchange`가 종료된 actor라는 이유로 요청을 거절했다. 원래 S1에서는 final links를 놓쳐 Planned 관측 종료가 불필요한 Gap으로 바뀌거나, 이미 성공한 자기 FD 정리가 false로 기록됐다. 이는 **새로운 GPU 반환 근거가 필요한 상황이 아니라, 같은 원래 actor의 실제 정리 결과를 일관되게 전달하지 못한 구현 결함**이다.

실제 로컬 thread/Event/mailbox로 첫6건 실패와 teardown 오류1건을 재현했다. GSP links/close2건·일반 trace close2건·서명 S1의 Planned/cleanup2건이다. kernel/driver/FD syscalls는 명시적인 TEST다. 1차 보정 뒤 같은6건이 통과했지만, actor가 마지막 trace의 응답을 보내고 `finally`의 GSP 정리를 아직 수행 중이면 `finished`는 false였다. 이 구간에 새 mailbox 요청을 넣으면 원래 thread가 그것을 읽지 않고 종료했다. 추가4건 중 정상 종료2건은 실패·기존 실패 종료2건은 통과였다. 중간 통과를 최종 시험 수에 가산하지 않는다.

## 최소 보정과 유지한 경계

`OriginalTargetTraceActor._exchange`는 **같은 기존 mutex 안에서** 원래 process·scope·thread·transport를 다시 검사한다. 이미 finished이거나, 같은 actor가 모든 선언 trace index를 닫았으면 그 **동일 원래 thread를 join**하고 실제 finished·신원을 확인한다. timeout·Event 지연·PID 부재를 죽음이나 성공으로 바꾸지 않는다. 이 구간에서 actor는 더 이상 mailbox 요청을 처리하지 않고 자기 terminal 정리를 완료하며, caller의 권한/S1 callback을 기다리지 않는다. 새 request/스레드/센서·retry/rearm·FD 재개방은 없다.

반환 가능한 것은 기존의 두 결과뿐이다.

- GSP: 원래 exact port의 `links`/`close`·payload None에 한해 기존 `origin.final`/`close_result`를 반환한다. false/None은 true로 바꾸지 않는다. prepare/install/arm/sample은 거절하며 terminal result가 재실행/관측 권한이 되지 않는다.
- 일반 trace: 현재 선언의 원래 close만 기존 `cleanup_failed`가 false일 때 반환한다. 일반 관측 state/coverage와 pin 설치는 이 terminal 경로를 쓸 수 없다. GSP 자기 정리와 전체 actor 정리의 결과도 혼동하지 않는다.

live mailbox/rendezvous loop·원래 FD-thread `_run`·current callback·CAS·S1 쓰기·센서/프로필/epoch·원래 close 알고리즘은 바꾸지 않았다. `origin_call`의 cleanup payload None 검사는 live/terminal에서 같은 닫힌 계약을 적용하도록 앞당겼다. 이미 기록된 Gap/Unknown/cleanup 이력은 소급 변경하지 않는다.

S1 시험은 같은 원래 source의 Raw를 먼저 커밋한 뒤 다른 worker의 명시적 Planned **관측 종료**와 같은 actor 종료를 경쟁시킨다. 성공한 원래 final links·자기 FD 정리만 반영해 End/Cleanup을 기록하고 Raw/arm 횟수는 그대로다. Planned는 native 실행 종료·물리 반환·fence·정산 성공이 아니다. source 철회/current 실패·기존 Gap·불확실한 close는 기존 검사를 따라 그대로 거절/보존한다.

## 검증과 실제 실행 범위

새16사례는 real retained threads/Event/mailbox, immutable signed S1/SQLite와 기존 TEST syscall 경계에서 실행한다. mutex 이전 종료·finalization 중 대기·처리 불가 mailbox0·동일 thread/no restart·payload 거절·재설치/재arm/재독 거절·불확실 close의 동시8호출과 S1 Planned/cleanup을 검사한다.

최종 **관련12파일274수집/실행/통과·신규16 포함·실패/오류/skip0·warning24**, 전체 **704파일22438수집만·이번 source 전수 실행0**이다. 마지막 고정 source의2파일35건(d63c39 exit0)을 source 변경 없이 나머지10파일239건(b07ac7 exit0)과 합쳐 고유274 ID로 대조했다. 신규16·중간6통과·초기6실패/teardown1·추가2실패/2통과를 더하지 않는다. 초기 red의 JUnit은 teardown 오류 때문에7 event를 쓰지만 고유 testcase ID는6개다.

[봉인 증거](../evidence/actor-terminal-cleanup-handoff-2026-10-19.json)의 감사187c68 exit0·SHA `7471eff67f415c340d06541db82cebec4434b14cba19b49bede73acbfb19a847`·결과 SHA `f79368c7a6186ed1a923b8c9928f8fad40144c8b42d440f009c96be993a4b701`는 raw80참조/JUnit/source1751·이전1751중생산1/TEST2만 변경·보존45/원본11/SQL001..062/uv.lock을 대조했다. `_run`과 live mailbox 본문·나머지9개 actor 메서드 AST는 동일하다. 최종 선택17명령이 actual exit0이며 private `/tmp/gp762-terminal-cleanup.EFf639gD`의 완료 writer를 재실행하지 않는다. 문서 패치의 문맥 불일치 거절은 파일 변경0으로 보존하며 제품 실패로 세지 않는다.

기존 S1→outbox/raw/head/ACK/archive·source 철회·멱등/경쟁·원자 회계 불변 회귀도 실행했다. crypto/S1/SQLite와 새 `/tmp` PostgreSQL/API는 실제 로컬이며, urllib/커널/driver/cgroup/BPF/GPU/root/센서 값은 TEST다. 실제 pilot TLS·사용자 GPU·중앙 제품 정산 수용으로 표시하지 않는다. 보정 소스는 아직 실제 설치물로 배포하지 않았다.

이번 actual cluster/helper/node/host/hook/GPU/원래 제품 source·Unknown·정산 조회/변경0이다. 완료 V6/OS/같은 설치를 반복하지 않는다. 앞서 별도로 제시한 os_mem_copy2global hook/328byte/최대8FD/112byte/control RUN 승인 답변도 가정하지 않는다. 로컬 중앙 API 검증에 필요한 DB는 새 `/tmp` PostgreSQL만 사용하고 보존35DB는 시작/migrate하지 않는다. SQL001..062·uv.lock·원본11·동결45·과거 signed 원문을 보존한다.

## 다음 필수 수용

1. 원래 source/S1/module의 실제 제한capture·current·CPU/worker/link/miss/철회/FD 정리와 기존 raw/headACK/archive. 실제 추가 hook 영향은 완료 V6 승인과 구분한다. 이번 생산 actor bytes가 바뀌었으므로 고정 source의 다음 실제 수용에서는 이전 v749 payload를 최신으로 재명명하지 않는다.
2. exact580의 명시적 적격 범위·위임/지연/GSP·독립 전체 inventory/allocation/end/fence/FD-VMA, 같은 사용자GPU/LWS·기존 중앙 **비영** usage/release/원장/Credit·지원 다중노드.
3. 동일 설치P2 offline/TLS/분리DB/공식 API·CLI·worker·제한 자격/복구→고정P3/RC·안정 source 전수/배포·복구 수용. Unknown/oldGap·과거 제품718/source196을 새 기록으로 재검증/해제한 것으로 표시하지 않으며 선택 기능·별도 회계기·ALL 삭제/fallback은 없다. 첫 배포판은 미완료다.
