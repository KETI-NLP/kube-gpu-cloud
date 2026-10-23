# Joint VMA 순수 해석의 현재성 경계와 반복 비용 보정

후속 현재: [main 통합514 수용·다음 실제 P1](joint-vma-main-integration.md). 원래495 감사/커밋 후 병합했고 기존 신규15개와 scope17개를 포함한514개를 통합 source에서 통과했다. 아래 미병합/다음 원래회귀 지시는 그 시점 이력이다. 실제 GPU/공급/P2/P3는 별도 미완료다.

2026-10-24 · 기준 7fdad77d / v0.829 / schema064.
[검증](../evidence/joint-vma-pure-decode-scope-2026-10-24.json).

## 계약·구현

원래 Raw의 내구 COMMIT 이후 `decode_joint` 안에서만 수행하는 순수 원문 해석을 보정했다.
실제 `current()==scope`를 진입과 모든 해석이 끝난 반환 직전에 새로 검사한다. 중간 callback은
같은 PID/스레드와 활성 함수 프레임에서 namespace만 비교하고, 성공·parse 실패·후검사 상실
모두 finally에서 만료된다. 권한 제공자가 아니며 외부 IO/native/effect/발행에 전달하지 않는다.
권한·서명·journal 상태를 호출 간 cache하지 않는다. 기존35frame decoder·native/source/Raw/
user holder 검사·COMMIT 순서·원래 객체/불확실성·모든 물리/정산 false를 유지한다.

## 실제 로컬 검증

같은4147파일 SHA의 두 원래 실행에서7전체파일 **149수집/149실행/149통과**다.
candidate16/session55720은6파일145/435phase/JUnit247.435초, S1/session86308은
1파일4/12phase/JUnit446.028초이며 각각 exit0/경고2다. 신규17개는 전후 철회·scope 변경·
예외·프레임 만료·PID/다른 thread·다음 호출 재검사·새 프로세스에 권한/namespace 미승계를
검증한다. 기존 journal 시험은 매번 완전 replay·손상 거절·재개방을 확인한다. S1은 직접/설치
TEST actor의 원래 COMMIT 선행·holder 상실 시 Raw 보존을 확인한다. Ruff/format2·mypy1·
diff 통과. 과거463·사전 profile 통과는 합산하지 않았다.

같은 첫 S1 사례의 동기 cProfile에서 call211.108→122.600초, `_dispatch_scope`68→6회,
전체 함수 호출67,829,377→48,753,339였다. 두 전체 source 차이는 이 decoder와 신규 TEST뿐이다.
단일 로컬 계측 사례이며 일반 제품 성능이나 실제 pilot 지연 증거가 아니다. 최초 비동기 stack
진단은1수집/call완료0/통과0·SIGSEGV(-11)/shell245로 종료됐다. 원인은 미확정이며 제품/GPU
탓으로 단정하지 않고 해당 계측을 반복하지 않았다. 후속 동기 계측은 통과했으며 실패는 별도 보존한다.

감사 `/tmp/gp-s1-after.04ffHyfJ/audit-result.json` SHA
`8abce7c1b5c3689f98d821ea2cc05fc1c9d40ca88ca80bab640beb70fc6b3d8e`가
46참조의 원래 terminal/phase/JUnit/source/profile·실패 이력을 결속한다. 실제 cluster/GPU/
host/BPF/PG 변경0이며 S1 합성 SQLite는 별개다. 보존35DB·SQL001..064·lock·원본11/동결45·
역사 Raw/Gap·source365·Unknown/Credit/slot 보존·전체 프로젝트 시험0이다.

## 다음 개발·시험

main 원래495 종료/감사/불확실성 보정 커밋 뒤 joint/ABI/이 보정을 합치고 기존15개 신규 시험을
보존한 combined source를 검증한다. 후보 커밋/clean은 main 병합/clean이 아니다.
[joint 계약·실제 ABI](original-vma-joint-s1.md)는 유지하며 실제 효과 전 현재 환경/권한/UID/boot·
정확 새 산출물과 node-global4지점 영향을 대조한다. P1-O3/R2 적격 독립 backing/allocation/
위임/pool/deferred/GSP/end/fence·같은 실제 source/S1/Raw/archive/headACK/재전송/재시작/
current·비영 중앙 GPU 정산/다중노드, 동일 설치P2와P3 복구/RPO-RTO/전체 회귀/RC는 남는다.
부분 관측/quiet/timeout/새 프로젝트/Unknown SQL로 이를 우회하지 않는다. 첫 배포판 미완료다.
