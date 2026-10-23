# 원래 사용자 process cut 이후 Root 관측 선별

2026-10-23 KST · 기준 `7208adf` · v0.829 후속 · schema064. [검증](../evidence/original-user-root-selection-2026-10-23.json).

P1-O3/R2-A의 직전 Root/task/file 계보를 기존 사용자 실행 범위에 연결했다. 새 관측기·hook·wire/profile·API·SQL·회계기·물리 gate를 만들지 않았다. 기존 pilot 보존/위험 분리 새 수용 방향 승인은 유지한다. **GB10 물리 반환 backend·실제 GPU 정산·첫 배포판 수용은 미완료**다.

## 구현 계약

[기존 사용자 선별기](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_tasks.py)의 `ROOT_FREE_MODE`만 `RootUserView(UserView)`를 반환한다. 다른 mode의 정확한 `UserView` 타입/필드는 그대로다. Root 모드는 원래 typed Root inventory를 반드시 받아야 하며, 누락·다른 mode에 공급·다른 decode의 계보를 거절한다. 바이트가 같아도 독립 decode/deepcopy는 이번 원래 lineage 객체를 대신하지 못한다. 새 process에서는 같은 Raw를 다시 해석한 **자기 원래 그래프끼리** 연결할 수 있다.

원래 Root 목록의 완전성·invocation 유일성·원래 context의 source/stored private generation·호출 task/start 결속을 선별 전에 검사한다. cut 이전 Root도 검사를 피할 수 없다. 같은 원래 native invocation과 기존 cut 이후 호출/task 선별 결과의 교집합만 사용자 뷰에 넣는다. 원래 `RootObservation` 객체와 unresolved/퇴역 미관측 상태를 그대로 공유하며 새 Root 사실이나 서명을 만들지 않는다.

Root 호출 task의 관측된 wake-initiator 계보를 사용한다. 같은 PID/TGID·숫자 Root handle·사용자 task가 만든 source file·stored OS-info의 birth task만으로 helper Root를 사용자 호출로 채택하지 않는다. 이 관측 계보는 전체 Unix 부모/FD 상속·위임·소유권 증명이 아니다. 빈 선별 결과는 관측 범위에 해당 호출이 없다는 뜻이지, live client/자원 부재나 GPU 반환이 아니다. 기존 native Free/private cleanup/firmware 응답의 서로 다른 의미와 clock domain을 합치지 않는다. physical/accounting/complete FD-VMA/delegation 권위는 false로 유지한다.

## 기존 S1/current·실패·재시작 경로

[기존 history retain](../../packages/agent/src/gpu_platform_agent/runtime_rm_history_capture.py)은 Raw COMMIT 뒤 해석한 `last_root_free`를 기존 원래 pidfd/holder/process cut 재검사 **사이에서만** 선별기에 전달한다. 선별 뒤 현재 holder/cut 확인까지 성공해야 처음 사용자 뷰를 저장한다. 도중 원래 프로세스가 상실되면 새 뷰를 남기지 않고 이미 COMMIT된 Raw·Gap·정리 이력을 보존한다. cut 없는 기존 진단 이력에는 새 사용자 범위를 소급 부여하지 않는다.

기존에 확정한 같은 Raw/사용자 뷰는 프로세스 종료 뒤 재전송할 수 있다. 이는 알려진 원문의 재사용이지, 새 현재성·실행 재개·fence·해제 권위가 아니다. holder/cut/boundary가 잘못된 새 Start는 원래 경로에서 거절한다. archive/head/ACK·CAS·멱등성·불확실 COMMIT·철회·현재 권한·Credit/예약 보존은 기존 경로를 재사용한다. 중앙 usage/release/원장 경로 변경·중복 회계기0이다.

## 실제 실행한 시험과 증거 수준

고정 source4042에서 관련 **209수집/209실행/209통과**(신규35/기존174), 627phase, JUnit1179.537초, 실패/오류/skip0, 경고3(기존 Starlette2/멀티스레드 fork1)이다. 원래 pytest/driver exit0·소스 전후 동일·새 /tmp PostgreSQL fixture teardown 성공/pidfile0이다. **전체 프로젝트 수집/실행0**이며 초기 후보73통과는 별도 보존/합산0이다.

정확한 범위는8개 전체 TEST 파일과 별도1파일의 기존 parametrized 함수1개(2case), 총9파일이다.

- 신규 `test_user_root_selection.py`25: cut/관측 task·helper/같은 PID·source birth·독립 decode/deepcopy/epoch·누락/중복/변조·legacy 형식·4동시 독자·새 process 재해석.
- 신규 `test_user_root_window.py`10: 두 설치 모드의 after-cut 양성·종료 뒤 알려진 뷰/Raw 재사용·선별 직후 holder 상실 시 Raw/Gap 보존/새 뷰 없음·잘못된 holder/cut/boundary의 새 Start 거절.
- 기존 전체6파일: derived/user cut 계약, import 수명, task lineage, Root S1·로컬 API/mTLS/archive 전송. cut 이전 Root의 사용자 뷰 제외와 원래 Raw/ACK 보존도 대조한다.
- 기존 별도 함수: `test_runtime_user_task_window.py::test_original_callback_cut_before_Start_and_only_post_cut_user_calls`의 두 설치 모드.

kernel/GPU/OCI/source 입력은 **합성**이다. after-cut 양성 S1은 TEST adapter의 원래 boundary를 합성 Create 전 counter0으로 만들며, 기존 COMMIT/cut이나 생산 gate를 편집하지 않는다. 실제 실행은 로컬 S1/holder·DB/API/mTLS/archive·동시 독자/새 decoder process다. 실제 pilot/클러스터·GPU 실행/새 hook·host/RBAC/DB/Unknown/원문 반출0, wheel/image/설치/rollout0이다. 이전 DB149/Unknown180을 이번에 재조회한 것으로 표시하지 않는다.

감사 `/tmp/gp-user-roots-final.QA2m1Nql/audit-result.json` SHA `76f0df22dca7a2eaea4eb8e23a32f6904ac356878f50bb18c176599374dd56d0`에 raw1185/초기 후보5 참조가 있다. 직전1689/도구161 해시를 재검증했다. SQL001..064·uv.lock·원본11/동결 자료·이전 signed Raw/Gap·보존35DB는 변경/접촉하지 않는다. Ruff/format6파일·mypy2모듈·문서/원본11hash/요구268행 검사를 함께 수행한다.

## 다음 개발·시험 및 배포 종료 조건

**다음 P1-O3/R2-A:** 선별한 원래 Root/client generation과 같은 Raw의 cut 이후 allocation/reference를 기존 `rm_allocation_inventory.BackingObligation`에 연결한다. 원래 generation/alias interval을 재사용하고, pre-existing/다른 task·외부 import·공유/export alias를 선별 과정에서 지워 소유권/해제로 오인하지 않는다. descriptor 누락·실패 호출·Root handle/PID 재사용·다른 capture·중복/순서 역전·원래 holder 상실·새 process 재해석을 시험한다. 이는 backing 의무 연결이지 새로운 allocation authority가 아니다.

이후 실제 backing identity/전체 FD-VMA·GSP completion·독립 end/fence와 승인된 수용 대상의 물리/제어/예산 분리를 닫아야 한다. 전향적 원래 source/S1/current·내구 Raw/archive/headACK→동일 실제 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC 순서다. 미지원 hook/ALL/완료 서비스 중지 재시도·방향 재승인·새 namespace/tenant/SQL로 Unknown 우회는 하지 않는다. 독립 물리 증거 없이 RM-only gate를 켜지 않는다.
