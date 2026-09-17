# 지정 테스트 클러스터 개발·배치 상세 설계

설계 v0.2 / 2026-09-16 / 상태: 검토용. 사용자가 test_cluster.yaml의 클러스터를 향후 개발·검증 대상으로 확정했다. **설계 검토 후 구현** 순서를 적용한다. 다음 내용은 배치 제안이며 리소스 생성·설치·노드 변경을 수행하지 않았다.

## 1. 대상과 현재 기준

개발 소스와 문서는 `/home/san/backup/gpu_platform`에서 관리한다. 실제 Kubernetes 통합·GPU 검증은 첨부 kubeconfig의 `local` context에서 수행한다. 기본 KUBECONFIG의 다른 1.33 클러스터를 암묵 사용하지 않는다. kubeconfig 파일명/context명만 영구 cluster ID로 사용하지 않고 최초 등록 시 API endpoint/CA fingerprint와 cluster 식별 증거(예: kube-system namespace UID)를 결합해 저장한다. 2026-09-17 추가 식별값과 TLS 설정을 수집했다. 값과 관측 시각은 [CPU 통합 준비](cpu-integration-preparation.md)에 기록했다. 매 변경 전 대상 cluster ID와 namespace를 preflight로 비교한다.

최신 노드 Ready/arch/GPU allocatable 증거는 [CPU 통합 준비](cpu-integration-preparation.md)의 2026-09-17 재확인이다. 아래 GPU 모델과 나머지 항목은 [환경 조사](environment.md)의 2026-09-16T13:10:52Z 이력을 포함한다. 이번 설계 갱신에서 새 GPU 시험을 실행한 것은 아니다.

| 노드 | 확인된 상태 | 제안 역할 | 미확인/제약 |
|---|---|---|---|
| spark-6bd6 | arm64, GB10, Ready, GPU capacity/allocatable 1/1 | arm64 단일 GPU 및 혼합 2노드 시험 후보 | 사용 중 GPU/CPU/RAM, 학습 이미지·runtime 호환 |
| workstation1 | amd64, TITAN RTX, Ready, GPU capacity/allocatable 1/1, taint 없음 | amd64 단일 GPU 및 혼합 2노드 시험 후보 | 실제 가용량, 모델별 dtype/kernel 지원 |
| workstation2 | amd64, Ready, GPU resource 미표시, cordoned | 현 단계 배치 대상에서 제외 | cordon 이유·전용 관리 노드 사용 가능 여부 |

노드 Ready와 allocatable은 관측 시점의 API 상태다. GPU 2개의 미사용·시험 예약을 증명하지 않는다. 서로 다른 GPU의 성능/VRAM/명령어 지원이 같다고 가정하지 않는다. 개발 호스트가 이 노드 중 하나인지도 별도 사실이다.

## 2. 환경별 배포 경계

| 환경 | 배포 내용 | 목적·가용성 경계 |
|---|---|---|
| D0 개발 호스트 | 격리 Python, PostgreSQL, API/worker, fake runtime, CLI/SDK | GPU 없이 transaction/API 개발. 로컬 Docker daemon 접근은 아직 미확인 |
| D1 지정 cluster의 제어 namespace | API/worker, agent, 정책 admission, 접근 gateway, 시험 DB/관측 adapter | 실제 K8s 통합. host의 임시 API 주소에 agent가 의존하지 않도록 같은 cluster Service 사용 |
| D2 프로젝트 시험 namespace | Job/TrainJob, dataset/checkpoint 참조, reporting endpoint | CPU→단일 GPU→2노드 순. 프로젝트 외 직접 제출 금지 |
| D3 serving 시험 namespace | 모델 replica group, 내부 endpoint, gateway route | 학습 수명과 분리, 최소 용량 예약·drain 시험 |

D0가 원격 cluster 실행을 대체하지 않는다. D1 시험용 제어 서비스는 CPU만 요청하고 GPU node의 일부 CPU/RAM을 소비할 수 있지만 학습 한도와 관리 서비스 예비 용량을 분리한다. 전용 관리 노드가 없는 현재 구성에서는 한 노드 상실에 대한 HA를 보장하지 않는다. workstation2의 uncordon을 설계의 숨은 선행으로 두지 않는다. 배치 불가 시 전용 관리 자원 확보 또는 시험 단계 축소를 기록한다.

동일 cluster에 제어/실행이 있어도 DB 장애·API 단절·agent 단절·K8s API 단절을 각각 별도 시험한다. 연구 프로세스와 API/DB를 한 Pod에 넣지 않는다. 개발 호스트의 이미지 build/registry push 경로는 registry와 multi-arch builder를 확보한 뒤 정한다.

## 3. namespace·서비스 계정·권한

아래 이름은 충돌 확인 전의 제안값이다. default나 기존 시스템 namespace에 사용자 작업을 추가하지 않는다. 프로젝트 하나는 초기 cluster 안에서 고유 execution namespace 하나를 갖는다.

| 제안 namespace / 신원 | 소유 자원·허용 행위 | 금지/분리 |
|---|---|---|
| gpu-platform-dev-system / api | API·DB 연결·public/agent transport | 원격 관리자 kubeconfig mount 금지, 기본 Kubernetes token automount=false |
| gpu-platform-dev-system / worker | DB outbox·policy/ledger·명령 전달 | 사용자 token/노드 직접 접근 불필요 |
| gpu-platform-dev-system / agent-execution | 프로젝트 namespace의 Execution·실행 객체·event 관측/변경 | Secret 일괄 list/watch·임의 namespace 변경·노드 root 금지 |
| gpu-platform-dev-system / admission | 최신 Execution/grant 읽기, owner chain/spec 검증 | 사용자 제출을 대리 실행하지 않음, 범위 밖 namespace webhook 제외 |
| gpu-platform-dev-system / access-gateway | 승인된 프로젝트 조회·로그 upstream | 실행 객체 write·RBAC bind/escalate·관리자 impersonation 금지 |
| gpu-platform-dev-p-<id> / workload | 지정 데이터/checkpoint 접근·attempt 보고 | K8s API 호출 기본 없음, API admin/agent credential 제공 금지 |
| gpu-platform-dev-serving-<id> / serving | 모델 읽기·서비스 건강 보고 | 임의 모델/secret/학습 namespace 접근 금지 |
| 인프라 bootstrap 역할 | 자체 CRD·webhook·최소 ClusterRole·선택 엔진 설치 | 일상 API/agent 신원과 별도, 종료 후 지속 사용 안 함 |

노드 inventory는 읽기 권한으로 분리한다. 노드 quarantine이 필요하면 별도 위임 node-policy controller/운영 역할이 담당한다. 프로젝트 agent에 광범위 nodes patch 권한을 섞지 않는다. Agent가 선택된 namespace 밖을 볼 수 없더라도 이름/UID 충돌은 조회 허용 범위에서 실패 처리하며 권한을 자동 확대하지 않는다.

## 4. 학습·추론 네트워크

| 발신 → 수신 | 목적 | 제안 제한 |
|---|---|---|
| CLI/선택 UI → API | 로그인/정책/작업/usage | HTTPS, 내부 DNS/TLS endpoint, 요청별 권한 |
| kubectl → 접근 gateway | UR-01 허용 조회 | 별도 audience, 승인된 route·namespace·객체만 |
| API/worker → DB | transaction/outbox/원장 | 제어 namespace·DB 신원만; TLS/credential 참조 |
| agent → API | 명령 pull/관측/report forward | cluster identity; 사용자 workload 경로와 rate limit 분리 |
| agent/admission → Kubernetes API | 실제 실행·검증 | 최소 RBAC, 기존 ServiceAccount trust 사용 |
| rank ↔ 같은 attempt의 rank | rendezvous/collective | 승인된 attempt UID label 집합과 runtime별 검증 포트 정책 |
| workload → report receiver | 진행·checkpoint 응답 | attempt-scoped token; 다른 workload/agent API 거절 |
| workload/serving → storage | 승인 version 읽기·attempt staging 쓰기 | dataset 읽기/결과 prefix 쓰기 범위 분리 |
| serving gateway → Ready group | 요청 처리 | 모델 revision·준비 확인 후 내부 통신 |

DNS 및 registry/image pull, storage의 node 측 통신도 별도 의존성이다. Pod NetworkPolicy만으로 node image pull이나 모든 파일 접근을 통제했다고 하지 않는다. NVIDIA collective에 필요한 통신 포트는 실제 runtime/transport를 선택해 고정한다. 임의 단일 rendezvous 포트만 열어 전체 NCCL 통신이 된다고 가정하지 않는다. 인터넷 노출·NodePort·hostNetwork는 초기 기본값이 아니다.

CNI는 기존 Canal 구성을 재사용하는 후보이며 NetworkPolicy 강제 여부는 허용/거절 테스트로 검증한다. TLS hostname·CA·인증서 회전·내부 registry는 미확정 입력이다. 이 값을 알 수 없어도 API/DB 계약 개발은 독립 진행할 수 있다.

## 5. GPU pool·queue·혼합 노드

제품 pool 모델은 기본적으로 `gb10-arm64`, `titan-rtx-amd64`를 구분한다. 각 pool의 실제 selector는 확인된 node UID/운영자 label과 함께 고정하고 hostname 문자열만 신뢰하지 않는다. 모델/아키텍처/VRAM/dtype/runtime capability는 각각 필드로 둔다. ‘GPU 2개’를 요청했다고 임의로 다른 GPU로 대체하지 않는다.

Kueue ResourceFlavor가 node labels/selector와 연결된다는 공식 개념을 사용한다. 서로 다른 모델의 flavor 2개를 선언하는 것만으로 하나의 동일 PodSet이 자동으로 각 flavor에 분산된다고 가정하지 않는다. [Kueue ResourceFlavor](https://kueue.sigs.k8s.io/docs/concepts/resource_flavor/)

혼합 2노드 PoC는 별도 `mixed-gpu-test` placement profile을 제안한다. 이는 세 번째 물리 용량을 추가하는 pool이 아니라 **동일 두 GPU의 합집합 view**다. 다음 두 구현 대안을 순서대로 평가한다.

1. 동일 multi-arch OCI image index와 하나의 검증 runtime을 두 노드에서 사용할 수 있다면, GPU 모델/arch 단일 selector를 주입하지 않는 시험 flavor와 필수 distinct-host 배치를 사용한다. 2 rank×1 GPU, 두 node UID를 결과에 기록한다.
2. 노드별 image/runtime spec이 필요하면 template에 rank group별 고정 image/selector를 표현할 수 있는 Trainer/JobSet adapter를 검증한다. 임의 raw Pod patch를 사용자에게 노출하지 않는다. 선택 조합이 이를 표현하지 못하면 지원 불가로 보고하고 시험 runtime/노드를 변경한다.

두 대안 모두 collective/학습/checkpoint 증거 전 capability=false다. 필수 distinct-host 배치를 affinity/TAS 중 어떤 메커니즘으로 표현할지는 설치 버전의 지원 조합으로 고정한다. topology 필수 조건을 선호 조건으로 조용히 낮추지 않는다. [Kueue TAS](https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/)

동일 물리 GPU가 model pool과 mixed view에 중복 포함되므로 동시 quota/budget 검사는 공통 physical capacity domain에도 적용한다. Kueue queue/flavor별 quota를 각각 1+1+2로 배정해 4 GPU처럼 승인하면 안 된다. 초기 시험은 mixed profile과 단일 노드 GPU 시험을 상호 배타적인 **시험 실행 창**으로 사용하고, 제품의 일반 다중 pool은 중복 없는 node/device membership 또는 공통 상위 capacity cap을 강제한다.

학습 gang 두 개 GPU를 쓰는 동안 전용 serving 최소 용량도 동시에 두 GPU에서 만족할 수 없다. serving 경쟁 시험은 1 GPU serving+1 GPU 단일 학습으로 먼저 수행한다. 2노드 gang+GPU serving 최소 용량의 동시 실측은 추가 자원 또는 별도 시험 구성 없이는 수행 불가로 기록한다. 분산 serving 1그룹이 두 GPU를 모두 쓰면 무중단 그룹 교체도 추가 용량이 필요하다.

## 6. 이미지·학습 runtime

API/worker/client/SDK는 GPU 라이브러리를 강제하지 않는다. 제어 이미지와 학습/serving 이미지를 분리한다. arm64/amd64 OCI index와 arch별 child digest, Python/framework/CUDA/NCCL 버전을 재현 기록에 저장한다. 같은 image tag만 같다고 동일 실행 환경으로 판단하지 않는다. multi-architecture image 선택 메커니즘은 Kubernetes 이미지 문서를 참고하며 모델/통신 호환은 별도 검증한다. [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/)

테스트 학습은 작은 합성 데이터, 고정 world size=2, 기본 DDP, 각 rank 1 GPU로 제안한다. 지원 dtype·연산·global batch·seed·허용 수치 오차를 두 장비에서 공통으로 검증한다. GB10 전용 kernel/최신 정밀도 기능이 TITAN에서도 된다고 가정하지 않는다. driver label의 CUDA 숫자를 training image runtime 버전으로 복사하지 않는다. NCCL/네트워크가 미확인인 동안 CPU collective 결과를 GPU 지원으로 대체하지 않는다.

## 7. 저장소·DB·자산

| 데이터 | 제안 저장·소유 | 실패/삭제 규칙 |
|---|---|---|
| 업무 DB·outbox·원장 | D0 격리 PostgreSQL; D1 전용 DB/PVC 또는 승인된 외부 DB | DB의 동시 active writer 단일 소유, 백업/복원 전 신규 dispatch 차단 |
| agent 미전송 필수 이벤트 | cluster 로컬 내구 spool(PVC 또는 검증 저장) | ACK 후 GC, 초과 시 신규 admission 보류; 메모리-only 금지 |
| 데이터/이미지 캐시 | immutable digest + 프로젝트 접근 참조 | 권한/버전 재검사, cross-project 무조건 공유 금지 |
| checkpoint/artifact | attempt/epoch별 staging + immutable published manifest | 검증/commit 전 미공개, 이전 writer overwrite 차단 |
| logs/metrics | 제한된 관측 backend | 원장 대체 금지, 필수 보고와 부하 분리 |

Longhorn StorageClass가 있다는 사실만으로 multi-node RWX checkpoint가 준비된 것은 아니다. Longhorn RWX는 share-manager/NFS 의존성을 갖는 구조이므로 설치 버전·NFS client·두 arch 접근·장애 시 mount/권한/완료 의미를 확인해야 한다. 이번에 확인한 공식 문서는 1.12.1로 리다이렉트되었으며 현 설치 버전 확인 결과가 아니다. [Longhorn RWX](https://longhorn.io/docs/1.12.1/nodes-and-volumes/volumes/rwx-volumes/)

우선 경로는 검증된 공유 PVC 또는 승인 object store 중 하나를 선정하는 것이다. RWO 볼륨을 임의로 두 노드가 동시에 쓸 수 있다고 가정하지 않는다. D1 단일 DB/볼륨은 시험용이며 HA/RPO/RTO 인증이 아니다. 동일 cluster의 DB와 artifact가 같이 사라지는 장애를 복구하려면 별도 장애 영역의 backup이 필요하고 위치는 ENV-11에서 결정한다.

artifact path 논리 규칙: `tenant/project/workload/attempt/epoch/checkpoint-id/{staging,published}`. 사용자 입력을 경로로 직접 결합하지 않고 서버 ID로 해석한다. 쓰기 credential은 자신의 staging prefix만, 완료 manifest publish는 검증자만 가능하다. 이 prefix는 실제 bucket/파일시스템 생성 명령이 아니다.

## 8. 설치 변경 묶음과 순서

| 묶음 | 후속 변경 | 사전 검토·복구 경계 |
|---|---|---|
| D-01 앱 격리 | 제안 namespace, 제한 RBAC/NetworkPolicy, 설정·TLS 참조 | 정확한 name/target/CPU/RAM/PVC 요구·삭제 보존 목록 |
| D-02 제어 서비스 | DB migration, API/worker, agent, 자체 Execution CRD·admission | CRD conversion/기존 객체 충돌·startup fail-closed·rollback |
| D-03 학습 엔진 | 호환 Kueue/Trainer/JobSet 버전 묶음과 runtime | cluster-scoped 변경 영향, 기존 controller와 충돌·중단 방법 |
| D-04 사용자 접근 | gateway/신원 연동·AccessLease·exec client | 첨부 관리자 token 재배포 금지, 회수 시험·감사 |
| D-05 실제 workload | CPU→단일 GPU→혼합 2노드→serving | namespace·자원·실행시간/총 GPU-hour·clean-up 증거 |

기존 RKE2/GPU Operator/driver/CNI/CSI/Longhorn/Rancher를 제품 chart가 설치·교체·업그레이드하지 않는다. exact versions·chart rendering·권한 diff·영향·되돌림을 문서로 검토한 뒤 해당 단계에 진행한다. 테스트 클러스터 지정은 지속적 개발 대상 선택이며, 임의 기존 workload 종료/노드 uncordon/시스템 변경 지시는 아니다.

## 9. 시작 시 확인할 입력

개발 대상 cluster는 확정되어 다시 물을 필요가 없다. 아직 필요한 값은 시험 namespace 이름/격리 범위, 제어 서비스 CPU/RAM/PVC 위치, IdP/gateway DNS/TLS, registry·image build 경로, checkpoint storage, GPU 시험 최대시간/예산, 설치 변경 범위다. [설계 검토표](design-review.md)는 각 항목이 **로컬 구현·K8s 통합·GPU PoC·운영 출시 중 어느 단계**를 막는지 구분한다. 답이 없어도 독립적인 문서/계약 설계를 계속할 수 있다.
