# 사용자 VMA view의 원래 불확실성 보존

후속 현재: [joint 후보의 main 통합·관련514 통과](joint-vma-main-integration.md). 이 보정0707f77d와 원래 신규15개를 보존한 통합 source를 검증했다. 아래 후보 병합 대기는 시점 이력이며 실제 GPU/P2/P3 완료를 뜻하지 않는다.

2026-10-24 · 기준 ab27618c / v0.829 / schema064.
[검증](../evidence/vma-user-uncertainty-preservation-2026-10-24.json).

`VMAUserView`가 관측행만 담아 mmap 누락·callback 미완료 등 원래 불확실성을 전달하지 않던
누락을 보정했다. `vma_mmap_unresolved`/`vma_callback_unresolved`에는 원래 decoder의 두
tuple을 그대로 보존한다. 선택 Root가0이거나 관측행이 없어도 필터/재생성/합류하지 않는다.
두 ordinal/clock은 독립이며 complete/physical/accounting 권위는 false다. 중앙 usage/release·
원장/Credit·현재권한/CAS·Raw COMMIT/holder 상실/Gap/소유 정리 경계는 유지한다.

보정 전11실패를 재현했고 같은4132파일 source를 보존한 원래session47095의12전체파일
**495수집/495실행/495통과**·신규15·1485phase·pytest/driver exit0·JUnit15153.085초다.
새 시험은 빈 cut/선택 Root4·누락/실패/대기·동시 reader·새 프로세스·원래 직접/설치 S1의
pending/holder 상실 후 Raw 보존을 다룬다. Ruff/format3·mypy1·diff 통과다. 전체 프로젝트
시험0·PG0·S1합성 SQLite는 사용했다. 직전406/475는 재실행/합산하지 않았다.

별도 실제 GET-only28명령은 공개 ABI 사전조건일 뿐 source/S1·GPU 반환/정산 수용이 아니다.
감사 `/tmp/gvu.eGvGJLqI/audit-result.json` SHA
`4dab27523c12f7dbf2867c0cf487453bb3aa46bd605070f3d185307cbf20c7ef`가29참조의
실패 재현·원래 terminal/JUnit/모든 phase/source와 실제 사전조건을 결속한다.
실제 설치/GPU/DB/source 변경0·보존35DB/SQL001..064/lock/원본11/동결45·source365·
역사 Raw/Gap·Unknown/Credit/slot 보존이다.

다음은 같은 Git 후보의 joint VMA/S1·실제 ABI·순수 해석 보정을 병합하고 기존15개 시험을
유지한 combined source를 검증하는 것이다. 실제 P1-O3/R2 적격 독립 backing/allocation/
위임/pool/deferred/GSP/end/fence·정확 공급/현재성/영향 대조·같은 실제 source/S1/Raw/
archive/headACK/재전송/재시작/current·비영 GPU 중앙 정산/다중노드→동일 설치P2→P3 복구/
RPO-RTO/최종 전체 회귀/RC는 남는다. 부분 관측/quiet/timeout/Unknown 우회0·첫 배포판 미완료다.
