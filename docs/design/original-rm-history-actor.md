# v0.760 — 원래 actor와 같은 S1의 단회 native 이력 연결

P1-O3/R2의 [S1 원문/분할 전달](rm-history-s1-chunks.md)을 원래 실행 actor에 연결하는 증분이다. 새 source·작업 스레드·journal·table·회계기를 만들지 않는다. 이 문서의 로컬 구현과 실제 Spark의 이전 native collector 시험은 별개다. 새 live 설치·사용자 LWS·전체 GPU·정산 수용은 아직 아니다.

## 같은 실행 소유권

기존 `OriginalTargetTraceActor`에 고정 history port를 추가한다. 허용 작업은 prepare/install/arm/seal/sample/links/close뿐이며 주소·offset·bytecode·외부 FD·caller source를 받지 않는다. 기존 mailbox와 권한 rendezvous를 재사용한다. native FD 작업은 같은 원래 actor 스레드, S1/lease/current 검사는 잠금을 보유한 원래 호출자에서 실행한다. actor 안에서 journal이나 authority lease를 호출하지 않는다.

history 실패는 sticky이며 그 observer의 FD만 단회 닫는다. 기존 RM/UVM 관측을 파괴하거나 새 actor로 재시작하지 않는다. actor가 먼저 종료되면 같은 원래 스레드의 terminal을 join한 뒤 캐시된 final links/close 결과만 인계한다. 숫자 FD를 재채택하거나 종료 결과를 재샘플하지 않는다. fork는 상속 잠금/mailbox 접근 전에 원래 PID 검사로 거절한다.

## 같은 S1, 효과와 commit 순서

`OriginalRMHistoryCapture`는 기존 `OriginalGSPOriginCapture`의 소유권/CAS/cleanup/owner-loss 경로와 기존 `OriginalGSPRawJournal`을 사용한다. mode는 `rm-dispatch-history`다. source/revision/attempt/capture/boot/cgroup은 같은 signed S1의 `dispatch_scope()`에서 유도하며 actor의 boot/group/level과 일치해야 한다.

읽기 전용 고정 profile 검사 → Begin commit → 원래 FD 설치(비활성) → Ready commit → arm 단회 → workload → Read intent commit → seal 단회 → 원문 복사 단회 → Raw commit → 현재성/동일 scope 재검사 → decode 순서다. 기록 응답 유실·seal/sample 오류는 재부착·재arm·재seal·재샘플 권한이 아니다. Raw commit 응답만 유실되었으면 기존 경로가 같은 원문의 재반환을 처리한다. decode/current 실패도 먼저 보존한 Raw를 지우지 않는다.

`retain_rm_history(expected_head=...)`는 내부 typed owner read다. 상태 poll이나 임의 RPC가 실행을 대신하지 않는다. 기존 relay가 같은 S1 전체를 복사하므로 새 credential/source/endpoint 없이 기존 outbox/API/archive/headACK 및 원래 서명/8KiB 분할을 사용한다. 부분 transport ACK를 native Raw/End·physical 권위로 승격하지 않는다. 이 증분의 새 coordinator 시험은 S1→기존 outbox/분할까지이며 중앙 API 시험은 이전 증거와 구분한다.

## 공식 초기화와 정리

공식 실행 선언의 명시적 `rm_history_observation: runtime-original-rm-dispatch-history/v1`만 허용한다. 기존 target-driver 및 GSP-origin opt-in이 함께 필요하다. pending/independent/member-bound 선언에서도 같은 옵션을 보존한다. 기본 설정에는 새 hook/관측 효과가 없다. 기존 preflight·ALL·source/권한 검사를 제거하거나 부적격 모드의 fallback을 추가하지 않는다.

기존 driver lifecycle을 생성하고 durable Open을 남긴 뒤, native Create 전에 같은 origin과 history를 설치한다. 부분 설치 전에 slot을 보유하고 slot identity/current를 재검사한다. 초기화 중에는 빈 sample을 읽지 않는다. lifecycle close는 history→origin→기존 trace/actor 순서로 자체 관측 FD를 정리하고 같은 relay를 재사용한다.

이번 시험에서 기존 공통 정리 경계의 결함도 재현했다. FD 설치 뒤 Ready가 commit되기 전에 실패하면 로컬 FD는 닫혔지만 미저장 link identity를 End에 넣어 종료/정리 기록이 거절됐다. 공통 `_finish()`는 Ready가 없을 때 링크 빈 목록과 Gap만 기록하도록 고쳤다. Ready를 만들어 넣거나 과거 기록을 바꾸지 않는다. Ready가 commit됐으면 기존 final/retained links 규칙을 유지한다.

권한/lease가 없더라도 원래 observer FD 정리는 먼저 수행한다. 그렇다고 End/Cleanup의 현재 권한을 면제하지 않는다. 정리 receipt가 거절되면 공백으로 남기고 원래 권한 회복 후 동일 결과만 수용한다. 닫힌 FD를 재작업하지 않으며 `resources_closed`는 관측 FD의 정리일 뿐 GPU 반환/fence가 아니다.

## 증거 수준과 다음 필수 작업

커널 sensor/native scalar/권한 입력은 명시적 TEST이며 S1/SQLite/서명·원래 스레드/rendezvous·outbox는 실제 로컬 구현을 사용한다. fake sensor는 journal에 접근하지 않고 원래 호출자가 commit 후 확인한 시험 snapshot만 사용한다. [봉인 기록](../evidence/original-rm-history-actor-2026-10-19.json)의 최종 관련16파일은 **507수집/실행/통과·신규67·실패/오류/skip0·warning5**, actual exit0/1203.79초다. 정적7+관련2명령exit0이며 실제 terminal·수집 nodeid/JUnit·동일 소스1767·raw81을 대조했다. audit556282/결과a281e0이다. 최신 전체713파일22801건은 수집만이며 최신 전수 실행은0이다.

초기67건은 pytest call 통과56/실패11/teardown 오류2(동일67 JUnit 행 중 오류 없는54)였고 공통 Ready 미commit 정리 결함과 TEST TID/issuer/receipt 기대를 보정했다. 두 번째67건은60통과/기존 정상 retain을 누락한 초기화 기대7실패였다. 알려진 기대값 보정을 위해 첫 관련 실행을 SIGINT로 정상 중단해47통과/exit2를 보존했으며 timeout·관측 liveness 실패가 아니다. 그 뒤 고정 소스의 최종507건을 새 `/tmp` fixture로 재실행했다. 감사기의 초기69 JUnit 행 가정도 같은67행의 teardown 오류 표현과 대조해 고쳤으며 제품/시험 재실행이나 신규 pytest 실패가 아니다. 초기 actor61·중간/의도 중단 통과를 최종507에 더하지 않는다.

기존1762 중 agent6개를 보정하고 module2/TEST3을 추가했다. 나머지1756개·server/evidence 계약·SQL001..062·uv.lock·동결45·원본11/역사적 서명은 같다. 과거 cd649fd/source1751의 전수22448통과/감사95547b와 Go 일반/race 각각 같은 고유664통과는 최신1767 전수 수용이 아니다.

로컬 캐시만 사용한 agent wheel의 실제 offline build와 wheel-only import는 두 명령 모두 exit0다. agent source297개의 wheel payload byte/SHA가 같은 고정 소스와 일치하고 새 history port/capture 및 원래 actor가 checkout이 아닌 wheel에서 import됨을 확인했다. `uv.lock`은 같다. devsafe에 build backend가 없는 것과 상대 `uv`가 PATH에 없는 것을 먼저 확인한 뒤 기존 `.venv/bin/uv`의 offline build를 사용했으며 새 backend/OS 설치는 없다. 다른 전체 패키지의 dependency 설치·whole release 설치·native IO·클러스터 수용을 뜻하지 않는다.

이 연결의 source/attempt labels와 메타데이터 이력은 실제 kernel source 인증·GSP allocation/Free/queue의 causal 결속·완전 RM 세대/inventory의 증거가 아니다. 모든 기존 source/key/history/physical/accounting/release/execution 권위는 계속 false다. 새 cluster/host/권한/OS/driver/DB35/Unknown/Credit 변경은 이 로컬 증분에 없다.

다음은 같은 승인 pilot에서 원래 실행의 prospective S1/actor/live 설치와 실제 이력 전달을 수용하고, GSP allocation/Free/queue의 causal 연결 및 exact580의 DUP/SHARE/legacy/XFER/위임/지연·실패/상한을 닫는 P1-O3/R2다. 독립 allocation/end/fence·FD-VMA·같은 사용자GPU/LWS·기존 중앙 비영 정산·지원 다중노드가 남는다. 이어 동일 설치 P2→고정 P3/RC·최종 안정 소스 전수로 종료한다. 같은 승인/완료 OS 재질문·Unknown/oldGap 소급·새 source 우회·선택 기능으로 종료 조건을 늘리지 않는다.
