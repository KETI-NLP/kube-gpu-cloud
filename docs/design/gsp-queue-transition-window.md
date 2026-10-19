# v0.769 — 큐 전이 발생 시 원문 보존과 캡처 무효화

P1-O3/R2의 [직접 receipt–MQI 결속](gsp-direct-receipt-queue.md) 후속이다. 기존 MQI 주소 그룹을 큐 생성 세대라고 취급하지 않는다. 관측 시작 전부터 존재한 큐의 생성을 소급 증명하지 않으며, 이번 구현은 **캡처 중 관측한 특정 큐 전이를 무시하지 않도록 하는 invalidation guard**다. 큐 수명·모든 reset 부재·물리 반환/fence·정산 권위의 완성이 아니다.

## 공개 경로와 전역 경계

고정 공개 580.178.04 소스/ARM ELF에서 `GspMsgQueuesInit`의 컬렉션·공유 영역·작업 영역 초기화, 초기화 실패의 작업 영역 정리, `GspStatusQueueInit` 실패 정리, `GspMsgQueuesCleanup`의 작업 영역/컬렉션 정리 **7개 호출 지점**을 대조했다. 컬렉션 최종 free만 관측하면 작업 영역 초기화 실패를 놓치므로 둘을 구분한다.

`verify_gsp_queue_window_abi.py`는 기존 whole-module/receipt oracle 뒤 **실제로 파싱하는 bytes의 전체 SHA를 다시 검사**하고, 7개 함수 전체 hash·10개 named relocation을 검증한다. `portMemSet`은 `os_mem_set`으로 tail branch한다. `portMemFree`는 callback에 간접 분기하며 기본 free wrapper→untracked→`os_free_mem`의 tail chain도 대조했다. **간접 dispatch의 모든 runtime 경로를 증명한 것이 아니므로**, OScallback까지 도달한 이 고정 LR의 양성 관측만 사용한다. ELF는 데이터로만 읽고 ARM module을 실행하지 않는다.

새 callback은 `os_mem_set`/`os_free_mem` entry에서 LR만 비교한다. notrace 내부 함수에는 부착하지 않는다. 전이는 다른 worker/cgroup에서도 발생할 수 있으므로 이 두 callback에는 cgroup 필터를 적용하지 않는다. master의 원래 epoch/digest·arm/seal을 검사한 후 선택한 7개 site만 집계한다. **추가 PID/TID·데이터 포인터·payload·사용자 메모리·가변 stack 읽기는0**이며 LR/주소/사용자 식별자를 원문으로 내보내지 않는다.

선택한 전이를 보면 **먼저 기존 master sticky error를 설정**하고 새 ARRAY에 건수와 site bit를 원자 집계한다. ARRAY lookup 실패·상한/포화도 성공한 빈 구간으로 돌아가지 않는다. 원래 callback admission/seal·소유자 정리를 재사용하고 native/copy clock은 증가시키지 않는다. 새 callback의 helper는 map lookup뿐이다. arm 이전과 seal 이후의 전이를 이 캡처의 관측이라고 주장하지 않는다.

## 원래 S1·기존 mode 보존

새 closed profile `runtime-original-rm-gsp-queue-window/v1`/mode `rm-gsp-queue-window`만 선택한다. 기존5hook·6frame·서명·기본 bytecode는 바꾸지 않는다. 새 mode는 **7hook/12map/관측FD35**, map value97680byte(allocator/key overhead 제외)다. 이전11map/FD28에 집계 ARRAY32byte·OS entry2개가 추가된다. 7번째64byte frame은 같은32byte 상태의 before/after이며, drift·비영 건수/site·reserved word는 모두 Gap이다.

원래 actor/S1·현재 권한/lease·CAS·단회 Read intent/seal/sample·**Raw COMMIT 후 decode**를 재사용한다. sample은 원래 단회 시도 소모 규칙을 유지하므로 추가 map의 부분 read/identity 상실을 재시도로 숨길 수 없다. 전이는 이미 커밋된 Raw를 남기고 Gap/원래 소유자 cleanup으로 닫는다. 새 source/key/table/journal/회계기나 현재 mode의 조용한 호환 변경은 없다.

Raw80224byte는 기존8KiB20fragment/25batch·outbox/API/archive/headACK·keyless 복구로 전달한다. envelope32768·record196608·최대24fragment 한도는 유지한다. 계획된 관측 종료·ACK·조용한 구간을 물리 종료/반환이나 원래 source 연속성으로 바꾸지 않는다.

## 실행 증거와 미완료 조건

같은 승인 개발 Spark/helper의 cluster/node/boot UID·driver/module·기존 설치/권한을 읽기 전용18명령으로 재확인했다. source1751 기반 설치와 기존22prefix는 보존했다. 최신19개 production component의 변경하지 않은 함수 본문을 private memory에서 결속한 실행이며 최신 whole 설치·원래 제품 source/S1 live 수용이 아니다.

실제 단일 native15/copy36/직접 receipt18, 두 thread native8/copy24/receipt12/overlap5쌍을 관측했다. 각 전이 집계0·인식 미해결0·7link/miss0·정리 오류0·관측FD35/native3 또는4·자기Root3 또는2단회Free·FD집합 복원·actual각22명령exit0다. 각 MQI 그룹1개이며 **두 thread는 한 노드이고 다중노드나 실제 다중 큐 검증이 아니다.** 실제 reset/전이 양성 자극은 하지 않았다. 전역 다른 cgroup 전이·Raw-before-Gap·실패/경쟁/재시작은 CPU/로컬 TEST 입력으로만 검증했다.

실제 원문80224byte의 로컬 TEST 라벨/새 TEST 서명 재생은20조각/25batch 뒤 byte/hash가 같고 새 interpreter2회도 같았다. agent311/evidence75source offline wheel 바이트/import3명령exit0다. 새 host 권한/RBAC/OS/driver/설치/제품DB·DB35·Unknown/Credit/slot 변경0이며 SQL001..062·uv.lock·원본11·동결45·역사적 서명을 보존한다.

최종 고정 source1822의 **관련46파일899수집/실행/통과·실패/오류/skip0·warning12(8+4)**다.450/449 두 구간의 terminal/JUnit/nodeid·전후SHA와 정적8/관련4명령exit0를 대조했다. 신규76은 이899에 포함하며 중간33/신규76을 중복 가산하지 않는다. 최초 CPU TEST scenario가 마지막에 자체 decode를 호출해 의도한 Gap을 Raw 전달보다 먼저 거절한1실패/24통과를 보존했다. 해당 TEST는 그 거절을 명시 검증하고 S1 fake에 원문을 넘기도록 보정했으며 생산 검사를 완화하지 않았다. 이후33/76·최종899가 통과했다.

[봉인 증거](../evidence/gsp-queue-transition-window-2026-10-19.json)의 audit `d22aa8a0fca931e2b5ea87cb46bcc5c42933e524263a5126d3cd61ce3b30d17a`/result `99363462a2c66f7db8f13506d0f566b95502447cfcfab36e7af3eaad0314c3db`/raw171·source/actual/wheel byte를 대조했다. 전체750파일23457은 수집만 했으며 최신 전수 실행은0이다. 커밋 전 staged diff/문서 검토와 main fast-forward·clean 기록은 같은 root의 `review-result.json`/`postcommit.json`에 보존한다.

**전이0은 출생/주소 재사용 배제/모든 reset의 부재 증명이 아니다.** 큐가 생기기 전부터의 적격 원래 source에서 birth-bearing incarnation·재초기화·파괴와 실행/receipt를 직접 결속하는 다음 단계가 필요하다. 간접 allocator/누락된 reset·비동기/공유/위임/지연·원래 source/S1/current/내구 전달·exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA를 닫은 뒤 같은 사용자GPU/LWS·중앙 비영 정산/지원 다중노드 → 동일 설치P2 → 고정P3/RC·최종 안정 소스 전체 회귀로 종료한다. 같은 승인/완료OS/ALL3 반복·partial 합집합·진단 승격·Unknown/oldGap 소급·새source/project 우회·선택 기능 추가는 없다. **첫 배포판 미완료**다.
