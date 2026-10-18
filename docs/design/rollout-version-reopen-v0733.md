# v0.733 — 닫힌 v732 배포 계약·journal 생성/재열기 분리

2026-10-18 KST·기준7de0da1/b43a185·schema062. [원문·독립 감사](../evidence/rollout-version-reopen-v0733-2026-10-18.json). 실제 제품718/원래 전수57080은 변경하지 않았다. 새 실제 rollout·사용자GPU/S1/물리 반환/중앙 비영 정산 수용은 아니다.

## 버전 계약과 추가로 발견한 재열기 경쟁

공식 runtime update의 닫힌 집합에 필요한 **`v0.732` 한 literal**만 추가했다. 현재 권한·UID/boot·CAS·네 대상 선행 검증·Secret/archive/non-release 보존·응답 유실/멱등 재시작·임의 버전 거절은 그대로다. 신규10건은 수정 전3통과/7거절→literal 추가 후10통과다. 인접731/733·732 줄바꿈은 계속 외부 I/O 전 거절된다.

처음 합친13파일351수집 회귀에서 **b43a185의 재열기 제약이 과도한 경로**를 발견했다. 이미 생성된 journal의 mutable constructor도 EX nonblocking을 요구해, `test_two_delete_writers_commit_only_one_intent`에서 한 writer가 constructor에서 거절될 수 있고 다른 writer는 constructor 뒤2-party barrier에 남는다. 자기 시험PID140703/부모140697·명령·자기 fixture directory·futex 대기를 읽기 전용으로 확인했다. 단순 관측 timeout이 아니다. 정확한 별도 pytest만 SIGTERM으로 종료했고 child actual exit-15·coordinator exit1·JUnit 없음·원문/fixture 보존이다. **351건의 실행/통과 수는 수용하지 않는다.** 원래57080/pilot/사용자 프로세스에는 신호·ptrace·재시작0이다.

추측에 그치지 않고, 유효한 기존 journal을 다른 shared directory lock과 함께 여는 결정적2사례를 추가했다. read-only는 통과하지만 mutable은 `S1PilotDeleteInitializationBusy`로 거절되는1통과/1실패를 재현했다.

## 최소 보정·유지한 경계

모든 constructor가 같은 private directory의 **SH nonblocking**을 먼저 잡는다. mutable이며 `lstat`에서 journal이 아직 없을 때만 **EX nonblocking으로 승격한 뒤 원래 O_EXCL 생성**을 한다. 생성 중 EX는 그대로이므로 노출된 빈 파일을 reader가 미완료 schema로 읽는 최초 경쟁은 계속 막는다. 이미 존재하는 journal의 writer들은 함께 재열고 기존 SQLite header/intent transaction이 직렬화한다. 파일 존재는 lock 모드만 선택하며 신원·완료·작업 권위가 아니다. 원래 binding/immutable header/lineage 검증은 반드시 통과해야 한다.

private directory/held-named inode 검사·모든 종료의 자기 FD close·busy의 외부 효과 전 명시 거절은 유지한다. sleep/poll/자동 재시도·새 lock 파일/상태 권위/회계기는 없다. 생성 중 crash의 미초기화 원문은 public status/step에서 계속 엄격히 실패·보존하며 자동 SQL/삭제로 없애지 않는다. commit 뒤 명시적 재개도 fresh status/CAS가 필요하다.

AST 대조에서 operator는 한 literal 외 전체가 같고 journal은 lock 획득 블록 외 전체가 같다. `_open_database`의 기존 SQL/PRAGMA/transaction·DELETE/CAS/Unknown/cleanup 메서드는 바꾸지 않았다. 최초 publication·busy writer·실패/재시작·원문 보존 시험도 유지했다. 기존 shared-read TEST의 불필요한 mutable 거절 기대만 제거하고 새 mutable/read-only 재열기 무변경2사례로 계약을 검증했다.

## 실제 시험·기존 설치물의 수용 수준

- 재열기 재현2건의1통과/1실패→보정 뒤2통과. 최종 journal9수집/9실행/9통과다.
- 코드 안정화 후 관련 **13파일353수집/353실행/353통과·실패/오류/skip0·actual exit0**이다. 원래 두 writer의 intent 최대1회/다른 writer Unknown 계약과 rollout의 현재 권한/Secret/CAS/응답 유실/네 대상 검증을 포함한다. 신규12건·journal9·operator10은353에 포함되며 더하지 않는다.
- ruff/format/mypy2 source/전체 collection4명령 exit0. source1714·**682파일21544는 수집만·최신 전수 통과0**이다. 기존21532개를 source-proven11개 display 규칙으로 대조해 모두 유지했고 operator10+재열기2만 추가됐다. 이전 소스의21525/관련148/중단351을 최신 전수에 가산하지 않는다.
- source는 production2/TEST2만 바뀌고 이전1714개 중 나머지1710개·SQL001..062/uv.lock·원본11/보존45는 같다. 모든 시험은 새 `/tmp` SQLite/Unix socket·fake runner다. 실제 클러스터·DB35·GPU·자격·중앙 원장/예약/Credit 변경0이다.

operator-only 단계에서는 [앞서 준비한 LOCAL732](fixed-journal-offline-inputs.md)의 payload가 같았지만, **추가 journal 보정 뒤에는 package payload1파일이 달라졌다.** 이전 LOCAL732 이미지/캡슐은 역사로 보존하며 최신 소스용으로 재사용/승격할 수 없다. native Go38은 같아도 whole payload에 포함되므로 새 wheel/ELF6/캡슐2/CPU 이미지가 필요하다. 과거 성공한 import39/CLI27 smoke를 최신 payload의 수용으로 표시하지 않는다. 기존 tag를 덮어쓰지 않고 새 immutable LOCAL variant로 준비해야 한다.

## 다음 개발·시험

원래 main f6f698f/57080은 실제 exit1·21525실행/21524통과/실패1로 끝났고 [전체 독립 감사](original-full-closure-v0733.md)를 완료했다. 이 결과를 최신353통과로 대체하지 않는다. 원래 reader 고정 조건이 해소됐으므로 검토된 변경을 통합하고 고정 최신 소스682/21544 전체 회귀와 같은 소스의 새 공식 설치물 준비를 진행한다. 감사 당시까지 main/source는 바꾸지 않았다.

이어 P1-O3/R2의 원래 사용자 source/S1·독립 allocation/end/fence/전체 대상/host FD-VMA·같은 실제 사용자GPU/LWS·기존 중앙 비영 usage/release/원장/Credit/지원 다중노드가 필요하다. 동일 설치P2 공식 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격/중지·정산·재시작 복구→고정P3 장애/upgrade/민감 backup·restore/source revoke/RPO·RTO/runbook/RC로 이어간다. oldGap/Unknown180/source196 소급 증명·예산 우회·임의 SQL 해제0·첫 배포판 미완료를 유지한다.
