# 원문 유실 사고의 공식 접수와 자원 재수용 경계

2026-11-04 · 기반 `367142ed` · v0.829 후속 / schema067 유지.
[현재 적용성](current-recovery-applicability.md) · [운영 반환 계약](first-release-operating-contract.md) ·
[검증](../evidence/lost-evidence-incident-intake-2026-11-04.json).

후속 [장치 기준 고정·같은 사고 재계획](incident-device-scope.md)에서 현재 등록 쌍의
scope/device/epoch를 원래 target에 고정하고 처음 장치 baseline 보존·명시적 재계획을 구현했다.
아래 재계획 미구현/장치 후보 미확정은 이 최초 접수 증분 당시의 기록이다.
실제 차단/장치 재수용·운영 부담 회계와 P1/P2/P3 수용은 여전히 남아 있다.

## 채택한 정책과 현재 구현

사용자가 새 목표에서 원문 유실 사고의 공식 복구와 운영 측 사고 부담 정책을 명시적으로
채택했다. 기존 문서의 미승인 제안/이전 goal blocked는 역사 기록이다. 현재 목표는 active이며,
같은 정책을 재승인받는 단계는 없다. 전체 P1→동일 설치 P2→P3/RC 목표는 유지한다.

측정 근거를 잃은 사용량은 임의 사용자 청구로 만들지 않는다. 보류180 microcredits는
실제 사용량이나 손실 상한의 증거가 아니다. 과거 Unknown/Gap은 불변 보존하고 현재 자원
회수와 운영 부담 결정을 추가 이력으로 처리한다. 이번 구현은 그 결정에 필요한 **대상 고정·접수**다.
호스트 차단 생산자, 독립 심사, 운영 부담 posting·hold/quota 해제는 아직 구현/실제 적용하지 않았다.

새 schema/table/회계기를 만들지 않고 기존 `serving_group_events`의 불변 사건과
operations 멱등 기록·감사·현재 관리자/tenant/Credit/그룹/예약 잠금을 재사용한다.
API404나 관리자 요청을 반환 권위로 바꾸지 않는다. 기존 정상 정산·과거 Unknown 거절을 유지한다.

## 공식 API/CLI

| 작업 | API | CLI |
| --- | --- | --- |
| 현재 대상·기존 요청 조회 | GET `/api/v1/user-serving-deployments/{id}/incident` | `gpuctl serving incident ID` |
| 불변 사고 요청 접수 | POST 같은 경로, If-Match·Idempotency-Key | `gpuctl serving incident-request ID --plan-sha256 SHA --revision N --reason 사유 --key KEY` |

POST 입력은 `plan_sha256`, `policy=operator-borne-unmeasured-usage/v1`, `reason`뿐이다.
호출자가 종료/장치/fence 플래그나 반환 영수증을 넣을 수 없다. CLI도 같은 typed client/API를 사용한다.
관리자 권한은 GET/요청/replay 모두 현재 재검사하며 원래 사용자 철회는 관리자 정리 접수를 막지 않는다.

계획은 원래 tenant/project/deployment/group/workload/attempt/generation·LWS UID·
cluster/namespace/node rank·binding/context SHA, 정확한 예약·Credit 보류·연결 quota bucket,
Create/Delete 상태/lease, 접수 외 그룹 사건 head와 운영 pin/return·사용/정산 수를 해시로 고정한다.
다른 tenant의 보류나 공유 bucket 전체 사용량을 노출하지 않는다. 장치 UUID와 boot는
이 논리 바인딩으로 확정할 수 없으므로 `device_scope_resolved=false`다.

대상은 현재 `ExecutionUnknown`/UID known/`ApiAbsent`, 취소된 ReleaseUnknown 사용자 LWS,
Create/Delete Done·예약/hold 미해제다. 미발행 예약은 기존 취소 경로를 사용한다.
최종 반환 허가가 아니라 접수 적격성 검사다. 기존 적격 자료가 없다는 주장을 reason 하나로 증명하지 않는다.

대상이나 head가 바뀌면 오래된 plan을 거절한다. 같은 key는 원래 `AwaitingFencing` 요청을
재조회하고 다른 key의 중복 사건은 거절한다. 요청·멱등 기록·감사는 함께 커밋되며 감사 실패 시
모두 원복한다. 접수 사건 자체는 자기 계획을 무효화하지 않는다. GET의 `incident_current`는
**접수 대상 snapshot의 일치 여부**이며 실제 fence/장치/권한의 수용 판정이 아니다.
같은 요청의 replay도 역사 영수증이다. 변경된 대상의 재계획/후속 단계는 별도 명시적 이력이 필요하다.

모든 접수 결과의 execution/fencing/device-reaccepted/historical-usage/physical-return/
reservation-release/credit-release/settlement 권한은 false다. 운영 부담 금액이나
종료 시각을 만들어 기존 정상 사용량 정산으로 전달하지 않는다.

## 실제 개발 클러스터에서 확인한 범위

두 노드의 기존 UID/boot/helper와 원래 API UID, gateway replicas0/Pod0·원래 guard2개와
철회된 route RBAC10개를 GET-only로 확인했다. 기존 fail-closed admission policy는 GPU
resource와 scoped runtimeClass Pod의 서버 dry-run2건을 원래 guard 메시지로 거절했다.
실제 Pod 생성·이미지 pull·노드 설정/GPU 동작은 없다.

이는 **Kubernetes 새 실행 차단의 일부 근거**다. 기존 프로세스 종료, host 경로의 장치 접근,
기존 자격/컨트롤러의 모든 재실행 경로 차단이나 GPU 재수용을 증명하지 않는다.
동일 정책·UID의 읽기 확인만으로 그 범위를 넓히지 않는다.

새 공개 SELECT-only snapshot과 순수 plan 함수만 원래 API의 자기 Python 메모리에서 실행했다.
기존 gp_api verify-full TLS/REPEATABLE READ READ ONLY로 원래 R2의 계획 생성을 확인했다.
새 코드의 실제 설치/API 배포·사고 요청 접수·DB 쓰기·예약 해제는 없다. 자격/설정은 반출하지 않았다.
원래 GPU예약2·보류와 역사 자료는 유지한다.

## 이번 시험 결과

최종 관련5전체파일은 **87수집/87실행/87통과**·신규16·실패/오류/skip/중복0이며
별도 수집과 JUnit의 정확한 ID가 같다. pytest exit0·353.72초·기존 폐기 예정 API 경고2건이다.
새 `/tmp` PG만 사용했고 원래 fixture 종료와 보존35DB 비기동을 확인했다.
제품/TEST8파일 Ruff/format·제품7파일 mypy를 통과했다.

현재 전체는 지원 system Python에서 **35,068수집만/전수 실행·통과0**이다.
이전35,052 ID를 모두 보존하고 신규16이 이번 관련 시험에 포함됨을 대조했다.
변경 전 전체35,052통과와 예비12/부분2통과를 현재 결과에 더하지 않는다.
최초 sandbox의 PG socket 오류, fixture의 다른 Released hold 변경 거절,
miniforge Python의 pidfd_open 부재로 생긴 수집5오류는 원본을 보존했다.
fixture 대상만 같은 attempt로 한정하고 기존 system Python으로 전체 수집을 완료했다.
제품 pidfd 조건이나 `scripts/pilot_gateway_cpu.py`는 수정하지 않았다.

비공개 감사15참조 SHA는 `a8e68adc0263e17bc2480a1f0270e80b009bf7c4c73dd1eabe87b011ca5cd25f`다.
원래 자료를 `/tmp`에서 제거/이동하지 않았으며 새 조회/시험 증거는 backup 볼륨의 비공개
`.local/regression-evidence/incident-intake-20261104`에 보관한다. root/tmp 여유도 확인했다.

## 다음 필수 구현과 시험

1. 현재 장치 UUID·boot·원래 실행 범위와 호스트 재실행 경로를 확정한다. 현재 관측을
   과거 allocation으로 소급하지 않는다. 기존 제어로 가능한 종료·권한 회수 범위를 먼저 확인한다.
2. 같은 사고 요청에 실제 차단·긍정 종료·장치 소유권 재수용 증거를 연결하고 현재 독립 심사를 구현한다.
   기존 runtime 제어·운영 반환·journal을 재사용하며 단순 policy/Pod 부재만으로 승인하지 않는다.
3. 정상 정산과 구분하는 운영 부담 처리를 기존 중앙 원장/Credit/quota/감사 원자 경로에 연결한다.
   stale 요청의 명시적 재계획, 심사자 분리/철회·정상 정산 경쟁·호스트 효과 후 DB 실패·응답 유실·재시작을 시험한다.
4. 필요한 보정만 공급해 실제 사고를 종결한 뒤 같은 설치의 새 사용자 GPU 실행·비영 정산과
   지원 다중노드 학습/LWS 추론→P2 공식 사용자 여정→P3 복원/운영/RC를 수용한다.

기존 SQL001..067·uv.lock·원본11/동결 자료·과거 서명 원문은 보존한다.
보존35DB는 시작/migrate하지 않으며 로컬 DB 시험은 새 `/tmp` fixture뿐이다.
완료 공급/전수 반복이나 backing 연구를 새 gate로 추가하지 않는다.
