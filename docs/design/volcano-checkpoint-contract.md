# Volcano 학습 checkpoint·보고·복원 계약 — v0.56

v0.57 후속: [실제 저장소·GPU 수용](volcano-checkpoint-live-validation.md)을 완료했다. API의 명시 profile 표시는 `experimental-template-v3-rank-pvc-tested`다. 아래 v0.56의 미실행/오프라인 표기는 당시 이력이며, 범용 학습·독립 물리 반환 gate는 계속 닫혀 있다.

2026-09-19 KST, 기반 `775ae6a`. T-VOL-02b의 제품 경로와 격리 통합 시험을 구현했다. **이번에는 Volcano checkpoint의 실제 GPU/볼륨 수용 시험을 실행하지 않았다.** 기존 [DDP checkpoint](checkpoint-restore-contract.md)·[보고 계약](checkpoint-reporting-contract.md)의 파일·보고 형식을 재사용한다. [실제 시험 검토](volcano-checkpoint-live-review.md), [인계](status.md)를 함께 읽는다.

## 선택·권한·호환성

`kind=ddp-volcano-smoke`, template `22222222-2222-4222-8222-222222222227`의 **v3**가 새 profile `ddp-volcano-checkpoint-report-v1`이다. 기존 v1 smoke/v2 GPU 준비 진단은 그대로다. `checkpoint.mode`는 baseline/save/restore이며 일반 submit의 restore는 거절한다. 복원은 권한 있는 원본의 `:resume`에서만 만든다. 예제는 [저장 요청](../../examples/ddp-volcano-checkpoint-workload.json)이다.

agent는 초기화 시 `--volcano-checkpoint-profile rank-pvc-report-v1`로 선택하고 API/CLI에 등록한다. 이는 report `pod-log-v2`, checkpoint `rank-pvc-v1`, rendezvous `cluster-ip-v1` 세 기능을 함께 선언한다. API·DB는 부분 선언/다른 runtime 선언을 거절한다. 과거 identity와 등록을 자동 승격하지 않는다. 신규 migration034는 세 기존 runtime 제약만 정확히 찾아 확장하고 기존 checkpoint/history는 수정하지 않는다. populated033→034/중복 migration/NULL 유지·기존 행 보존을 시험한다. 실제 보존 DB는 migrate하지 않았다.

정책은 v3 요청에 전체 기능 등록·기존 전용 pool·GPU2/CPU4000m/RAM8Gi/최대60초를 요구한다. 중앙 Authorize와 로컬 identity의 capability도 맞아야 실행한다. probe 대기/hold/legacy 보고를 임의 혼합하지 않는다. API capabilities에는 `volcano_checkpoint_reporting=experimental-template-v3-offline-tested`로 시험 범위를 구분한다. 범용 학습·실제 Volcano checkpoint 수용 완료를 광고하지 않는다.

## 데이터·실행 모델

| 계층 | 고정·검증 내용 |
|---|---|
| 제출 | 기존 kind/pool, template v3, checkpoint mode, 현재 ACL·quota·내부 Credit |
| 명령 | 중앙이 고정한 capability/report/rendezvous/실행 context, restore 시 완료 checkpoint manifest |
| 계획 | 별도 `ddp-volcano-checkpoint-plan-v1`, PodGroup minMember2, ClusterIP rendezvous, 고정 두 노드의 rank Job |
| 저장소 | rank별 새 RWO PVC1개, PVC/PV 이름·UID·namespace claimRef·Longhorn driver·Bound·삭제 중 아님 |
| Pod | 자기 PVC만 `/checkpoint` mount, restore의 volume/mount 모두 readOnly, Pod UID만 주입·중앙 credential 없음 |
| 그룹 증거 | Queue UID→PodGroup UID→Service/Job UID→rank Pod UID, 원래 명령·owner/annotations/finalizer/spec 대조 |
| artifact | 원래 SDK의 두 shard/manifest/receipt, source attempt·binding digest·rank·Pod UID·SHA256·길이·step2 |
| 보고 | 기존 checkpoint v4 wire, baseline/save/restore별 7/3/5 frame, 실행별 source/seq·spool·durable ACK·철회 |
| 복원 계보 | 완료 source checkpoint당 새 workload/attempt1개, baseline2, 부모의 확정 잔여시간만 이월 |

오프라인 compiler는 저장소 API를 호출하지 않는다. [Volcano 전용 조합기](../../packages/agent/src/gpu_platform_agent/volcano_checkpoint.py)가 고정 DDP smoke manifest에 PVC·checkpoint report 프로그램·ClusterIP를 조합한다. 기존 `ddp_jobs.py`, `checkpoint_jobs.py`, SDK/wire 등 고정45개 파일은 유지한다. 실행 adapter가 실제 저장소 확인을 수행하고 **PodGroup 이후 Service/rank 생성 전에도 재확인**한다. 읽기 지연 후 원래 start_before/deadline을 다시 검사한다. UID 교체/삭제·시간 만료면 새 자원을 더 만들지 않고 기존 그룹 실패/정리 규칙을 따른다.

복원 context는 compiler 진입 시 JSON key 순서를 정규화한다. embedded 프로그램이 `repr(dict)`를 포함하므로 이를 하지 않으면 journal roundtrip 뒤 같은 manifest가 다른 명령 byte가 된다. 실제 격리 복원 시험에서 이 충돌을 발견해 수정했고 baseline/save/restore 재구성 일치와 원래 deadline 보존을 시험했다. 기존 legacy 프로그램 byte는 바꾸지 않는다.

## 수집·상태·회계

저장 상태는 Requested→Staging→Unverified→Complete이며, 저장 stage 실패는 Failed다. `save` stage Succeeded는 2/6 step checkpoint 저장 프로그램 성공이며 전체 학습 완료가 아니다. 중앙 commit은 소유 agent, 승인된 save scope, 양 rank terminal 성공/ReleaseVerified와 동일 manifest의 두 receipt를 요구한다. 단일 rank·다른 Pod/manifest·부분 receipt는 거절한다. Complete와 lineage는 불변이며 같은 body 재전송만 멱등하다.

기존 Python checkpoint/report CLI가 identity의 runtime에 따라 reader를 선택한다. Volcano reader는 journal config hash와 compiler 출력, 실제 Queue/PodGroup/Service/Job/Pod graph를 로그 읽기 전후 검증한다. checkpoint reader는 전체 두 rank 증거를 얻은 뒤 graph를 다시 확인한다. Queue Closed는 새 스케줄링을 막지만 보존된 증거 수집을 막지 않는다. source Pod owner 추가/그룹 annotation 변경/UID 교체/PVC·PV 삭제는 InvalidEvidence 또는 거절이다. 실행 journal은 읽기 전용이며 수집 과정에서 예약·회계나 실행 상태를 고치지 않는다.

보고 producer는 관측된 rank Pod 및 v3 profile에 묶는다. Volcano에서는 local-spool/일반 smoke 보고 source를 수용하지 않는다. source·sequence·body 충돌, 누락, API 단절과 수집기 재시작은 기존 spool/ACK/retirement 규칙을 따른다. save의 Complete 보고는 해당 stage 3frame ACK이며 학습2/6을 그대로 보여 준다. restore의 baseline2를 이번 실행에서 한 일로 합성하지 않는다. ETA 표본이 부족하면 기존 null/이유를 유지한다.

중앙 관측은 요청 template/profile·checkpoint mode·복원 source ID 및 **완료 저장본의 전체 manifest**를 비교한다. 재개 시 원본 제출자·현재 ACL·Complete·원본 반환·미사용 checkpoint·확정 잔여시간·현재 quota를 다시 검사한다. 새 attempt는 새 Credit hold와 현재 가격·예산을 적용한다. 기존 ledger/hold는 바꾸지 않는다. 격리 통합 시험에서 부모 hold180,000μC, 확정1초 사용 후 자식 한도59초/hold178,000μC, 각각 실제 GPU-ms 청구 및 전체 hold/예약0을 대조한다.

cleanup은 양 rank 반환 검증이 선행해야 한다. 후속 실제 시험기는 checkpoint commit와 보고 ACK까지 확보한 뒤 source Pod·볼륨을 정리한다. 사용자 수동 cleanup 전까지의 자동 artifact 보존 정책, terminal 로그 durable 보존, 일반적인 선점/elastic 복원은 별도 gate다. v0.55에서 사라진 terminal 로그를 추측으로 복구하지 않는다.

## 검증·남은 수용

[통합 시험](../../tests/test_volcano_checkpoints.py), [compiler·시간·저장소 경계](../../tests/test_volcano_checkpoint_contract.py), [populated schema 업그레이드](../../tests/test_volcano_checkpoint_upgrade.py), [시험 범위 생성기](../../scripts/plan_volcano_checkpoint.py)를 추가했다. synthetic Kubernetes API와 실제 임시 PostgreSQL을 이용한 시험이다. 실제 CUDA model/optimizer/scheduler/RNG의 Volcano 저장·복원 동일성은 아직 미검증이다. 새 대규모 모델·저장소 장애 내구성·journal 소실 복구·독립 물리 반환도 수용하지 않았다.

다음 T-VOL-02c는 검토 plan의 새 전용 저장소 provision·UID pin→CPU 쓰기/재마운트→GPU baseline/save/restore→model/optimizer/scheduler/RNG 비교·ACK/계보/회계→UID 정리다. 현재 storage 경고는 그대로 기록하고 실제 RWO 기능을 시험해 판단한다. 기존 host 설정/패키지·전역 StorageClass·사용자 PVC를 수정하지 않는다. 상세 상한·실패 보존 조건은 실제 시험 검토서를 따른다.

최종 검증은 관련 고유333개(신규39개) 통과다. 확대333개에서 발생한 legacy 수집기 preflight 우회1건은 기존 호출을 복원하고35개 수집기 회귀 전체 재시험으로 대체했다. 전체1,949개는 수집 수이며 전체 실행은 아니다. 제품 타입221소스·6wheel266자료와 고정45파일/v1·v2 compiler byte6건을 확인했다. 상세 집계·초기 실패는 [증거 JSON](../evidence/volcano-checkpoint-2026-09-19.json)을 따른다.
