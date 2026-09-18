# Volcano 미배치 취소 복구 — v0.53

2026-09-19 KST. 기반 `dc3ff8d`. T-VOL-04의 **원래 journal이 보존된 미배치 취소**를 구현하고 v0.52 실제 사건을 복구했다. [이전 사건](volcano-agent-live-validation.md), [실측·검증 JSON](../evidence/volcano-nonexecution-recovery-2026-09-19.json), [진행 상태](status.md)를 함께 읽는다.

## 판정 계약

`Pending`, Pod 404, Job 삭제 요청, allocation 목록이 비어 있다는 사실만으로 반환하지 않는다. 기존 CPU/DDP의 기본 동작은 그대로이고 `VolcanoRank`만 `DeletingUnboundPod/v1` 판정을 활성화한다. 모든 기존 namespace/Queue/PodGroup/Service/Job/Pod UID·소유자·자원·보안·finalizer 검사를 먼저 통과해야 한다.

| 단계 | 필요한 증거 | 불충족 시 |
|---|---|---|
| 미실행 Pod | 같은 UID, resourceVersion 존재, deletionTimestamp 설정, nodeName 없음, phase Failed, 플랫폼 evidence finalizer 유지 | 미확정 유지 |
| 실행 이력 부재 | PodScheduled=True 없음, 일반/init/ephemeral container status·startTime·hostIP/PodIP 없음, 원장에 해당 allocation 없음 | 미확정 또는 증거 충돌 |
| rank 종료 | Job terminal **Failed**, 전체 알려진 Pod UID와 현재 목록 일치, succeeded+failed 수와 일치, active/terminating0, uncountedTerminatedPods 없음 | 반환 금지 |
| 전체 group | 생성된 rank 전부 terminal/미실행 확인. 미생성 rank는 durable create_attempted가 없고 원래 시작창/시간 제한 경과 | group Held 유지 |
| 중앙 반환 | 기존 agent observation→worker의 전체 반환 처리, 기존 quota/Credit transaction과 재전송 멱등성 | 직접 SQL 환급 없음 |
| 정리 | release_verified 저장 후 현재 Pod의 동일 미실행 근거 재검사, UID/resourceVersion/finalizer index를 JSON Patch test | 충돌 시 finalizer 보존 |

미실행 Pod proof와 Job UID/resourceVersion/status/전체 Pod UID를 SQLite 실행 상태에 보존한다. 이미 저장된 allocation이나 미실행 proof와 모순되면 덮어쓰지 않는다. 관측 단계에는 finalizer를 제거하지 않는다. 여러 rank 중 하나라도 증거가 부족하면 전체 예약을 반환하지 않는다.

Kubernetes v1.35.5의 [binding storage](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/registry/core/pod/storage/storage.go)는 원자 갱신에서 삭제 중이거나 이미 바인딩된 Pod의 binding을 거절한다. [Pod update 검증](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/apis/core/validation/validation.go)은 nodeName을 변경 가능한 필드에 포함하지 않고, [status 전략](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/registry/core/pod/strategy.go)은 spec 변경을 보존하지 않는다. 따라서 같은 UID의 삭제 중·빈 nodeName은 binding 경합에서 이미 배치된 Pod와 구별된다. native [Job controller](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/controller/job/job_controller.go)는 완료 Job을 재실행하지 않는다. Job의 terminal/count 완결성은 별도 필수 조건이다.

이 판정은 실험용 Kubernetes API·기존 agent 신뢰 경계 안에서의 **미할당 확인**이다. 실행된 GPU의 독립 물리 반환·악성 관리자/etcd 변조·독립 deadline 집행을 증명하지 않는다. 새로운 공개 recovery proof schema/API 또는 중앙 독립 서명 검증을 구현한 것이 아니다. 기존 single Job/legacy DDP recovery API의 Volcano 거절은 유지한다. OpenAPI·migration032·요금·권한 정책을 변경하지 않았다.

## 실제 사건과 결과

개발 호스트는 `san-Precision-5820-Tower`, 실행 클러스터는 test_cluster/local이다. 원래 namespace `gpu-platform-dev-p-voltrain-5219b012ab`, workload `2beaf7a0-a7c5-43bc-a623-a95dbcd0bffa`, attempt `258b2fc4-d92e-4aae-ab17-64c3ccb6995a`를 대상으로 했다.

rank0의 Job UID `f100685f-3733-42df-a4cd-d8ed1aa7c2ba`, Pod UID `0e20ef30-124d-43a9-816c-1e704e366e3f`가 원래 기록과 일치했다. Pod는 Failed지만 container 종료 status가 없는 미배치 삭제 상태였고 Job Failed/failed1/terminating0/uncounted 없음이었다. rank1은 생성 dispatch 이력이 없었다. 관련 필드를 [고정 fixture](../../tests/fixtures/volcano-never-bound-2026-09-19.json)로 보존했다. 합성 테스트에서는 이 status/deletion projection을 모의 신원에 대입하며 실제 API 응답 전체 재현과 구분한다.

| 항목 | 복구 전 | 복구 후 |
|---|---|---|
| workload | Stopping / Held | Finished / Cancelled / ReleaseVerified / settlement Final |
| quota 예약 | GPU2 Held | GPU/CPU/RAM0 |
| 내부 Credit hold | Unknown / 180,000μC | Released / finalized0 |
| 사용량·청구 | allocation0, ledger0 | GPU-ms0, ledger0, charged0 |
| 내부 예산 | 1,000,000μC 중 보류 있음 | available1,000,000μC, held0 |
| 원장 대조 | 미완료 | consistent=true, repair_performed=false |

[복구 도구](../../scripts/recover_volcano_nonexecution.py)는 선택한 기존 journal의 단일 attempt/workload·만료·allocation0·group 신원을 확인한다. 보존된 bootstrap15개 UID와 같은 SA를 재검사하고 15분 token을 갱신한다. 해당 사건 DB만 시작하며 init/seed/migration·새 예산 배정을 하지 않는다. 별도 API/worker 프로세스와 기존 agent transport/CpuJournal을 사용하고, 추가 방어로 새 Job/PodGroup/Service/Pod POST를 차단한다. 새로운 GPU 작업은 0건이다.

최초 복구 실행에서 중앙 정산은 완료됐으나 Foreground Job DELETE 직후 아직 보이는 삭제 중 객체를 오류로 처리해 정리가 중단됐다. 삭제 중 객체도 **cleanup 경로에 한해** 같은 UID/원래 spec으로 검증하고 `CleanupPending`으로 재시도하도록 보완했다. 다른 UID는 계속 거절한다. 동일 사건을 재개해 재정산 없이 정리를 완료했다. 최종 scope 정리와 독립 조회 결과는 증거 JSON을 따른다. 원래 실패 결과와 이번 복구 결과는 각각 `.local/serving-v052/gpu`와 `.local/serving-v053`에 보존한다.

## 시험과 다음 인계

[증거·경합 시험](../../tests/test_volcano_nonexecution.py)은 삭제 전 Pending, binding 승리, status 모순, allocation 충돌, UID 교체/누락, Job count·uncounted·FailureTarget만 있는 경우, 생성 응답 유실, journal 재개방, 부분 rank, proof 변경, finalizer CAS 충돌, Foreground 삭제 대기와 정리 재시도를 검증한다. [도구 시험](../../tests/test_volcano_recovery_tool.py)은 새 객체 POST 차단·정확한 기존 사건 선택·읽기 전용 검사·token 갱신 중 SA UID 교체를 검증한다. 실제 수용과 전체 시험 수집을 구분한 최종 수치는 증거 JSON에 기록한다.

관련 고유245시험(확대230+도구14+실제 사건 projection1), 신규42개를 통과했다. 전체1,857개는 수집 결과다. ruff/format334파일·제품 mypy218소스/새 도구·6wheel/261자료·고정45파일, 요구268행·원본11hash·문서 링크1,219개를 검증했다. 원격 CI 실행 결과는 아니다.

다음은 **T-VOL-03d**: 별도 검토한 고정 GPU2·원래 시간/내부 Credit 예산 안에서 rank0/rank1 손실, agent/worker 재시작, Job/PodGroup 생성 응답 유실을 실제 API/원장까지 확인한다. 이어 T-VOL-02 checkpoint/report/restore·독립 group recovery를 확장한다. 이번 구현은 보존 journal이 없는 사고, 이미 배치된 노드의 물리 반환 불명, 사라진 Pod의 종료 증거를 자동 복구하지 않는다. 별도 과거 Unknown `be7a9e87-a61e-49ae-a622-d96917cd53a2`는 변경하지 않았다. OIDC/HA·중앙 source/ACK·실제 GPU 추론과 독립 반환/시간 집행은 계속 후속이다.
