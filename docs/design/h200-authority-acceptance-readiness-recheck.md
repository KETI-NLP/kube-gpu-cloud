# v0.187 H200 authority 수용 준비상태 재검증

2026-09-27 KST. [현재 상태](status.md),
[검증 기록](../evidence/h200-authority-acceptance-readiness-recheck-2026-09-27.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적

v0.186 뒤의 다음 단계는 새 wrapper나 회계 경로가 아니라 실제 P1-O3/P1-V1 수용이다. 이 재검증은
현재 H200 context가 그 실행에 필요한 전용 namespace·node 신원·host/source 권한을 새로 얻었는지
Kubernetes API의 읽기와 SelfSubjectReview/AccessReview만으로 확인했다. admission dry-run, 객체 생성·삭제,
host 변경, managed DB 접속, source 등록, GPU 실행, 중앙 회계 write는 수행하지 않았다.

## 2026-09-27 현재 관측

- API server는 v1.33.4로 응답했고 context와 namespace UID는 v0.185 때와 같다.
- 현재 주체는 별도 pilot 운영자가 아니라 해당 workspace의 `default` ServiceAccount다.
- namespace에는 Kubeflow profile, Istio injection, pipeline·serving enable label과 기존 Pod가 있어 전용
  authority namespace로 볼 수 없다.
- 현재 namespace의 Job/Pod CREATE는 허용되지만 Node GET, Namespace CREATE,
  DaemonSet/ServiceAccount/Role/RoleBinding CREATE는 허용되지 않는다.
- ambient kubeconfig는 owner-private 조건을 충족하지 않는 mode 0664다. credential 내용은 읽거나 기록하지
  않았다.
- 저장소와 제한된 `/tmp` 파일명 점검에서 이번 gate용 private target/spec, real authority receipt,
  schema061 managed DB custody 입력은 확인되지 않았다. 이는 외부에 자료가 없다는 일반 주장이 아니라
  현재 개발 workspace에 실행 입력이 전달되지 않았다는 뜻이다.

Job/Pod CREATE 하나만으로는 두 node의 boot/device scope나 독립 launch-fence/deadline/physical-release
source를 설치할 수 없다. 공유 namespace에 user LWS만 실행해도 기존 workload에 영향을 줄 수 있고,
그 결과를 allocation/fence/물리 반환 수용으로 승격할 수 없다. 따라서 결과는 계속
`NotReadyForAuthorityAcceptance`다.

## gate를 여는 정확한 입력

다음 실행은 아래 항목이 같은 target에 고정된 뒤에만 시작한다.

1. 전용 system/trial namespace 이름과 UID, 비공유 두 node의 UID·boot ID 및 읽기 권한.
2. owner-private 명시 kubeconfig/CA와 현재 주체, 필요한 객체별 최소 CREATE/GET/DELETE 권한.
3. 검토된 immutable observer image digest, host socket/journal 영향과 UID 조건 rollback 책임자.
4. schema061 managed DB와 private authority API의 고정 origin/CA, 서로 다른 8 source의 owner-private
   registration/token/outbox custody.
5. 정상·rank 장애·worker 재시작·관측 응답 유실별 생성 객체·GPU/CPU/memory·wall time·정리 예산.

입력이 갖춰지면 기존 target probe/admission/install journal을 먼저 통과하고, real raw/head/ACK와 keyless
reopen을 `gpu-platform-authority-acceptance`로 봉인한다. 같은 `run_id`의 user LWS를 기존
usage/challenge/attest/decide→ledger/Credit 경로로 끝낸 뒤 `gpu-platform-serving-settlement-bridge`를
실행한다. API404·Pod 종료·관측 누락만으로 반환을 추정하거나 Unknown/Credit/call slot을 해제하지 않는다.

## 이번 검증의 범위

target probe·authority acceptance·settlement bridge 시험 3파일은 새 `/tmp` PostgreSQL fixture에서
46/46 통과했다. 첫 시스템 Python 실행은 FastAPI 미설치, 두 번째 venv 실행은 `PYTHONPATH` 누락으로
수집 전에 실패했고 수정한 최종 명령만 통과 수로 센다. 전체 suite는 수집하거나 실행하지 않았다.
schema061, SQL001..061, `uv.lock`, 제품 코드와 기존 합성/live 증거는 변경하지 않았다.
