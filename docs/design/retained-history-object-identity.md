# 동일 Raw 재호출의 원래 해석 객체 보존

2026-10-24 · 개발 v0.829 / schema064 · 기준 `ba6c78a023c37fae5e322d3ab2baf1ef810ac88b`.
[검증](../evidence/retained-history-object-identity-2026-10-24.json) · [현재 상태](status.md).

## 공급 후속 수용 — 2026-10-24

[공식 offline·실제 Spark 비활성 설치](history-retry-offline-inactive-acceptance.md)에서 최신 b310209f/897을 새 prefix에 공급했다. 아래 미공급·다음 공급 문장은 이 문서 작성 시점의 이력이다. 다른wheel6/native6은 동일해 중앙 CAS/62 재장착0이며 관련495 통과·설치 후 전체SHA/정리 후 inode 일치를 확인했다. 실제 원래 source/S1·독립 backing/end/fence·비영GPU 정산/다중노드와 동일P2/P3는 여전히 미완료다.

## 확인한 결함과 범위

P1-O3/R2의 실제 사용자/source 실행창을 연결하기 전에, 이미 COMMIT한 Raw의 응답 유실·
재호출 경로에서 해석 객체 혼합을 확인했다. `OriginalRMHistoryCapture.retain()`은 같은 Raw를
매번 새로 해석하면서 이미 발행한 `last_user_task_view`는 첫 해석 그대로 유지했다.
따라서 사용자 뷰는 첫 VMA/context/resource 그래프를, `last_vma_custody` 등은 둘째 그래프를
가리킬 수 있었다. 원문 bytes가 같다는 사실만으로 같은 원래 해석 객체가 되는 것은 아니다.

직접/설치 actor의 기본 history에서도 같은 `last_diagnostic` 객체 교체를 신규 두 사례의
실제 로컬 S1 경로로 재현했다. 이는 실제 GPU 오류 재현이 아니다. 이전
[자식 S1 시험](mapping-context-child-s1-delivery.md)은 동일 Raw·사용자 뷰 재사용까지 확인했지만
재호출 뒤 capture의 typed 그래프와의 identity까지 확인하지 않았다는 공백을 구분한다.

## 구현과 유지하는 경계

[기존 history 모듈](../../packages/agent/src/gpu_platform_agent/runtime_rm_history_capture.py) 한 곳만
보정했다. 첫 Raw COMMIT→전체 decode→원래 holder/current 검사가 모두 성공한 뒤,
같은 capture 객체 안에 Raw digest와 모든 기존 `last_*` 참조를 함께 기억한다.
이것은 이미 존재하던 해석 객체들의 관계를 보존하는 비영속 pin이며 새 source/상태 권위·
원장·회계기·recovery cache가 아니다. 새 wire·journal kind·SQL·profile·hook·map은 없다.

재호출도 먼저 원래 상속 journal의 권한·현재 scope·Raw 메타데이터·Gap/owner-loss 검사를
통과해야 한다. 같은 scope와 Raw digest·원래 참조 identity를 확인하고 current를 다시 검사한
뒤 같은 원문을 돌려준다. 원문이나 뷰가 바뀌면 거절하고 기존 Gap/소유 정리 경로를 사용한다.
다른 decode의 동등한 객체로 교체하거나 결과를 조용히 재해석해 고치지 않는다.

부분 decode·Raw COMMIT 응답 유실로 해석이 아직 끝나지 않은 경우에는 pin이 없다.
원래 허용된 같은 원문 복구만 수행하며 센서를 다시 읽거나 seal/arm하지 않는다.
새 process/fork가 pin을 채택할 수 없고, 현재 권한도 cache하지 않는다. Start는 기존 live
holder/window 재검사를 그대로 사용한다. 이미 확정한 뷰의 종료 후 재사용과, 종료 뒤 처음
사용자 뷰를 만드는 것은 다르다. 후자의 live-holder 조건은 이번에 완화하지 않았다.

거절된 알려진 Raw 읽기를 무조건 즉시 close로 바꾸지도 않는다. 기존 상속 계층의 불확실한
COMMIT 처리는 유지하며 명시적인 Owned cleanup을 시험한다. timeout/부재/Pod 종료를
물리 반환·future-launch fence·Unknown 해제로 해석하지 않는다. 모든 physical/accounting
flag와 기존 중앙 usage/release·원장·Credit 경로는 그대로다.

## 실패 기록과 최종 로컬 검증

- 최초 sandbox 실행은 2수집/실제 call0/setup 오류2였다. 제품 결함의 red로 세지 않는다.
- 같은 소스의 허용된 로컬 실행은 2수집/2실행/2실패로 객체 교체를 재현했다.
- 중간 후보는 85수집 중 call11(8통과/3실패)에서 명시적으로 중단했다. 정적 검사의
  Optional unpack 오류 보강이 이유였으며 timeout/관측 만료를 종료로 간주하지 않았다.
  세 실패는 None인 기본 resource 뷰를 동등한 deepcopy로 요구한 TEST 가정2개와,
  거절 읽기에 기존 불확실성 처리와 다른 즉시 close를 요구한 TEST 가정1개다.
  제품 guard를 낮추지 않고 TEST를 보정했다. SIGINT의 pytest exit2와 teardown stash
  KeyError에 따른 driver exit1도 보존했으며 이 후보를 최종 수에 합산하지 않는다.

안정된 4,219파일 SHA에서 관련 5개 전체 파일의 85개 ID를 새로 수집했다. 원래 collection
순번 mod4의 22/21/21/21개가 중복 없이 전부를 덮는 네 실행으로 검증했다.
**85수집 / 85실행 / 85통과, 신규16개, 255phase, 원래 worker4개·coordinator exit0**이다.
단일 명령85나 전체 프로젝트 회귀로 표시하지 않는다. 각 JUnit 시간은
799.930/780.327/733.355/776.617초이며 합을 실제 경과 시간으로 표시하지 않는다.
경고는 각2/3/2/3개로, 기존 Starlette 경고와 의도한 fork 거절 시험의 경고를 포함한다.

신규 시험은 원래 그래프 유지·두 번째 decoder 호출 금지·동시 재호출·다른 객체/원문 거절·
새 current 검사·부분 실패 pin 부재·fork 재채택 거절이다. 기존 자식/손자 S1 시험에는
종료 후 재호출 뒤에도 같은 VMA/context/resource 그래프를 가리키는 검사를 보강했다.
기존 Create/Start/cut·holder 상실/잘못된 부모·Raw COMMIT 유실·로컬 API ACK 유실/
keyless outbox·archive 재조립·비영 Credit/예약/원장 불변과 stale CAS/정리를 함께 회귀했다.
kernel/OCI/driver 양성은 TEST이며 keyless reopen은 같은 process다. 실제 클러스터 수용이 아니다.

새 /tmp PostgreSQL session fixture2개는 정상 teardown·잔여0이다. 실행 전후와 분할 사이
소스 SHA는 같고 Ruff/check·format3파일·mypy 제품1모듈·diff의 정적4명령도 통과했다.
초기 warning 집계의 part2/4 각2→3 정정은 원래 stdout과 별도 감사에 결속했다.
원래 감사는 덮어쓰지 않았고 시험 재실행/통과 수 추가도 없다.

최종 감사 `/tmp/gp-retained-graph.seK6IVpS/audit-reviewed.json` SHA256
`cc7a4b1c4f3e417056f3218a855b8fe80985048a3171f9b82725741d2948a38a`/133참조는
원래 collection/phase/JUnit/PID/birth/terminal·소스·초기 실패/중단과 정적 결과를 결속한다.
보존35DB·실제 source365 키/원문·DB149 조회/변경0, Unknown/Credit/slot 쓰기0이다.
SQL001..064/uv.lock/원본11/동결45·역사 signed Raw/Gap은 보존한다.

## 공급 상태와 다음 개발·시험

개발 payload는 897파일 중 history 모듈 하나만 기존 공급물과 다르며 canonical SHA256은
`b310209f1cbcc31105401cfbfa53e6a288eb1064af1b4fe42047df5ea79a0845`다.
이번 wheel/image/host 설치·중앙 CAS·실제 BPF/GPU/source 활성화는 0이다.
직전 [실제 unarmed62 수용](context-unarmed62-actual.md)은 그때의 설치897/209b6e2e 증거이며
이 보정이 설치됐다는 뜻이 아니다. capture/bytecode·중앙 parser/wire는 바뀌지 않았다.

다음 P1-O3/R2는 보정 history의 **실행측 공식 공급물/설치 호환성을 영향에 맞게 수용**하는
일이다. 중앙 parser/wire가 같다는 이유와 배포 결속을 대조해 불필요한 중앙 CAS·완료62
재장착을 자동으로 반복하지 않는다. 이어 같은 실제 사용자/source/epoch/holder의
S1/Raw/archive/headACK/유실·재전송·재시작/current와 적격 독립 backing/GSP/end/fence를
검증해야 한다. 단회 unarmed 승인을 arm/표본/source 활성화 승인으로 확대하지 않는다.
기존 중앙 비영GPU 정산/다중노드→동일P2 공식 사용자 여정→P3 무결성/공동복구/RPO-RTO/
동시·in-flight/최종 전체 회귀/RC는 계속 필수이며 **첫 배포판은 미완료**다.
