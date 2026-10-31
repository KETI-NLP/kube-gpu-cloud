# 최신 설치본 운영 정산 통합 검증과 현재 pilot 재입장 차단

2026-10-31 · 기준 `2a42a779` / v0.829 후속 / schema066.
[검증](../evidence/operating-pair-installed-readiness-2026-10-31.json) ·
[직전 실제 LWS 결과](operating-observer-independent-advance.md) ·
[승인한 운영 반환 계약](first-release-operating-contract.md).

## 실제 현재 상태 — 권한이 아니라 보호 예산과 원문 공백

직전은 실제 LWS/member 생성·주소 검사 보완·정상 중지·커밋까지 진행한 진전이다.
현재 cluster/subject·node/helper/boot·pilot·quota/정책·자기4UID 부재와 원래 부분 source 키
보존을 재확인했다. 새 실제 예약/실행이나 반복 설치는 하지 않았다.

설치된 공식 CLI로 원래 project와 **명시적 기존 pool**을 조회했다.
중앙 physical/team/project/principal/tenant/pool **6개 quota bucket 모두 gpu_cap=2,
reserved_gpu=2**다. 이는 논리 예약 수치이며 GPU가 물리적으로 사용 중이라는 증명이 아니다.
자기 Credit balance는 held180·exposure_blocked=true다.
배포 a3c6ce13/rev6 ExecutionUnknown·Group91ab869c/ApiAbsent·예약 active,
reservation_released=false·release_verified=false·hold Unknown/초기180/정산0·source0/
latest_report=null을 다시 확인했다. system 보조 quota used0과 혼동하지 않는다.

`CreditExecution.uncertain(tenant)`는 tenant 전체의 미해제 Unknown/만료 hold 또는 이전 부채를
검사하고 `prepare()`는 `CreditExposureUncertain`으로 거절한다. project 범위로 완화하거나
예산을 올려 우회하지 않았다. 현재2GPU 요청은 quota에서도 들어가지 않는다.
새 Draft/입장 POST를 만들어 이 거절을 반복 시험하지 않았다. 실제 읽기와 현재 구현의 대조다.
최초 quota 조회는 기본 pool을 생략해 UnsupportedPool이었다. 명시적 원래 pool로 보정한
GET5회는 모두 성공·임시 tmpfs 자격 제거를 확인했다. 추가 RBAC가 필요한 오류가 아니었다.

양 노드의 **동일 원래 S1**을 현재 helper/boot에서 readonly로 재확인했다.
원래 header/head 유지·operations0이며 Pod mount 부재/빈 stage도 유지다.
v4 운영 반환 설정은 그대로다. 내부 backing/NVML ALL 연구를 새 출시 gate로 붙이지 않았다.
그러나 설정의 v4 선택과 실제 signed 운영 policy/allocation/종료·반환 원문은 다르다.
`RuntimeReleaseRawRecovery`는 이미 기록된 fact와 `gpu_allocation_close`를 요구한다.
원문 없는 이 실행을 새 source/관측/닫힌 FD/빈 S1로 소급 증명하지 않는다.
기존 원래 custody를 잃은 뒤 새 owner를 채택하거나 정산 이력을 합성하지 않았다.

현재 제약 아래 동일 pilot의 실제 재입장은 차단된다. 기존 Unknown/DB/원문을 보존한
**독립 신규 설치 수용을 이번 검증 기준으로 적용할지** 사용자에게 질문했다.
답변 전 새 project/tenant/설치·예약·source·GPU 실행은0이다. 이 변경을 이미 승인된 것으로
취급하거나 기존 Unknown의 물리 반환/환급으로 표시하지 않는다. 첫 배포판 목표는 유지한다.

## 독립적으로 완료한 최신 운영 정산 통합 시험

기존 두 원래 owner의 동일 signed S1→실제 로컬 HTTP/새 `/tmp` PostgreSQL→독립 심사·
기존 원자 정산·claim CAS 통합을 현재 소스와 기존933 별도 설치환경에서 검증했다.
Kubernetes/NRI/GPU/root/kernel/systemd/native claim의 양성은 **TEST fixture**다.
이를 현재 실제 Unknown의 적격 증거나 실제 GPU 수용으로 합산하지 않는다.

설치 Python에는 의도적으로 pytest가 없고 부모만 시험 의존성을 경로에 추가했다.
기존 자식의 `python -m pytest`는 그 경로를 받지 못해 실패했다.
TEST 자식에 부모의 **동일 실제 import 순서**를 전달하도록 보완했다.
개발 제품 root를 앞에 삽입하거나 기존 설치물을 변경하지 않았다.
부모/자식 각각5개 제품 package의 실제 파일 경로·SHA를 대조한다.
원래 환경을 변경하지 않는지와 잘못된 inherited PYTHONPATH에서도 같은 제품/pytest를
읽는지 CPU subprocess2사례를 추가했다. 기존 통합 및 actor 시험 본문/단언의 AST는 동일하다.
제품·중앙/회계·SQL·권한·source/증거 계약 변경0이다.

최종4전체파일은 `test_operating_pair_integration`, `test_serving_operating_settlement`,
`test_runtime_operating_review`, `test_operating_claim_release`다.
양 환경 각각 **56수집/실행/통과**, 실패/오류/skip0·같은4,671 SHA/JUnit 식별자다.
각 환경의 별도 pytest actor 자식 **6통과**는 부모56에 더하지 않는다.
정상·중앙 응답 유실/API 재시작·source 철회3사례의 같은 원래 두 S1와 canonical 중앙
pin/return을 보존했다. 정상/복구는 단일 승인·해당 hold 비영 정산·두 claim 반환,
철회는 승인0·해당 hold Unknown·claim 보존이며 원장 중복 변경이 없었다.
실제 pilot의 Unknown180이 이 TEST 정산으로 해제된 것은 아니다.

초기 진단은 **21수집/18실행·통과/fixture 오류3**, exit2였다.
pytest 부재를 확인한 자기 TEST 부모의 PID/start tick/UID1000/전체 명령/cwd/가짜
KUBECONFIG를 대조한 뒤 SIGINT·fixture 정리했다. 잔여 TMP PG0이며 실제 native/사용자
작업을 종료하지 않았다. 초기 결과는 최종56에 가산하지 않는다.
증거 export의 첫 시도도 pytest current symlink 별칭을 네 번째 사례로 세어 복사 전에
거절했다. 실제 non-symlink3개만 선택해 원본/단언을 바꾸지 않고 다시 검증했다.

전체 **33,739는 수집만/전체 실행·통과0**, 직전33,737 식별자 보존·신규 CPU2개다.
Ruff/format2·diff 통과이며 제품 type 변경0이라 새 제품 mypy는 실행하지 않았다.
새 PG는 모두 종료했다. 기존933/ceaac·SQL001..066·uv.lock·원본11/동결45·보존35DB 유지,
새 wheel/capsule/image build/import/host 설치·노드/driver/reset/reboot 변경0이다.

## 다음 개발·시험과 보존

실제 진행 기준의 사용자 답변이 먼저 필요하다. 전환이 승인되면 기존 pilot/Unknown/원문을
보존한 독립 신규 설치의 정확한 namespace/DB/역할·source/자격 목적지·기존 host 범위를
대조한 뒤 P1 실제 NRI/raw/headACK/current·유실/재전송/재시작·GPU/TLS·운영 종료/
독립 심사·기존 비영 정산/다중노드를 수용한다. 이전 원래 FD/부분 source/S1를 채택하지 않는다.
그 **같은 새 설치**에서 P2 공식 API/CLI/worker 여정 → P3 배포/장애/복구/RC·최종 고정 전수다.
승인 없는 기준 변경·Unknown/SQL/예산/새 project 우회·완료 준비 반복은 하지 않는다.
과거 모든 Unknown의 강제 해제를 배포 완료 조건으로 바꾸지도 않는다.
첫 배포판은 미완료·physical_backing_verified=false다.
