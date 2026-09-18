# Volcano 학습 전용 agent 설치·수용 검토 — v0.52

2026-09-19 KST. 기반 d6b20b5. 사용자의 다음 단계 요청에 따라 [v0.51 후속 티켓](volcano-training-cpu-validation.md)의 T-VOL-03b/c를 구체화한다. 새 영구 controller·CRD·webhook·host 설치는 없다. 기존 test_cluster/local 및 cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`을 사용한다.

## 검토 가능한 생성물과 영향

[scope 준비기](../../scripts/training_volcano_scope.py)와 [실행기](../../scripts/validate_volcano_agent_live.py)의 `plan`은 네트워크/credential 접근 없이15개 manifest와 SHA-256을 생성한다. `permissions` 또는 `gpu` 실행은 같은 plan 일치·새 작업 디렉토리·클러스터/노드/controller 신원·기존 이름404를 요구한다. 기존 객체를 apply/adopt하지 않고 각 객체의 서버 dry-run 후 POST하며 응답 UID를 기록한다. 미확인 UID를 만들어 실행 설정에 넣지 않는다.

| 생성물 | 범위 |
|---|---|
| Namespace1 | gpu-platform-dev-p-voltrain-<10hex>, restricted v1.35; 기존 Volcano webhook selector label |
| SA2 | agent-execution, workload; automount=false |
| Role/Binding 각각2 | 기존 DDP Job/Pod/Service 제어 + PodGroup get/list/create/delete·Service list |
| ClusterRole/Binding 각각2 | 두 고정 node·kube-system/자기 namespace get·selfsubjectreview create; 자기 Queue get |
| ResourceQuota1·LimitRange1·NetworkPolicy1 | GPU2/CPU4/RAM8Gi/Job2/Pod2/Service1, container2CPU/4Gi, 같은 namespace와 DNS만 허용 |
| Queue1 | gp-voltrain-<10hex>, GPU2/CPU4/RAM8Gi, reclaimable=false; 기존 Queue 변경 없음 |

합계15개. 모든 RoleBinding subject는 자기 namespace의 agent-execution이다. workload SA에는 실행 권한을 주지 않는다. Queue create/update·다른 Queue 조회·다른 namespace 변경·Secret 조회·token 발급·Pod exec·RBAC 쓰기는 agent에 주지 않는다. 기존 DDP Pod patch 권한은 terminal-evidence finalizer 처리용이며 RBAC만으로 patch 필드를 제한하지 못하는 기존 경계는 유지한다.

operator credential은 메모리에서 bootstrap에만 쓴다. agent에는15분 TokenRequest token만 mode0600 파일로 발급하고 중앙 API에는 별도 개발 token을 쓴다. 새 namespace/Queue의 실제 응답 UID와 고정 두 node UID·이미지 digest로 VolcanoConfig를 생성한다. 추가 render_scope 함수는 UID 생성 전 이름만으로 RBAC를 출력하되 namespace·Queue 문법과 개발 전용 prefix를 검증한다.

## 실행 순서·예산

1. `.local/serving-v052/permissions/plan.json`: tag5219a012ab, hash `1df43446a1638a848635d5b75ce2fa7c674ae0c07f985f56a6e8e9f5d9f1b1cf`. GPU 작업0. 임시15개를 준비해 실제 SA의 SSAR allow/deny 및 실제 Queue GET/Secret GET/token POST 거절을 확인하고 전부 정리한다.
2. `.local/serving-v052/gpu/plan.json`: tag5219b012ab, hash `715851ca472d8512a45a91e3635fd40a85052046dc0f70048d3095aaba8e60fc`. 먼저 동일 권한 시험. 노드별 GPU1/CPU2/RAM4Gi 잔여 request와 cached image·Ready/압력·controller UID/Available 조건을 통과한 경우에만 새 PostgreSQL/실제 API·CLI·worker·agent 프로세스로 정상/취소2시나리오를 실행한다.

GPU는 workstation1/amd64와 spark-6bd6/arm64 각각1개만 사용하고 workstation2는 제외한다. 기존 고정 PyTorch digest 이미지를 사용하며 vLLM/model pull을 하지 않는다. 각 attempt 원래 승인60초, Job deadline≤60초; 총2attempt/4rank Job, 정상 후 취소를 직렬 실행한다. 내부 Credit1,000,000μC, 모든 계층 예산1,000,000μC, GPU-ms당1μC, attempt당 초기 hold180,000μC를 새 시험 DB에만 둔다. 두 rank 수치1.75/collective 결과·PodScheduled→terminal API 관측 원장·Credit/예약 반환을 대조한다. 실험용 API 관측 회계이며 독립 물리 반환 보장은 아니다.

## 정리·실패 보존

성공 시 제품의 Job/Pod/Service/PodGroup 정리를 먼저 확인한다. bootstrap 정리는 Job/Pod가 하나라도 있으면 거절한다. namespace UID 삭제/404 이후 생성한 ClusterRole/Binding·Queue만 UID 삭제하고15개 모두404 및 SA token401을 확인한 뒤 token 파일을 지운다. 해당 새 DB는 정지하고 결과와 함께 보존한다. 기존18DB는 시작/migration하지 않는다.

실제 제품 실행이 실패·Unknown이면 시험 API/worker/새 DB를 정지하고 원장·agent journal·scope 권한을 보존한다. Unknown hold를 강제 반환하거나 terminal finalizer를 제거하지 않는다. 실행 중 Job은 원래 deadline을 유지한다. local harness/개발 호스트 장애의 독립 정리 보장은 없으며 scope.json의 생성/불확실 intent·UID로 조사한다. namespace 정리 실패 시 이후 권한/Queue 삭제를 중단한다. 과거 Unknown 작업은 이번 DB와 무관하며 변경하지 않는다.

rank0/rank1 장애·응답 유실/재시작·checkpoint/report/restore·독립 group 복구는 이 정상/취소 gate 뒤의 후속이다. 실제 실행 결과는 완료 후 별도 증거와 인계에 기록한다.

## 실제 첫 실행의 관측 문제와 수정 재시험

권한 전용 scope는27 SSAR·4실제 요청을 통과하고15개 자원404·token401로 정리됐다. 첫 GPU scope(tag5219b012ab)의 정상 시도는 rank0 Job만 생성된 뒤 관측 충돌로 rank1 생성이 중단됐다. rank0 Pod는 노드 미배치 상태로 deadline/삭제 대기에 들어갔고 수용 timeout이 났다. workload `2beaf7a0-a7c5-43bc-a623-a95dbcd0bffa`, attempt `258b2fc4-d92e-4aae-ab17-64c3ccb6995a`의 Unknown/예약·hold와 Job/Pod/Service/PodGroup·scope 권한 및 새 DB를 보존한다. GPU 미배치 관측을 강제 반환 근거로 사용하지 않는다.

코드 검토에서 Pod metadata finalizer 배열의 완전 일치 비교가 native Job controller의 `batch.kubernetes.io/job-tracking`과 양립하지 않음을 확인하고 같은 rank1 생성 차단을 자동 시험으로 재현했다. 첫 충돌 순간의 원본 API 응답은 보존되지 않았으므로 당시 원인의 직접 증명과 재현을 구분한다. 후속 GET에서는 controller tracking finalizer가 사라진 상태였다. [Kubernetes Job tracking 공식 계약](https://kubernetes.io/docs/concepts/workloads/controllers/job/#job-tracking-with-finalizers)에 맞춰 순서와 controller 소유 finalizer의 추가/제거만 허용한다. 플랫폼 증거 finalizer 누락·중복·외부 finalizer 및 UID/owner/annotation/security 불일치는 계속 거절한다.

수정 재시험 plan은 `.local/serving-v052/gpu-fixed/plan.json`, tag5219c012ab, hash `7ef3fb0ce78339a30e30e0733263ffe90b14672e60259ac8ae5882355cbd206d`이다. 동일15개 scope·GPU2·attempt60초·정상/취소2개·새 DB/내부 Credit1,000,000μC로 재검증한다. 첫 scope를 재사용하거나 deadline/hold를 갱신하지 않는다. 전체 제출 상한은 첫 실패1+수정2attempt이며, 첫 Job1개와 후속 최대4Job을 구분해 기록한다. 첫 실패 scope를 완료/정리로 표시하지 않는다.

수정 후 정상 학습은 양 rank weights1.75·11,000GPU-ms/μC와 정리를 통과했다. 뒤이은 취소 시도는 ServiceList 항목의 apiVersion/kind 생략을 SpecConflict로 해석한 inventory quarantine 때문에 시작 전에 만료됐다. 실제 저장한 core ServiceList 항목은 metadata/spec/status만 갖는다. 알려진 `/api/v1/namespaces/.../services` endpoint에서 생략된 타입 정보만 보충하고 명시된 잘못된 kind/version은 거절하도록 수정했다. 정상 Job의 UID/spec 검증은 완화하지 않는다.

`resume-cancel --retry-key list-fixed`는 동일 tag5219c012ab의15개 UID·기존 plan·현재 권한/자원 여유를 재확인한다. 새 inventory가 issues0인 경우에만 기존 공개 local quarantine review 절차로 해제 기록을 남긴다. 기존 cancel이 Finished/ReleaseVerified/StartWindowExpired/사용량0/Job0/Pod0임을 요구하고 원본을 cancel-start-window-result.json에 보존한다. 새 idempotency key로 취소 시도1개만 추가한다. 같은 DB/기존 Credit 잔액을 사용하며 새 scope/예산/권한을 추가하지 않는다. 이로써 총 제출은4attempt, 실제 Job 상한은 여전히5개(최초미배치1+정상2+취소2)다. 최초 Unknown attempt는 이 재개 대상이 아니다.
