# T-07/08 실제 CPU 통합 준비 — v0.6

2026-09-17. 이번 단계는 **지정 클러스터 읽기 전용 조사와 다음 구현의 수용 기준 작성**까지다. namespace/SA/Job/CRD를 생성하거나 기존 시스템·노드를 변경하지 않았다. 로컬 agent는 여전히 `local-simulated`이며 이 문서의 CPU backend는 미구현이다.


후속 v0.7: [CPU Job 계약](cpu-job-contract.md)에 CPU 모델/자연 완료/REST adapter 구현과 fixture 증거를 기록했다. 이번에도 설치·실제 Job 실행은 없었다. 2026-09-17T02:04:04Z에 endpoint/CA hash/kube-system UID·노드 UID/Ready/cordon/GPU·StorageClass·namespace 충돌을 읽기 전용 재확인했고 아래 값과 같았다. 요청 자원 제안은 현재 requests=limits=250m/256Mi로 구체화했다. 이전 표는 준비 시점 이력이다.

## 확인한 대상과 미확인 사실

개발 호스트는 `san-Precision-5820-Tower` / x86_64다. 실행 대상은 첨부 `test_cluster.yaml`의 명시적 `local` context이며 개발 호스트와 다르다. 자격 증명은 첨부 파일에서 읽었고 저장소에 복사하지 않았다. 기본 kubeconfig를 사용하지 않았다.

| 항목 | 이번 관측 |
|---|---|
| 식별/저장소/인가 관측 시각 | 2026-09-17T01:29:40Z (KST 10:29:40) |
| API endpoint | `https://rancher.10.1.92.12.sslip.io/k8s/clusters/local` |
| kube-system namespace UID | `6ed4093c-ef08-4bab-947c-d60283ac91d1` |
| kubeconfig CA bundle SHA-256 | `72bdf0d8d933bd9e07df69b3399ff589b0c133c47a23df21c58a1045e86b23e3` (번들 바이트 hash; leaf 인증서 fingerprint와 다름) |
| TLS 검증 우회 | false |
| 노드 kubelet | 아래 세 노드 모두 `v1.35.5+rke2r2` |
| spark-6bd6 | Ready, arm64, schedulable, GPU allocatable 1; UID `3b7cf6ae-2634-45f6-9296-55f72f24035e` |
| workstation1 | Ready, amd64, schedulable, GPU allocatable 1; UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2` |
| workstation2 | Ready, amd64, cordoned, GPU 미표시; UID `ac30ad63-82a6-4248-b35c-9f9a96446ba6` |
| 기존 제안 namespace 충돌 | `gpu-platform-dev-` 접두 namespace 없음 |
| StorageClass | `longhorn`, `longhorn-static`: provisioner `driver.longhorn.io`, binding `Immediate` |
| 첨부 credential의 권한 확인 | namespace create=yes, `gpu-platform-dev-project-a` namespace에서 Job create=yes; SelfSubjectAccessReview 조회만 수행 |

마지막 권한 확인은 **현재 첨부 credential**에 대한 응답이다. 아래 제안 SA나 `gpu-platform-dev-p-cpu`의 실제 격리 검증 결과가 아니다. GPU allocatable은 미사용/예약 가능 용량이 아니다. 이번에 GPU 모델/드라이버·사용량·노드 CPU 여유·CNI 정책 강제·CSI 내구성·registry/image pull을 재검증하지 않았다. 이전 모델/저장소 조사 이력은 [클러스터 배치 설계](test-cluster-development.md)에 남긴다.

변경 전에는 명시적 kubeconfig/context에서 endpoint/CA bundle hash/kube-system UID를 다시 비교한다. 불일치는 자동 등록 갱신 대신 조사한다. 노드 선택 시 UID와 Ready/schedulable/잔여 CPU·메모리를 다시 확인한다. CA 회전과 클러스터 재생성을 같은 사건으로 단정하지 않는다.

## 다음 구현 묶음과 완료 기준

| 묶음 | 구현 대상 | 수용 기준 |
|---|---|---|
| T-08a CPU 모델·backend port | CPU 전용 profile, GPU=0 입력/예약/회계/관측, backend 선택과 실제 execution_mode | 기존 fake profile과 기존 기록 의미 보존, GPU=0인데 CPU/RAM은 예약·정산, capability가 실제 지원 범위만 표시 |
| T-07b Kubernetes 경계 | 명시적 cluster binding, 제한 credential, Python Job adapter, immutable attempt/epoch/spec hash·Job/Pod UID 기록 | cluster 식별 불일치·동일 이름 다른 UID/spec는 거절; API timeout 뒤 GET/reconcile; 중앙 사용자에게 raw Pod spec/관리 credential 미노출 |
| T-08b CPU 수명·복구 | Prepare/Authorize/Stop, create 전후 journal, list/watch/relist, 자연 완료와 cancel | 늦은 create·중복 delivery·API/worker/agent 재시작에도 한 실행; Stop tombstone 이후 재생성 금지, 모든 child 관측·회계 중복 없음 |
| T-08c 실제 시험 | 아래 자원 범위와 제한 SA로 지정 cluster에 CPU Job만 실행 | allow/deny RBAC, 실제 start/end/UID·반환 증거, 단절 시 Unknown·quota 유지, cleanup 보고서와 credential 종료 |

현재 입력/관측 스키마는 GPU>=1인 fake 모델이다. `gpu=0`을 임의로 넣거나 실제 CPU 결과를 fake GPU 사용량으로 보고하면 안 된다. 실제 backend 구현과 capability/회계 확장이 먼저다. 자연 완료도 현재 Cancel/TimedOut과 다른 결과·정산 계약을 추가해야 한다.

## 첫 CPU 시험의 배치·자원 제안

이는 다음 구현용 **제안 상한**이며 실제 namespace나 확보된 용량이 아니다. 첫 시험에서는 API/DB/worker/agent를 개발 호스트의 loopback에 유지하고 agent의 제한 Kubernetes client만 원격 API를 호출한다. 개발 token을 cluster 서비스로 노출하지 않으므로 원격 agent TLS·운영 OIDC를 우회해 운영 배포한 것으로 해석하지 않는다. D1 cluster 제어 서비스 전체 설치는 별도다.

| 대상 | 제안 |
|---|---|
| 실행 namespace | `gpu-platform-dev-p-cpu`, 전용 project 하나. 기존 프로젝트/시스템 namespace 사용 없음 |
| 신원 | 해당 namespace의 `agent-execution` SA와 권한 없는 `workload` SA. bootstrap 신원과 실행 credential 분리 |
| Job | 동시 1개, completions/parallelism=1, backoffLimit=0, restartPolicy=Never |
| Pod resources | requests 100m CPU/128Mi RAM, limits 250m CPU/256Mi RAM, GPU 요청 없음 |
| namespace 상한 | requests.cpu 500m, limits.cpu 500m, requests.memory 512Mi, limits.memory 512Mi, pods 2, count/jobs.batch 2, requests.nvidia.com/gpu 0 |
| 시간 | 정상 작업 20초 목표, Job activeDeadlineSeconds 60, terminationGracePeriodSeconds 5; 1회 검증 창 10분. 초과 시 신규 작업 중지·증거 수집·cleanup |
| 배치 | 첫 시험은 재확인한 workstation1/amd64 하나. workstation2 uncordon·GPU node label 변경 없음. arm64 검증은 후속 별도 실행 |
| 이미지 | 승인 registry의 immutable digest와 arch 기록 필요. 정확한 image/digest·pull 접근은 아직 미확인. placeholder/tag로 시험 완료를 주장하지 않음 |
| workload 보안 | non-root, readOnlyRootFilesystem, allowPrivilegeEscalation=false, capabilities drop ALL, seccomp RuntimeDefault, SA token automount=false. hostPath/hostNetwork/privileged 없음 |
| 저장 | 첫 CPU 작업은 dataset/PVC 불필요. journal은 개발 호스트 owner-only 저장. CSI 이전/HA 내구성을 검증한 것으로 처리하지 않음 |

Job의 `suspend`와 `activeDeadlineSeconds`는 Kubernetes가 제공하는 제어다. suspend/resume 시 시작 시각이 재설정될 수 있으므로 플랫폼의 절대 deadline은 durable grant로 별도 보존한다. 이 필드만으로 노드 단절 중 프로세스의 물리 종료를 증명하지 않는다. [Kubernetes v1.35 Jobs](https://v1-35.docs.kubernetes.io/docs/concepts/workloads/controllers/job/)

## 최소 RBAC와 통신

bootstrap은 전용 namespace/SA/Role/RoleBinding/ResourceQuota/LimitRange/NetworkPolicy를 만들되 실행 신원에 그 권한을 남기지 않는다. cluster-scoped CRD/webhook·Kueue·Trainer 설치는 이 첫 CPU adapter 시험 묶음에 포함하지 않는다. 따라서 T-07의 production admission/우회 방지 완료를 선언하지 않는다.

| agent-execution의 namespace Role | verbs / 목적 |
|---|---|
| batch/jobs | get,list,watch,create,patch,delete / 고정 template 생성·관측·종료 |
| core/pods | get,list,watch / 소유 Job UID의 실제 child 증거 |
| core/pods/log | get / 제한된 CPU 시험 로그 |
| core/events | get,list,watch / 진단 |

Secret/SA token 발급/RBAC 쓰기·bind·escalate/impersonate·nodes 변경·pods exec·임의 Pod create를 agent에 주지 않는다. Job create만으로도 Pod template 위험이 있으므로 전용 시험 namespace, 고정 template, 비특권 정책, API 입력 차단을 함께 적용한다. namespace Role은 해당 namespace 범위의 권한이며 label 기반 객체 소유권 검사는 adapter가 별도로 수행한다. [Kubernetes v1.35 RBAC](https://v1-35.docs.kubernetes.io/docs/reference/access-authn-authz/rbac/)

실행 credential은 이 SA에 제한된 단기 credential 파일을 개발 호스트 owner-only 경로로 받는 흐름을 구체화한다. Rancher 경유 endpoint가 해당 credential을 받아들이는지, 직접 API endpoint가 필요한지, audience/만료/회전과 네트워크 경로는 **미확인**이다. 첨부 관리자 credential을 agent의 상시 credential로 복사하는 것으로 해결하지 않는다. 사용자별 AccessLease/kubeconfig 제품 기능과 이 bootstrap용 credential은 별도다.

workload namespace의 network 기본은 ingress/egress deny다. 첫 합성 CPU 작업은 외부 통신이 필요 없다. CNI가 실제 차단하는지는 별도 시험한다. 이미지 pull은 node 경로이며 Pod 정책의 통과로 증명되지 않는다. API/worker/agent는 개발 호스트에 있으므로 cluster NodePort/Ingress를 만들 필요가 없다.

## 실행·장애·정리 검증

1. 실행 전 노드/cluster 식별, 리소스 여유, namespace 충돌·RBAC diff, image digest, SA endpoint/만료를 기록한다. 제한 SA로 허용 verbs와 다른 namespace·Secret·exec·RBAC 쓰기 거절을 모두 시험한다.
2. API 제출 → 중앙 quota/grant → journal intent → Job create → 실제 Job/Pod UID 확보 → start/end 관측 → 자연 완료/정산 경로를 검증한다. CPU 요청만 있을 때 GPU 회계는 0이다.
3. create 응답 유실, Stop 먼저/늦은 Authorize, API/worker/agent restart, watch 만료 후 relist를 주입한다. journal commit과 Kubernetes 효과는 원자 transaction이 아니므로 관측으로 결과를 확인한다. 모의 SQLite 원자성 결과를 재사용하지 않는다.
4. 취소는 소유 Job UID와 삭제 precondition을 사용한다. Job controller의 재생성 가능성을 막고 모든 알려진/재조회한 Pod UID가 종료·회수됐는지 확인한다. Job DELETE/404 또는 label 목록이 비었다는 사실만으로 물리 반환을 확정하지 않는다. node/API 단절 시 Unknown과 reservation을 유지한다.
5. 종료 시 해당 시험 run의 소유 UID만 정리한다. 삭제 전 로그/관측/원장을 보존하고 Jobs/Pods 잔여·quota 차감·중복 정산 없음·credential 만료/회수를 기록한다. namespace 전체 삭제는 자신이 새로 만든 전용 namespace와 잔여 목록을 확인한 뒤 수행한다. 기존 시스템/다른 사용자 작업을 지우지 않는다.

완료 보고서는 cluster 식별·코드 commit·image digest·자원/시간·UID·장애별 결과·미해제 자원을 담는다. CPU 통합 통과는 GPU/멀티노드/독립 deadline/PVC HA 지원 증거가 아니다. 이후 단일 GPU → 혼합 2노드 학습 → reporting/ETA/checkpoint → 추론·접근 lease 순으로 기존 [구현 계획](implementation-plan.md)과 [실제 PoC 계획](poc-plan.md)의 gate를 이어간다.
