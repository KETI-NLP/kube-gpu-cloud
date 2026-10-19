# v0.766 — 현재 기대 응답 인식을 원래 S1·분할 전달·복구에 연결

P1-O3/R2의 [실제 기대 응답 인식](gsp-expected-response-recognition.md) 후속이다. 새 collector나 회계기를 만들지 않고 기존 prospective source/S1·원래 actor·서명 원문·내구 전달/복구를 재사용한다. 첫 배포판은 미완료이며 이 증분의 로컬 수용을 실제 사용자GPU/LWS·전체GPU·독립 물리 종료/fence·정산 수용으로 해석하지 않는다.

## 명시 선택과 원래 수명

새 closed opt-in profile은 `runtime-original-rm-gsp-recognized-copies/v1`, mode는 `rm-gsp-recognized-copies`다. 기본 실행은 새 관측을 켜지 않는다. 기존 history/joint profile·wire bytes는 그대로고 unknown mode/provider는 계속 거절한다. 공식 선언·member resolution·기동의 기존 profile 선택 경로를 사용하며 같은 원래 GSP capture/actor 없이 별도 capture를 재구성하지 않는다.

기존 `OriginalRMHistoryCapture`가 **원래 Begin에서 source/revision/attempt/cgroup·새 prospective capture epoch를 유도**하고 Ready를 commit한 뒤 Create 이전에 arm한다. 기존 `_HistoryPort`는 동일 원래 FD thread에 fixed trace만 설치한다. 모든 현재 권한/lease·metadata lock·CAS는 기다리는 원래 호출자에서 재검사하며 actor thread가 journal/권한 callback의 새 소유자가 되지 않는다. caller가 offset/address/bytecode/임의 trace를 주입하는 인터페이스는 없다.

새 mode가 선택되면 이미 실제 검증된 `_RecognitionTrace`를 쓰며 hook/map/kernel ABI·소유권·현재성·miss/단회 발행/정리는 변경하지 않는다. 기존4mode의 frame/links와 서명은 유지하고 새 mode의 **4frame(208/32768/36864/8256byte)·5link**만 명시적으로 추가한다. `recognition-entry`가 첫 link이며 나머지4개는 원래 joint 순서다. label/Ready 자체를 kernel/source 인증으로 취급하지 않는다.

## 원문 선 보존·단회 읽기·현재 권한

기존 순서 **Read intent COMMIT → 단회 seal/sample → Raw COMMIT → 현재 lease/scope 재검사 → strict recognition decode → 기존 lifetime replay**를 따른다. 같은 retry는 커밋된 동일 Raw만 재해석하며 install/arm/seal/sample을 반복하지 않는다. stale CAS는 Read나 살아 있는 trace를 소비하지 않는다. ambiguous COMMIT은 기존 journal 상태를 재검사하며 아직 커밋되지 않은 원문을 만들거나 재관측으로 대체하지 않는다.

`last_recognition`은 같은 Raw에서 얻은 메모리 해석 결과뿐이다. 별도 journal/table/상태 권위를 만들지 않는다. 기존 `last_diagnostic`은 같은 원래 native batch, `last_rpc_lifetimes`는 기존 순수 replay 결과이며 반환 Raw는 바꾸지 않는다. 해석 실패/부분 receipt·current loss에서도 원문은 남고 기존 Gap/ScopeLost·자체 FD 정리로 닫힌다. 정리 권한과 신규 관측 권한을 혼동하지 않으며 권한 소실로 자기 FD 정리를 막지 않는다.

기존9개 source/queue/firmware 소비/전체params/RM linearization/generation/전체GPU/physical/accounting flag는 false이고 생성자로 주입할 수도 없다. 인식된 기대 응답이 semantic RPC 성공·앞선 history/async 개별 완료·전체 queue 수명·물리 반환/fence를 뜻하지 않는다. metadata Free0·관측 종료·ACK·서명·fixture로 전체 적격성/중앙 반환 조건을 낮추지 않는다.

## 기존 내구 원문·분할·API/archive/headACK·복구

78096byte frame은 기존 opaque signed native Raw record에 먼저 보존된다. 기존8KiB fragment20개·기타 record5개, 총25batch로 기존 outbox/API/archive/headACK에 전달한다. envelope32768byte·record196608byte·최대24fragment와 서명/순서는 올리지 않는다. fragment 재조립 후 **원래 native 전체 서명**을 검증한다. outer observer 서명이나 새 fragment hash만으로 원래 서명을 대체할 수 없다.

부분 head/ACK는 운송 진행만 뜻하며 native Raw/end/cleanup이나 source·물리 권위를 만들지 않는다. 유실/재정렬/교차 session/key·데이터/hash/offset 변경·중복은 기존 prefix/멱등 receipt/불변 감사로 처리한다. 응답 유실 후 같은 signed envelope를 재전송하고 현재 권한 철회는 다음 batch에서 재검사한다. 실제 로컬 API/archive 수용에서도 기존 비영 Credit hold·ledger·예약/quota를 바꾸지 않는다.

기존 `RuntimeGSPRawRecovery`는 원래 committed prefix·서명을 기존 outbox에 복구한다. 원래 key가 사라진 재시작에서도 관측자/actor·FD·새 source/epoch·서명자를 부활시키지 않는다. 보존 boundary DB는 byte 동일하며 같은 recovery 재요청과 별도 재시작이 envelope를 다시 서명하지 않는다. 원래 source196/Unknown180/oldGap을 소급 인증하거나 새 source/project로 우회하지 않는다. DB35는 시작/migrate하지 않는다.

## 검증 결과와 보존

[봉인 증거](../evidence/original-recognition-s1-2026-10-19.json)의 고정 source1795에서 **관련24파일512수집/실행/통과·새사례79 포함·실패/오류/skip0·warning9(3+6)**다. 겹치지 않는256/256의 실제 terminal·JUnit/nodeid·전후SHA를 감사했다. 정적7·관련4명령exit0·audit04cb54/result5afb86/raw66이다. **전체732파일23238수집만·최신 전수 실행0**이며 이전 source의 전수 통과를 새 통과로 가산하지 않는다.

원래 S1/SQLite/actor thread/서명·API/새 `/tmp` PostgreSQL/archive·서명자 없는 복구는 실제 로컬 시험이다. kernel/driver/권한/allocation 입력은 TEST이며 새 live source/S1·사용자GPU/LWS·독립 physical/fence·정산 수용은 아니다. 신규79사례 중간 통과와 최초 runner의 잘못된 TEST 파일명 assertion은 보존하되 최종512에 가산하지 않는다. production 보호 조건 완화는 없다.

v0.765의 실제 단일 raw78096byte·native15/copy36/인식18건은 **현재 로컬 TEST 라벨/서명으로만** 재생했다.20조각/25batch 재조립 뒤 frame byte/hash는 그대로고 fresh interpreter2회도 같다. 원래 source/current/서명자/actor를 부활시키거나 과거 캡처를 새 prospective source로 등록하지 않는다. 새 actual 캡처가 아니다. offline agent305/evidence75source 모두 wheel byte 일치·빌드2/import1명령exit0이며 설치/rollout은0이다.

기존1785source·실제5hook collector·SQL001..062/uv.lock/동결45/원본11·역사적 서명 원문을 보존한다. 새 host/권한/RBAC/OS/driver/whole 설치/제품DB/DB35/Unknown/Credit/slot 변경은0이다. 봉인 raw와 staged15파일·문서/diff 검토2명령을 대조하고 guarded fast-forward·main/구현 작업트리 clean을 확인한 뒤 커밋을 완료한다. 결과는 같은 증거 root의 `review-result.json`/`postcommit.json`에 기록한다.

## 다음 필수 개발·시험

같은 승인 pilot의 **prospective 원래 실행에서 새 mode의 실제 source/S1·current·내구 전달 수용**과 exact580 명시적 완전 지원을 검증해야 한다. queue의 실제 수명·비동기/공유/위임/지연·독립 allocation/end/fence/FD-VMA는 별도 잔여이며 이번 관측 부분집합으로 대신하지 않는다. 이미 끝난 OS/같은 ALL3/같은 fixture·동일 승인 반복은 하지 않는다.

그 뒤 같은 사용자GPU/LWS의 기존 중앙 **비영** usage/release·원장·Credit 정산/지원 다중노드 → 동일 설치 P2 공식 offline/TLS·분리 DB 역할·API/CLI/worker 여정 → 고정 P3/RC·최종 안정 소스 전체 회귀로 첫 배포판을 닫는다. 새 회계/선택 기능·partial 합집합·진단 flag 승격·Unknown timeout/SQL 해제는 없다.
