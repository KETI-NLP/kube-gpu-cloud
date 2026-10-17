# v0.704 — 새 journal 읽기의 중복 replay 제거

기준 `899b5d7ffdc9fdd7e910dda90807e16ecce72cfb` / DB schema062. 같은 Git 저장소의 분리 branch에서 기존 shared journal의 중복 계산만 제거했다. 상태·서명·권한 캐시, 새 회계기·상태 권위, 현재성 검사 생략은 추가하지 않는다. 원래 `main`의 source1707/HEAD를 모든 reader 종료까지 유지한 뒤 `b935c2f`로 fast-forward 통합했다. 원전수의 실패 기록과 기존 자료는 보존한다.

## 확인된 동작과 수정 계약

기존 `SignedDispatchJournal.state()`는 `bundle()`이 이미 완전히 replay한 같은 원문 객체를 다시 replay했다. `append()`도 현재 이력에 같은 중복이 있었다. `_snapshot()`은 기존 identity·row count/size·정규 원문·sequence 읽기와 기존 계약의 완전한 replay를 한 번 수행해 `(raw, state)`를 반환한다. `bundle()`/`state()`는 같은 새 읽기의 각 결과를 선택하며, `append()`는 같은 새 pair와 기존 prospective replay를 사용한다.

모든 호출은 원문을 새로 읽는다. 이전 조회 승인·decoded 객체·검증된 head·현재 권한을 재사용하지 않는다. 새 원문과 추가할 원문은 각각 완전히 검증한다. 서명·한도·scope·head·이력·오류/제어 예외와 append의 SQL transaction/rollback은 그대로다. 현재 권한·CAS·ELF 전체 해시·FD/pidfd·원래 관측·중앙 usage/release·원장/Credit 경로는 변경하지 않았다. AST 대조로 원래 raw-read 본문과 다른 모든 메서드·SQL이 동일함을 확인했다.

## 진단과 실제 시험을 구분

원래 전수의 V4 callback-interface 항목은 재시작 없이 실제 통과했다. 비스레드 call2217.5526763498783초·스레드149.5248868446797초는 원래 e93 source의 관찰값이며, 무한 루프나 새 소스 성능/수용을 입증하는 값이 아니다.

원래 worker에 attach·주입·신호하지 않았다. 별도의 소유 로컬 fixture에 명시적 진단 한도를 적용했다. 첫25만 줄 한도는 정상 초기 검사 중에 소진되어 실패 원인으로 해석하지 않았다. 500회 현재성 호출의 C profile에서는 replay3038회·서명 검증29857회·ELF 전체 해시999회와 해시/JSON/replay 비용을 관측했다. 보정 소스의 같은500회 진단은 replay1525회·ELF 전체 해시999회였다. 이는 유한한 진단 prefix의 계산 횟수 대조이며 실제 처리량·시간 보장이나 전수 통과가 아니다.

별도 합성 모델은 현재성 검사를 no-op 카운터로 의도적으로 대체해 호출 구조31265회/가짜 pin102개를 셌다. 이 모델은 현재 권한을 검증하지 않았으므로 실제 소스 통과·allocation/fence/반환·정산 증거로 채택하는 수는0이다. 진단의 강제 실패도 원전수의 실제 실패로 합산하지 않는다. 제품에 no-op·권한 캐시·ELF 해시 생략을 적용하지 않았다.

신규15건은 수정 전13통과/2실패였다. 중복 `state` 및 append replay 횟수가 실패 원인이었다. 보정 후 실제15수집/15통과·오류/skip0을 확인했다. 조회마다 새 객체·변조된 원문·현재 bounds·현재 binding·반환 객체 변형·reopen·동일 ValueError/KeyboardInterrupt 전파·무변경·false authority를 검증한다. 부정 시험의 trigger 제거/SQL 변조는 새 TEST SQLite에만 적용하며 보존DB나 운영DB를 수정하지 않는다.

정적14개 관문·mypy680 오류0은 닫힌 실제 결과다. source1710을 고정한 최종 관련17파일 **540 수집/540 call 실행/540 종료/540 통과·신규15·실패/오류/skip0**이다. 실제 coordinator와4개 worker 모두 exit0이며 원래 collection/report/JUnit ID 및 source1710 전후SHA가 일치한다. 기존14개 직접 소비자와 core를 포함하며 신규15개 예비 결과나 합성 모델은 최종 관련 수에 가산하지 않는다. 새 전체680파일21490개는 **수집만 완료·새 소스 전수 실행/통과0**이며 원래21468개와 이전 신규7개 및 이번 신규15개를 구분한다.

[검증 증거](../evidence/fresh-journal-single-replay-v0704-2026-10-17.json)는 닫힌 실제 결과·별도 진단·원전수 실패 및 private176개 원문 경로/크기/SHA를 고정한다. 이전 v703 private138개도 보존하며 공개 문서에 자격이나 민감 원문을 넣지 않는다.

## 원전수와 남은 조건

수정 계측기로 원래8개 선택·순서의 e93 전수는21468수집/call/종료,21466통과/2실패·오류/skip0으로 끝까지 마쳤다. 실패는 기존 패키지 의존 경계와 정확한 직접 참조 목록이며 v703에 보정했다. 원래 첫 계측 시도의 INTERNALERROR 두 건·명시적 중단 여섯 건·부분 결과 제외·원본76파일 SHA·새 `/tmp` orphan DB의 명시적 종료와 데이터 보존도 유지한다. 과거 CPU publication/RPC bootstrap의 역사적 원인을 이번 통과로 소급 확정하지 않는다.

현재 source1710의 최종 관련 검증과12경로 최종 검토10개 관문이 실제 exit0으로 종료됐다. private176/이전138개 SHA·원본45개·자격 패턴·보호 경로와 현재성/ELF 불변을 대조했다. 커밋 `b935c2f` 후 재검토도 통과했고 main fast-forward 뒤 같은 source1710 SHA·private176/이전138·SQL001..062/uv.lock/보존45개·양쪽 깨끗한 작업트리를 실제 대조했다. 통합은 새 pytest 통과를 가산하지 않는다. 증거의 main_integration_followup에 닫힌 통합 결과와 다음 전수의 준비 입력 경로/크기/SHA를 기록한다. 문서 작성 시점 새 고정 소스 전수 통과0이다. 원래 전수 종료 사실은 새 보정 소스의 전수 통과가 아니다. 마지막 실제 제품 image690/수용694·후보697 철회·새 배포/GPU/실제 비영 정산0을 유지한다.

다음 **CI/P1-O3:** 고정 main 소스21490건의 새 전수→같은 build의 적격 독립 allocation/end/fence/전체 inventory/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 사용자 여정/복구→P3 장애·backup/restore·RPO/RTO·runbook·RC다. 첫 배포판은 미완료이며 완료한 OS/설치나 과거 Gap/Unknown 해제를 반복하지 않는다.
