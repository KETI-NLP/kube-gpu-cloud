# 동일 Unknown의 기존 복구 계약과 실제 자료 부재·물리 예약 차단

2026-11-01 · 기반 `78ee3058` · v0.829 후속 / schema066.
[검증](../evidence/operating-r2-recovery-closure-2026-11-01.json).

## 직전 다음 작업 대조

직전 증분은 SSAR 전송 비용 개선·실제 A/B·관련357·커밋의 진전이었다.
이번에는 당시 제시한 정식 복구 구현 필요 여부를 현재 코드와 실제 자료로 검증했다.
기존 LWS의 적격 정산/복구 경로는 이미 구현돼 있으므로 중복 API/회계기를 추가하지 않았다.
실제 원래 자료가 없을 때 이를 우회할 구현은 현재 목표의 안전 조건과 맞지 않는다.

## 기존 계약과 적용 범위

- batch `RecoveryService`는 `require_batch`를 요구한다. 사용자 LWS에는 CoordinatorMismatch다.
- `Investigations.change`의 개설/검토는 감사·멱등 이력을 기록하지만 예약을 해제하지 않는다.
- LWS `ServingMeteringService`의 report→challenge→독립 attest→decide는 현재 원래 사용량,
  source/권한·전체 Pod 그래프·원래 allocation과 독립 반환 후보를 검증한다.
- 승인 후 기존 `u.accounting.record`→Credit sync→quota release→Credit release→
  workload/조사·settlement/감사를 같은 transaction에서 처리한다. 별도 회계 경로가 아니다.
- 운영 반환 profile은 NewAdmission에서 수용한 원래 pin과 그 prefix를 확장한 원래 raw/반환 이력이 필요하다.
  현재 `Owned` 단계에 사후 pin을 넣거나 새 서명자로 과거를 대신할 수 없다.
- `Unissued` 취소 해제와 logical UID 복구는 별도 조건이다. 이미 LWS UID와 Done 명령이 있는
  이번 ApiAbsent 실행을 미발행 건으로 바꾸지 않는다. UID 복구도 물리 반환/회계 해제가 아니다.

## 실제 재검증

같은 API 역할 `gp_api`의 verify-full TLS·`SET TRANSACTION READ ONLY`에서
group `a910529b-8f6e-45d2-9236-fde6222006e5`와 다음 여섯 종류의 개수만 조회했다.
운영 pin/운영 return·allocation authority snapshot/release authority fact·serving usage report/
settlement가 모두0이었다. Create/Delete는 Done이고 group은 ApiAbsent다.

원래92개 보관 파일의 SHA가 동일했다. 기존 close 기록2개는 exit0이지만 GPU 반환/정산 false다.
두 노드의 기존 helper/설치 prefix에서 기존 source4를 그대로 열어 current 등록과 원문을 확인했다.
source별 session/retained/ACK0·새 source40파일씩/옛 source 파일 SHA 동일이었다.
키/token은 노드 밖으로 내보내지 않았고 source/epoch/session을 생성하거나 flush하지 않았다.
기존 파일에는 재전송할 원래 원문도 없었다. 원문 부재는 GPU 사용0/반환의 증명이 아니다.

공식 GET4/4는 Unknown6/예약 활성·보류180 microcredits/청구0·각 quota GPU2를 확인했다.
공유 physical bucket은 tenant null·GPU cap2/reserved2다. `Policy.scopes`는 이 bucket을
tenant와 무관하게 공유하고, `reserve`는 현재 예약+요청이 cap을 넘으면 허용하지 않는다.
따라서 다른 팀/프로젝트 선택만으로도 재개할 수 없으며, 먼저 했던 그 질문을 철회했다.
같은 GPU를 새 physical ID/DB/namespace/tenant로 바꿔 용량이 생긴 것처럼 취급하지 않는다.

노드/계정/권한은 정상이며 이번 영속 cluster 객체/host/GPU/DB/RBAC/예약/Credit 변경0이다.
더 높은 kubeconfig나 노드 재기동을 요구한 것이 아니다.

## 관련 검증과 보존

고정4743SHA의 관련6전체파일 **110수집/110실행/110통과**·신규0이다.
기존 원래 pin 경쟁·응답 유실·철회/누락·독립 검토·원자 회계·감사 rollback·동시 replay·재시작,
두 원래 CPU owner→실제 로컬 HTTP/PG pin/raw/review/비영 원장·Credit/claim 결합을 검증했다.
GPU/커널·cluster 양성은 TEST다. 이 로컬 결과를 실제 GPU 정산으로 바꾸지 않는다.
실패/오류/skip/중복/잔존 임시PG0·현재 전체 수집/전수0·이전357/33,847 합산0이다.
제품/공개 script/TEST 변경0이므로 새로운 Ruff/mypy 통과를 주장하지 않는다.
문서/JSON/링크·비밀·고정 소스/계약·원문/보존 SHA를 검증했다.
audit20/직전26참조·중앙933/3ab·node933/ceaac·SQL001..066/uv.lock·원본11/동결45·
보존35DB 미기동/미이관을 유지한다.

## 차단 판정과 다음 조건

같은 실제 차단은6114a681의 원래 근거 확인→78ee3058의 실제 GET/Unknown 보호→이번 직접
원문/source/공유 physical quota 재검증의 세 연속 goal turn에 걸쳐 지속됐다.
독립적으로 가능한 기존 로컬 복구·실패/경쟁/재시작 경로는 확인했다.
현재 자료에서 더 구현해 실제 이력을 만들어내거나 강제로 해제할 수는 없다.
다른 P2/P3의 실제 in-flight 수용도 이 실제 실행을 건너뛴 성공으로 기록하지 않는다.

실제 재개에는 원래 적격 독립 이력이 외부에 실제 존재하는 경우 그 자료를 검증하거나,
기존 보류의 물리 자원과 실제로 독립된 GPU 수용 대상 및 정상 quota/Credit/현재 권한이 필요하다.
단순 새 팀/테스트 tenant·DB 초기화·같은 GPU 별칭·임의 quota 증액·timeout/SQL 환불은 허용하지 않는다.
독립 대상의 구체적 정보와 허용 범위가 없으므로 자동 생성/전환을 하지 않는다.
모든 과거 Unknown의 강제 해제가 완료 조건은 아니지만 같은 물리 자원을 중복 예약하지도 않는다.

이후 P1 실제 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/재시작·독립 권위/
기존 비영 원자 정산/claim·다중노드→동일P2 API/CLI/worker→P3 장애/복구/RPO·RTO/runbook/
고정RC전수의 전체 목표는 그대로다. 첫 배포판 미완료다.
