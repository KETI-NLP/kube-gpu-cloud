# 사용자 학습 SDK·수집·ETA 계약 — v0.79

v0.80 갱신: 사용자 CP-1/2의 로컬 구현과 정확한 제한은 [checkpoint 계약](user-checkpoints.md)을 따른다. 아래 checkpoint=none/후속 문구는 해당 버전 당시 상태다. 실제 CSI/GPU 수용은 남는다.

2026-09-20~21 KST. UW-TRAIN-REPORT-1/2의 로컬 구현이다. 실제 torchrun/CSI/GPU 수용과 사용자 checkpoint/restore는 후속이다. [진행 상태](status.md), [후속 설계](user-training-reporting-plan.md)를 함께 읽는다.

## 선택과 실행 신원

사용자 spec의 `reporting.mode=sdk-v1`과 운영자 agent 설정/route의 `report_profile=user-training-report-v1`이 모두 필요하다. 기존 `none` route와 workload는 그대로 지원한다. CPU·legacy DDP source를 사용자 학습 producer로 승격하지 않는다. 현재 정확히2node·최대60초·checkpoint=none 제한을 유지한다.

route의 configuration SHA, grant의 spec/policy, compiler binding의 profile을 검증한다. 중앙 producer는 실행 link→불변 submission revision→정책 hash→관측된 양 rank pin에 결합된다. producer에는 revision/policy/compiled/configuration SHA, namespace/Job/Pod UID를 고정한다. attempt·epoch1·node rank·Pod UID에서 전용 profile의 producer/boot ID를 결정한다. 같은 rank의 다른 producer 또는 Pod 교체는 거절한다. 자동 재시작/새 epoch는 아직 지원하지 않는다.

이미 journal/route에 고정된 설정을 덮어써서 기능을 켜지 않는다. 새 승인된 agent/scope 설정으로 등록한다.

Pod에 전달되는 환경은 `GPU_PLATFORM_ATTEMPT_ID`, `GPU_PLATFORM_NODE_RANK`, `GPU_PLATFORM_REPORT_PROFILE`, Downward API의 `GPU_PLATFORM_POD_UID`다. API credential은 전달하지 않는다. Secret·argv·자유 텍스트 메시지는 보고 payload에 포함하지 않는다. 보고는 사용자가 주장한 진척이며 신뢰할 수 있는 계산 결과·GPU 할당 증거로 취급하지 않는다.

## SDK와 유한 stream

```python
import os
from gpu_platform_sdk.user_reporting import Reporter

# torchrun의 각 node에서 local leader 하나만 보고한다.
if int(os.environ.get("LOCAL_RANK", "0")) == 0:
    reporter = Reporter()
    reporter.report(0, 100, phase="optimize", unit="step")
    # 실제 사용자 학습 진행에 맞춰 보고한다.
    reporter.report(10, 100, phase="optimize", unit="step")
    reporter.report(1, None, phase="evaluate", phase_revision=2, unit="sample")
    reporter.close()
```

SDK가 포함된 사용자 이미지를 사용한다. 플랫폼이 이미지를 수정하거나 SDK를 runtime 설치하지 않는다. 양 node 모두 동일한 logical phase/total을 보고해야 그룹 ETA를 표시한다. `LOCAL_RANK!=0`에서 Reporter 생성은 거절한다. 한 Pod에 Reporter 여러 개를 만들거나 seq를 재시작하면 수집기가 충돌을 거절한다.

| 필드/제약 | 계약 |
|---|---|
| wire/source | `GPU_PLATFORM_USER_REPORT_V1 ` 줄 / `kubernetes-user-training-log-v1` |
| seq/phase revision | 1부터 연속 seq, 최대64개/rank. phase revision은1부터 유지 또는+1 |
| phase/unit | ASCII 이름≤64자, step/epoch/sample/token |
| completed/total | 0..10^15 정수, total은 null 또는 completed 이상 |
| phase 유지 | completed·시각 역행 금지; phase/unit/total 변경 시 새 revision 필요 |
| 제한 | frame≤2048byte, 전체 조회 log<262144byte, producer≤100, collector 기본32MiB |
| close | 공개 identity+final_seq의 명시적 seal. 이후 보고 금지. 비어 있는 stream은 Complete 불가 |

64개 제한은 현재60초 시험 capability의 유한 보존 예산이다. 오래 실행되는 작업·대량 보고에는 별도 version/보존 설계가 필요하다. log가 상한에 도달하거나 prefix가 없어졌으면 전체 수집 완료를 주장하지 않는다. stdout의 일반 로그는 저장하지 않고 선택된 구조화 frame만 저장한다. phase 이름도 사용자 입력이므로 민감 정보를 넣지 않아야 한다.

`close()`는 **보고 stream을 닫았다는 뜻**이다. 모델 학습 성공, Pod 종료, 전체 작업 완료, 자원 반환 또는 Credit 정산을 의미하지 않는다. 종료 전에 close가 없으면 terminal Pod의 collector 상태는 InvalidEvidence다. 보고 장애는 이미 정해진 실행 deadline을 늘리지 않는다.

## 수집·저장·복구

전용 프로세스는 `python -m gpu_platform_agent.user_training_collector --directory ... --kubernetes-config ... --url ... --once`로 실행한다. 같은 모듈의 `--action status|prepare-retirement|retire|gc`를 지원한다. API/CLI 운영만으로 사용할 수 있다.

collector는 execution SQLite를 읽기 전용으로 열어 configuration SHA를 확인한다. cluster/namespace/Queue UID와 shared controls, Job UID/template, Pod의 UID·owner graph·labels/annotations/finalizer·실행 spec을 로그 조회 전후 확인한다. 이미 수집한 seq의 SHA를 보존하여 ACK 후에도 같은 seq 변조를 거절한다. 실행 journal과 별도 private registry/spool·단일 writer lock·FULL synchronous transaction을 사용한다. SDK emission 자체는 stdout이며 **내구 ACK 경계는 collector가 spool에 commit한 뒤**다. 그 이전 Pod 로그 손실은 복구를 보장하지 않고 실패로 표시한다. operator는 필요한 수집·retirement를 마친 후 실행 증거 cleanup을 해야 한다. 현재 선택형 보고는 실행 cleanup을 자동으로 차단하지 않는다.

상태는 기존 구현 모델을 재사용한다. registry의 Active(미등록/등록)→Retiring→Retired→Purging→Purged와 Healthy/LogsUnavailable/InvalidEvidence/CapacityExceeded/Complete/Expired/Quarantined를 구분한다. 계획 문서의 Pending/Bound는 `registered`로 표현한다.

1. 검증된 frame을 원문 hash와 함께 spool에 저장하고 마지막 seq/내용을 commit한다.
2. agent credential로 producer를 등록한다. 보고 token은 collector에만 저장한다.
3. 중앙은 report 전용 credential·만료·agent 활성 상태·attempt/epoch/rank·seq/phase를 검증한다. 최초 저장은 연속 seq, 정확한 중복은 ACK, 다른 내용은409다.
4. 중앙 commit 후 ACK가 유실되어도 재전송은 중복 행을 만들지 않는다. 명시 seal의 모든 보고가 ACK된 후 Complete watermark를 보낸다. Complete 후 새 report/다른 watermark를 거절한다.
5. retirement intent를 먼저 로컬 저장한다. 중앙 receipt가 확인한 seq만 ACK 처리하고 token을 제거한다. 만료 시 미확인 backlog를 남기며 임의 폐기하지 않는다. 24시간 후 중앙 확인된 backlog0인 spool만 GC한다.

migration047은 새 source/유한 progress contract만 허용한다. 이전 migration001..046·legacy SDK wire/원장/영수증을 바꾸지 않는다. 기존 DB의 실제 upgrade는 이번 단계에서 실행하지 않고 새 임시 DB에서만 시험한다.

## 조회·ETA·권한

- API: `GET /api/v1/user-workloads/{submission_id}/progress`.
- Python: `Client.user_workload_progress(submission_id)`.
- CLI: `gpu-platform user-workload progress SUBMISSION_ID`.
- 기존 실행 ID의 `/workloads/{id}/progress`, `/reports?rank=...&after_seq=...`도 지원한다.

매 조회마다 현재 사용자·project view 권한을 검사한다. 실행 전 submission은409다. 다른 tenant/권한 없는 사용자는 조회할 수 없고 report credential로 사용자 API에 접근할 수 없다.

각 rank의 latest/health/collection/retirement와 phase ETA를 반환한다. 그룹 `aggregation=slowest-rank-phase`는 같은 phase/revision/unit/total의 양 rank 중 더 오래 걸리는 ETA다. 호환용 `progress` 필드는 rank0 보고이며 합산된 전역 완료량으로 해석하지 않는다. 실제 최근30초·3개 이상의 표본에서 양의 증가율을 사용한다. total 미정·표본 부족·stale·누락·수집 오류·phase 불일치·철회·만료·비활성 실행이면 ETA는 null이고 reason을 반환한다. `affects_deadline=false`, `affects_accounting=false`다.

## 수용과 남은 작업

[SDK/수집/권한 시험](../../tests/test_user_training_reporting.py), [수명/ACK/만료 시험](../../tests/test_user_reporting_lifecycle.py), 기존 보고/학습 회귀를 수행한다. 최종 실행 수와 정적/패키지 검증은 [증거 JSON](../evidence/user-training-reporting-2026-09-21.json)에 기록한다. 테스트의 step/token 프로그램 패턴은 실제 GPU 학습 성공 증거가 아니다.

다음은 UW-TRAIN-CP-1/2: 사용자 checkpoint artifact의 rank별 manifest·digest·완료 barrier·명시 restore lineage·잔여시간/Credit 및 권한 재검증이다. 이후 실제 환경/스토리지 전제→CPU torchrun/gloo→GPU all-reduce·보고·복원 수용을 진행한다. 사용자 LWS 추론·독립 관측/fence·OIDC/HA/장기 실행 운영 수용도 전체 계획에 남아 있다.
