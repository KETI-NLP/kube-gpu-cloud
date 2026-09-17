# v0.8 지정 클러스터 CPU 통합 검증

2026-09-17. 기반 commit `6c41598`에서 실제 CPU 시험을 진행하며 발견한 두 결함을 수정했다. **API/CLI 제출 → 실제 Job 정상 완료·취소 → 정산·예약 반환 → UID 기반 정리가 수정본에서 통과했다.** 생성 응답 유실 후 같은 Job UID로 복구하는 것도 확인했다. GPU·멀티노드·운영 환경의 수용 완료는 아니다. 기계 판독 증거는 [시험 기록 JSON](../evidence/cpu-cluster-2026-09-17.json)에 있다.

## 환경과 실행 범위

개발 호스트는 기존 `san-Precision-5820-Tower`, Python 3.12.10이다. API/worker/CLI와 agent journal은 개발 호스트, CPU 컨테이너는 테스트 클러스터 `workstation1`에서 실행했다. 별도 `.local/cpu-live/postgres`의 PostgreSQL 16.2를 사용했고 기존 `.local/postgres` 데이터는 변경하지 않았다. UI 없이 진행했다.

첨부 `test_cluster.yaml`의 `local` context를 명시했다. 관리자 credential은 bootstrap/조사/시험 환경 정리에만 메모리에서 사용하고 runtime에 복사하지 않았다. 실행 agent는 900초 TokenRequest로 발급한 owner-only SA token 파일을 사용했다.

| 항목 | 확인한 값 |
|---|---|
| kube-system UID | `6ed4093c-ef08-4bab-947c-d60283ac91d1` |
| Rancher endpoint | `https://rancher.10.1.92.12.sslip.io/k8s/clusters/local` |
| Rancher CA SHA-256 | `72bdf0d8d933bd9e07df69b3399ff589b0c133c47a23df21c58a1045e86b23e3` |
| 직접 API | Kubernetes Endpoints에서 확인한 `https://10.1.92.12:6443` |
| 직접 CA SHA-256 | `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86` |
| 실행 node | workstation1 / UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2` / amd64 / `v1.35.5+rke2r2` |
| 시작 전 상태 | Ready, schedulable, taint 없음. allocatable CPU16, memory65561020Ki. 요청량 CPU2625m/메모리410Mi |
| 이미지 | `docker.io/library/python@sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef` |
| 이미지 근거 | 공식 Python 3.12-slim-bookworm의 linux/amd64 manifest, Python3.12.14. registry digest 검증과 실제 Pod imageID 일치 |

SA는 Rancher·직접 API 모두 SelfSubjectReview에서 정확한 namespace의 `agent-execution`으로 인증됐다. 실제 Job 전송은 직접 API/해당 CA를 사용했다. 두 경로의 CA는 서로 다르다. token audience는 TokenRequest의 빈 audiences로 서버 기본값을 사용했다. 만료 시각은 서버 응답으로 기록했으며, 실제 시간 만료 시험이나 자동 회전 구현은 아니다.

첫 namespace는 `gpu-platform-dev-p-cpu`(UID `be20e7f9-564c-49b1-9aa6-27d7428e6d3d`), 수정본 재시험은 별도 project의 `gpu-platform-dev-p-cpu-retained`(UID `2ab843c4-61bc-48af-a8ff-6dc004b91071`)다. 같은 namespace에 두 project agent를 등록하는 시도는 AgentBindingConflict로 거절됐고 기존 binding을 변경하지 않았다. 보류 예약을 남긴 상태에서도 중앙 physical CPU cap500m/512Mi를 공유했다.

실제 Job은 총 5개, 순차 실행, GPU0/각250m CPU·256Mi RAM/최대60초였다. 첫 할당 03:05:00Z부터 마지막 시험 정리 03:13:57Z까지 10분 검증 창 안에서 수행했다. 두 namespace 각각 quota2 Pods/500m/512Mi/GPU0와 LimitRange, restricted PSA, default-deny NetworkPolicy를 적용했다. 다른 기존 workload와 node 설정은 변경하지 않았다.

## 실제 결과와 발견한 결함

| 사례 / workload ID 앞부분 | 결과 | 회계·정리 |
|---|---|---|
| 최초 실행 `8befe430` | Kubernetes에서는 정상 완료. 수신 전 관측 시각 오류로 worker 중단; 재시작 때 시작창 만료 Stop이 먼저 적용되어 플랫폼 결과 Cancelled | 실제 scheduled→finished 28초, CPU7,000,000 millicore-ms. ReleaseVerified 후 정리 |
| 시각 수정 후 정상 완료 `6efbf37f` | Running → Finished/Succeeded | 21초, CPU5,250,000 millicore-ms. 예약0·Job/Pod0 |
| 수정 전 취소 `be7a9e87` | Job controller가 Pod를 삭제해 종료 시각 유실. Stopping/Unknown/ReleaseUnknown | CPU250m·256Mi 예약과 open interval 유지. 자동 반환·최종 원장 생성 없음 |
| 증거 보존 수정 후 취소 `0a6333bf` | Running → Stopping → Finished/Cancelled | 9초, CPU2,250,000 millicore-ms. terminal Pod exit137, 예약0·Job/Pod0 |
| 생성 응답 유실 `df6c9e41` | 실제 POST 성공 직후 응답을 버리고 worker 재시작, journal 재열기. 동일 Job UID를 GET으로 복구 → Succeeded | 성공한 create 정확히1회, 22초, CPU5,500,000 millicore-ms. 예약0·Job/Pod0 |

각 제출을 같은 idempotency key로 재전송해 동일 결과를 확인했다. API·worker·CLI는 별도 프로세스다. 이 실제 시험의 agent는 제품 `CpuJournal`/`cycle`/`Transport`를 harness에서 호출하고 매 cycle journal을 닫고 다시 열었다. 실제 Job 경로에서 독립 agent OS 프로세스를 kill한 시험은 아니다. 별도 agent 프로세스 재시작은 기존 로컬 simulator 시험 증거와 구분한다. 생성 응답 유실은 실제 Kubernetes create 응답을 받은 transport wrapper가 TimeoutError를 발생시키는 주입이며 실제 네트워크 패킷 차단은 아니다.

확정 원장 4행의 합은 CPU20,000,000 millicore-ms, memory21,474,836,480,000 byte-ms, GPU0ms다. 이는 250m·256Mi의 할당 시간100초 합계이며 CPU 실제 utilization이 아니다. 최초 취소의 미확정 interval은 이 합계에 포함하지 않는다. 그 provisional 시간은 조회 시 계속 증가하므로 실제 실행시간이나 확정 과금으로 해석하면 안 된다.

### 관측 시각 수정

`CpuJobs.reconcile` 호출 전에 agent clock을 읽으면 HTTP 왕복 중 새로 생긴 PodScheduled/finishedAt보다 observed_at이 앞설 수 있었다. 실제 회계 검증이 InvalidAllocationEvidence로 중단됐다. [CpuJournal](../../packages/agent/src/gpu_platform_agent/cpu_journal.py)은 원격 I/O가 끝난 뒤 로컬 clock을 다시 읽어 관측 시각을 기록한다. 원격 시각으로 로컬 관측 시각을 위조하거나 회계 검증을 완화하지 않는다. 생성 중 스케줄·조회 중 종료가 일어나는 [회귀 시험](../../tests/test_cpu_jobs.py)을 추가했다.

### 삭제 전 종료 증거 보존

v0.7은 cancellation deadline patch 뒤에도 terminal Pod가 남아 있을 것으로 가정했다. 실제 controller는 Pod를 삭제해 bounded relist가 종료 정보를 놓쳤다. 정상 완료만 수행하는 fixture가 이 차이를 드러내지 못했다.

새 Job의 Pod template에 `gpu-platform.dev/terminal-evidence` finalizer를 넣었다. agent는 해당 finalizer 존재도 확인한다. 삭제 요청은 kubelet 종료를 진행시키지만 객체는 증거를 확보할 때까지 남는다. **전체 terminal 증거를 journal에 commit → 플랫폼 관측/정산 → cleanup** 순서로 수행한다. cleanup은 저장한 전체 반환 증거, owner Job UID와 알려진 Pod UID, terminal 상태를 확인하고 UID/resourceVersion/finalizer 값의 JSON Patch test 뒤 자신의 finalizer 한 개만 제거한다. 다른 controller의 finalizer를 제거하지 않는다. 이후 Job을 UID 조건부 Foreground DELETE한다.

이미 full proof를 저장했고 부모 Job만 먼저 삭제된 경우에도 알려진 terminal Pod의 finalizer를 정리할 수 있다. 이 분기는 fixture로 검증했으며 실제 parent 선삭제 시험은 수행하지 않았다. 부모가 없어졌다는 사실만으로 반환을 승인하는 변경은 아니다. 기존 v0.7 Job/journal에는 finalizer를 소급 적용하지 않으며 이미 사라진 종료 증거도 복원하지 않는다.

[bootstrap Role](../../deploy/cpu-smoke-bootstrap.json)에 **자기 namespace pods/patch**를 추가했다. Kubernetes RBAC는 이를 finalizer 필드만으로 제한하지 않는다. 전용 namespace의 agent를 신뢰하는 첫 실험 경계이며 임의 사용자에게 주는 권한이 아니다. 잘못된 finalizer 제거·강제 삭제·노드 고립의 물리 종료 보장은 후속 gate다. finalizer는 데이터 보존 장치이며 프로세스를 직접 종료하거나 offline deadline을 집행하는 장치가 아니다.

## 권한과 격리 검증

첫 SA SelfSubjectAccessReview 13개에서 own Job create/patch/delete·Pod list 허용, 다른 namespace Job create·Secrets list·Pod create/exec·Role create·Node patch·다른 Node GET·impersonation·TokenRequest는 거절됐다. 실제 Secrets GET 403, 다른 namespace Job POST server dry-run 403도 확인했다. 수정본 SA의 자기 Pod PATCH는 실제 cleanup 성공으로 확인했다. 수정본 SA에 13개 전체 SSAR를 재수행한 것은 아니다.

restricted Pod의 서버 dry-run은 허용됐고 privileged/allowPrivilegeEscalation=true Pod는 **PodSecurity restricted:v1.35 403**으로 거절됐다. 수정 전 첫 dry-run은 필드 조합 검증 오류였으므로 PSA 증거에서 제외하고 유효한 조합으로 다시 검사했다. 실제 컨테이너 UID65532, read-only root, capabilities drop ALL, SA token 자동 마운트 없음, GPU request 없음과 pinned imageID를 Pod spec/status로 확인했다.

NetworkPolicy 객체 설치는 확인했지만 송수신 차단의 data plane 시험은 하지 않았다. CPU/RAM quota 초과 admission·실제 만료/회전·node partition·오프라인 deadline·독립 물리 반환·운영 TLS/OIDC는 미검증이다. `/capabilities`의 `cpu_job_adapter=experimental-cpu-smoke-tested`는 이 한정된 시험 이력을 뜻하고, 현재 접속된 임의 cluster의 readiness를 보증하지 않는다. `kubernetes/gpu_execution/offline_deadline=false`를 유지한다.

## 정리와 보류 항목

수정본 두 Job은 제품 cleanup으로 자신의 finalizer를 제거하고 Job/Pod0을 재조회했다. 최초 정상 완료 두 Job도 검증된 종료 증거로 정리했다. 최초 취소 Job은 API의 Failed/active0/terminating0·빈 Pod 목록·동일 Ready node를 별도 보존한 뒤 **시험 환경 운영자 정리**로 해당 UID의 비활성 Job 객체만 제거했다. 이것을 제품 ReleaseVerified나 실제 종료 시각의 대체 증거로 사용하지 않았다.

이후 이번에 만든 bootstrap20개를 annotation/run ID와 UID/resourceVersion 조건부로 삭제했다. 03:14:25Z까지 두 namespace와 ClusterRole/Binding 부재, 두 SA token의 인증401, 로컬 SA token 파일 삭제를 확인했다. 클러스터에 시험 Job/Pod/namespace/권한을 남기지 않았다.

`.local/cpu-live`의 증거 DB·두 journal은 Git 제외 상태로 보존하고 PostgreSQL/API/worker를 중지했다. **alice의 실패 attempt `4148fac1-7f80-4ace-90aa-ef34338e09a3`는 Unknown 예약250m/256Mi로 남아 있다.** bob의 두 작업은 예약0이다. DB를 새로 초기화하거나 예약을 SQL로0으로 바꿔 성공한 것으로 만들지 않았다. 새 namespace를 만들더라도 기존 agent config의 namespace UID/hash를 덮어써 재사용하면 안 된다.

## 재현 자료와 검사

제품 실행 명령은 [CPU Job 계약](cpu-job-contract.md)의 준비·등록·제출·cleanup 순서다. 이번 세션의 일회성 조사/주입 harness는 Git 제외 `.local/cpu-live/{preflight,bootstrap,auth,security,run,run-retained,cleanup}.py`와 `retained-bootstrap/`에 보존했다. `run.py`는 최초 실패를 포함한 이력이며 지금 다시 실행하면 정리된 namespace/토큰과 충돌하므로 그대로 재실행하지 않는다. 새 UID/단기 token/프로젝트 binding 준비 뒤 시험해야 한다.

최종 회귀 **90 passed, 경고2개,85.95초**, ruff73파일·mypy58 source·OpenAPI snapshot·원본11 checksum/요구사항267행·문서 링크 검증을 통과했다. 최종 source에서 부모 Job 선삭제 cleanup 분기를 보완한 뒤 전체 회귀를 재실행했다. 해당 분기는 실제 cluster 재시험 없이 fixture 증거만 추가했다.

## 후속 티켓과 검증 기준

| 티켓 | 다음 구현 / 수용 기준 |
|---|---|
| T-08c 부분 완료 | 실제 제한 SA·이미지·정상 완료·취소·create 응답 유실·GC 증거 확보. 아래 미완료 gate를 통과하기 전 전체 완료 아님 |
| T-08d-1 관측 오류 격리 | 잘못된 시각/수량 증거가 worker 전체를 종료시키지 않고 해당 attempt만 격리; 다른 project 작업은 계속 진행, 예약 유지·감사/진단 reason 제공. clock skew·malformed evidence·복구 시험 |
| T-08d-2 미확정 회계 조사 | 위 실제 실패를 보존한 fixture로 조사·증거 첨부·권한 있는 결론/append-only 정정 모델을 설계. 자원 해제 판단과 누락된 사용량 정정을 분리하고 404/빈 목록만으로 자동 반환하지 않음 |
| T-08d-3 운영 안정성 | 실제 별도 agent crash/ACK 유실, API 단절·token 회전/만료·finalizer 중간 실패·노드 단절을 검증. 미스케줄/이미지 pull 실패의 반환 증거 모델, finalizer backlog 진단과 삭제 정책 포함 |
| T-08c 격리 잔여 | NetworkPolicy ingress/egress 실제 차단, RBAC 전체 재검증, quota 초과 admission, UID 변조/parent 삭제·cleanup 재시도·실제 deadline 시험 |
| 다음 GPU 단계 | 위 차단 결함 처리 뒤 별도 제한 GPU smoke → 실제 멀티노드 학습 → report/ETA/checkpoint → 추론·접근 lease/kubeconfig. GPU 예산/시간·이미지/통신 입력은 실행 전 사실 확인 |

기존 요구사항 267행은 보존한다. T-07/08/09, FR-03/07/14/15/34, AT-01/05/08/13에 대한 부분 증거이며 전체 요구의 수용 조건을 낮추지 않는다.

계약 근거: [Kubernetes v1.35 Job](https://v1-35.docs.kubernetes.io/docs/concepts/workloads/controllers/job/), [finalizer 수명](https://v1-35.docs.kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/), [ServiceAccount TokenRequest](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/), [공식 Python 이미지](https://hub.docker.com/_/python). 실제 관측과 설계 판단은 위에서 구분했다.
