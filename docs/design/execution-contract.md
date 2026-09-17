# 로컬 Execution·agent·실제 실행 계약

2026-09-16 / v0.3 명령 식별 보완. 실제 CRD/controller는 미구현이고 fake 준비/취소와 명령 식별 타입만 구현했다. 현황은 [개발 증거](development-evidence.md).

v0.16 구현의 고정2-node Job/Service·rank group·Credit·부분 실패 경계는 [멀티노드 학습 계약](multinode-training-contract.md)을 따른다. 아래 Trainer/Kueue·checkpoint·운영 fencing은 전체 목표 설계이며 이번 고정 smoke 구현과 구분한다.

## 소유권과 명령

각 cluster agent는 별도 Deployment이며 제어 plane에 배치한다. API/worker의 외부 효과는 agent 명령으로 전달한다. agent는 제한된 동기 Kubernetes client 실행자, watch 처리, 독립 deadline/reconcile 루프를 둔다. watch가 막혀도 시간 집행 루프를 굶기지 않는다. 다중 replica는 Kubernetes Lease를 사용하되 Lease만으로 fencing이 해결된다고 보지 않는다.

Command envelope: `schema_version, command_id, cluster_id, workload_id, attempt_id, execution_epoch, desired_generation, grant_revision, action, spec_hash, policy_revision, issued_at, expires_at, payload`. action은 Prepare/Authorize/Stop/Snapshot/Checkpoint이며 관측과 별개다. 전송 중복은 `(cluster_id,command_id)`와 불변 payload hash로 판단한다. 논리 효과는 cluster/attempt/epoch/generation/action에 Authorize의 grant_revision 또는 Checkpoint/Snapshot의 request_id를 더해 구분한다. Prepare/Stop에는 추가 식별자가 없다. 자세한 계약은 [v0.3 구현 계약 §2](implementation-contract.md)를 따른다. 더 낮은 epoch/generation은 효과 없이 Stale로 ACK, 같은 key 다른 hash는 Conflict, 높은 generation의 Stop은 아직 Prepare가 없어도 취소 tombstone을 지속한다.

Execution v1alpha1의 spec은 업무 ID·epoch·desired generation·runtime/template digest·resource envelope·grant·deadline·writer token을 포함한다. status는 observed_generation, backendRefs(kind/namespace/name/UID), rank readiness, allocation evidence, checkpoint request, release evidence, event watermark, conditions를 포함한다. 서명 credential 원문은 넣지 않는다. spec은 제어 agent만, status는 실행 reconcile 역할만 쓴다. ownerReference를 설정하되 GC만으로 실제 반환을 판정하지 않는다.

leader는 Execution의 writer_epoch를 resourceVersion CAS로 증가시켜 소유권을 취한다. 외부 CREATE/PATCH/DELETE는 admission에서 현재 writer_epoch·desired_generation·owner UID를 검사한다. DELETE는 UID precondition을 사용하고 stale writer가 최신 객체를 지우지 못하게 한다. 취소 중 parent의 재생성 경로를 먼저 막고 자식 생성을 거절한다. controller가 생성한 자식도 고정된 runtime owner chain/자원 명세로 검증한다. admission 의존 장애는 신규 생성/증액을 fail closed하되 이미 승인된 감소·정지 경로는 로컬 지속 의도와 제한된 주체로 처리한다.

검사와 Kubernetes commit 사이의 경합을 완전히 제거했다고 주장하지 않는다. 이미 진행 중인 stale 요청을 고려해 Stop commit→생성 차단→전체 owner graph relist→삭제/실제 종료 확인→안정 관측→ReleaseVerified 순서를 적용한다. 이후 늦은 객체를 발견하면 즉시 quarantine/reconcile하고 해당 grant를 재사용하지 않는다. 이 경합은 T-07/08의 필수 장애 시험이다.

## 학습 adapter 계약과 준비 barrier

`validate(spec,capability)`, `prepare_suspended`, `authorize(grant)`, `observe`, `request_checkpoint`, `stop`, `verify_release`, `resume(new_attempt,checkpoint)`를 분리한다. `stop()` 성공은 요청 전달이고 `verify_release()`가 별도 사실이다. capability는 runtime/version, supported workload kind, fixed/elastic world size, checkpoint format, topology, cleanup evidence, offline deadline, reporting, GPU modes와 검증 증거 ID를 가진다. 확인 안 된 기능은 unknown/false이며 요청을 조용히 축소하지 않는다.

Kueue+Trainer v2를 첫 후보로 둔다. 공식 가이드는 TrainJob의 suspend 및 runtimeRef 연동을 설명하고 Trainer v2 최소 v2.0.0을 명시한다. 예제 이미지나 최신 문서를 현 클러스터 호환 조합으로 복사하지 않는다. Trainer의 하위 JobSet 의존도 버전 표에 포함한다. [TrainJob 가이드](https://kueue.sigs.k8s.io/docs/tasks/run/trainjobs/)

순서: 접근/데이터 사전 검사→Execution+**suspended** TrainJob 생성→Kueue quota 후보 확보→플랫폼 admission transaction→로컬 grant 등록/검증→AdmissionCheck Ready→Kueue 실행 허용→노드 할당→rank 통신·준비 barrier→학습 시작. Kueue만이 정상 unsuspend를 소유하며 agent가 경쟁해서 suspend를 토글하지 않는다. 취소·정책 stop은 별도 단조 intent와 admission 차단 후 backend 정리로 처리한다. 실제 정확한 CRD 필드는 고정 버전 PoC에서 검증한다.

Kueue gang admission만으로 데이터·collective 준비를 보장하지 않는다. 모든 필수 worker의 node UID/rank/world size, 이미지·데이터 version, rendezvous 연결, collective 성공, SDK readiness를 확인한다. 필수 topology 불가면 거절/대기, 선호 완화는 이벤트다. 부분 준비 timeout은 전체 group 종료와 반환 검증을 거쳐 새 attempt로 재대기한다. timeout 동안 실제 할당분은 시간/사용량에 포함한다. Trainer 자체 retry와 플랫폼 attempt retry가 중복되지 않도록 초기 template은 backend 자동 retry를 제한하고 재시도 최종 소유자를 플랫폼으로 둔다.

## checkpoint 완료와 복원

CheckpointRequest에 attempt/epoch/request_id/expected ranks/format/version/step/world_size/expiry를 고정한다. SDK는 staging 경로에 모델·optimizer·scheduler·RNG·sampler/진행 상태 및 runtime이 요구하는 모든 shard를 기록한다. 저장소 adapter가 파일 목록·크기/digest·immutable version·필요 rank/shard를 검증한 뒤 마지막 manifest commit을 조건부 쓰기로 공개한다. 파일시스템 rename 또는 객체 version/conditional put 의미는 저장소 능력으로 확인해야 한다. 완료 callback 또는 메모리 staging 성공만으로 복원 가능을 선언하지 않는다.

상태: Requested→Staging→Verifying→Complete / Failed / Expired. 이전 writer는 epoch와 저장 경로 분리로 새 checkpoint를 덮지 못한다. Complete만 resume 선택 가능하고 format/runtime/world size/data lineage·권한을 다시 검사한다. 업로드 실패는 마지막 정상 checkpoint를 보존한다. 계산 성공 후 결과 업로드 실패는 업로드만 재시도하며 학습을 재실행하지 않는다. 아직 검증되지 않은 FSDP/DeepSpeed/elastic checkpoint를 DDP 지원으로 포괄하지 않는다.

## 반환의 증거 수준

1. ControlStopped: parent가 재생성하지 못하도록 중단 의도/epoch가 지속되고 owner graph의 모든 자식 생성이 차단됨.
2. ObjectsTerminated: UID로 식별한 모든 Pod/Job/보조 Service에 종료/삭제 관측, 할당 claim 해제. foreground 삭제 완료만으로 node 프로세스 안전까지 확정하지 않음.
3. RuntimeReleased: 노드가 관측 가능하고 runtime/device 계층의 해당 실행 종료·장치 점유 해제를 확인. 노드 단절 또는 강제 Pod 삭제 시 ReleaseUnknown, node/pool quarantine.
4. ReuseAllowed: 지원 cleanup profile에 따른 임시 mount/파일/credential 접근 폐기 검사. 영구 자산과 다른 작업 데이터 삭제 금지. 고급 매체 삭제는 별도 EX-56 범위이며 암묵 보장 안 함.

Kubernetes API 객체 삭제와 실제 프로세스 종료가 다를 수 있다. 특히 강제 삭제는 확인 증거로 충분하지 않다. [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)

ReleaseVerified는 지원 profile의 필수 증거가 모두 있을 때만 기록한다. GPU 점유 해제 증거를 제공할 운영 연동이 없으면 이 보장을 미검증으로 유지하고 T-07/10의 승인 조건으로 남긴다. 일반 kube-scheduler가 빈 자원으로 재배치하지 못하도록 관리 pool taint/admission·건강 gating을 연동해야 한다. 중앙 quota 반환과 물리 장치 재사용 허용은 별도 조치다. 운영자의 수동 fencing은 대상 node UID·방법·시각·증거·승인자를 남긴다.

## 단절과 제한

중앙 단절 시 기존 실행은 이미 지속된 grant와 로컬 deadline 안에서 유지, 새 실행·증액·grant 연장은 보류한다. agent 재시작은 Execution·현재 객체·event spool로 복원하며 이전 소비시간을 0으로 초기화하지 않는다. agent 전체 중단에도 시험된 runtime deadline/별도 로컬 집행 수단이 있어야 한다. 해당 조합이 불가능하면 offline deadline capability를 false로 표시하고 운영 출시를 막는다. Kubernetes API/노드까지 단절되면 즉시 종료는 보장하지 않는다.

재연결은 snapshot watermark→누락 이벤트→UID/epoch/generation 비교→원장 정합화→새 승인 재개 순이다. DB 복원으로 generation이 과거가 되었으면 [복구 모드](recovery.md)에서 cluster-wide dispatch epoch를 새로 발급하고 기존 실행을 조사한 뒤 재개한다. event spool이 가득 차면 고빈도 metrics를 먼저 거절하고 제어/할당/정리 증거를 우선 저장한다. 필수 증거 내구화도 불가능하면 신규 실행을 막고 기존 grant 경계에서 정리/운영 경보를 수행한다.

## v0.2 실제 집행 공급자와 통합 차단 조건

일상 agent만 살아 있을 때 deadline이 동작하는 결과로 중앙/agent 전체 장애 수용 기준을 통과시키지 않는다. T-07에서 capability를 다음 증거별로 나눈다.

| capability | 집행·증거 공급자 제안 | 장애 경계·완료 조건 |
|---|---|---|
| central_disconnect_deadline | 로컬 Execution을 읽는 agent의 독립 timer/reconcile | 중앙 API/DB 차단 상태에서 기존 deadline 유지. 로컬 K8s API 접근 필요 |
| agent_outage_deadline | 검증된 runtime deadline + 별도 로컬 deadline enforcer 경로 | 주 agent를 모두 중지한 시험 필요. 기본 TrainJob이 이를 제공한다고 가정하지 않음 |
| resource_release | healthy kubelet/runtime 종료 관측 + device/claim 관측 + owner graph fencing | Pod 객체 부재만으로 true 불가. 노드 단절이면 false/unknown |
| reuse_isolation | 위임된 node/device cleanup 검사·quarantine controller | 다른 작업 데이터 삭제 금지. 노드 접근·지원 장치 없으면 검증 불가 |

독립 deadline enforcer는 같은 Python agent package의 분리 프로세스/Deployment 후보로서 Execution 읽기와 Stop/정리 권한만 가진다. 새 admission/증액 권한은 없다. 실제 구현 수단과 필요한 CRD/backend 필드는 T-07의 버전 spike에서 확인한다. workload 내부 SDK callback/협조적 launcher는 보안 경계를 대신하지 않는다. 사용자가 callback을 무시하거나 agent와 enforcer가 함께 죽는 경우를 별도로 시험한다. K8s API와 노드까지 제어 불가이면 runtime 별로 가능한 종료 범위를 기록하고 Unknown/quarantine을 유지한다.

이 표는 추가 프로세스가 이미 설치됐다는 뜻이 아니다. 집행 공급자·실제 종료/반환 증거가 정해지지 않으면 DB/fake 개발은 가능하지만 T-10의 실제 안전 검증 및 운영 출시를 완료할 수 없다. webhook 확인과 API commit 사이의 늦은 요청, 이미 내려간 start 명령도 T-07/08에서 주입하며 일정 시간 relist만으로 영구적으로 늦은 실행이 없다고 증명하지 않는다. 유효 grant/start window를 실행 경계에서 재검사할 수 없는 backend는 해당 안전 capability를 true로 광고하지 않는다.

명령 Received/Applied ACK, 동일 cluster 최신 취소와 늦은 create 경합의 상세 transaction은 [transaction-contract](transaction-contract.md)를 따른다. GPU 혼합 pool/image/topology는 [test-cluster-development](test-cluster-development.md)에 정의한다.

## v0.22 구현 참조

[agent 장애 경계 계약](failure-boundaries-contract.md)의 local 오류 격리·inventory·늦은 생성/재연결 시험을 추가했다. 실제 node/network partition·운영 fencing·독립 물리 deadline은 별도 미완료 gate다.
