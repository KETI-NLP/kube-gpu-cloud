# 호환성과 지원 판정

v0.2 / 2026-09-16. 기준 cluster는 사용자가 확정한 test_cluster.yaml/local이며 최초 기본 context의 1.33 cluster는 대상이 아니다. 관측된 설치값, 공식 문서의 기능 설명, 우리 검증 결과를 구분한다. **제품 지원으로 검증된 조합은 아직 0개**다. latest/main 문서를 릴리스 pin으로 취급하지 않는다.

| 구성요소 | 관측/근거 | 설계 후보와 확정 gate |
|---|---|---|
| 서버 Python | 개발 호스트 3.12.10 | 서버/worker/agent 3.12 계열 우선. patch·image digest는 T-01 lock 때 보안/호환 재확인 |
| FastAPI/Pydantic/Uvicorn | FastAPI/Uvicorn 미발견, Pydantic 2.12.4 로컬 | FastAPI + Pydantic v2, 생성 OpenAPI/client roundtrip 검증 후 exact lock |
| DB/ORM/migration | 로컬 SQLAlchemy 2.0.23, Alembic 1.18.4, psycopg 3.3.4; DB server 미확인 | PostgreSQL 단일 업무 DB, SQLAlchemy 2.x/Alembic, psycopg async 후보; 같은 session 병렬 공유 금지 |
| 큐 | 설치 없음 | PostgreSQL outbox/lease. 실제 concurrent PostgreSQL 시험이 M1 gate |
| CLI/SDK | Typer 0.21.1, torch 2.8.0 로컬 | CLI Typer, SDK framework 선택 의존성. 로컬 torch를 GPU runtime 검증으로 쓰지 않음 |
| Docker/Compose | CLI 29.5.2 / v5.1.4, daemon 접근 실패 | 후속 격리 개발 환경; 운영은 CRI, Docker Engine 강제 아님 |
| Kubernetes | 지정 테스트 API/kubelet v1.35.5+rke2r2, containerd 2.2.3-k3s1 | cluster 선택 확정. 실제 engine/API/driver 조합은 후속 검증 |
| kubectl | v1.35.3 | 지정 테스트 server 1.35와 같은 minor. 지원 범위/정확한 도구 lock은 T-01/07에서 기록 |
| Kubernetes Python client | 활성 Python에 미발견 | 공식 compatibility matrix에서 실제 server 버전에 맞는 release 선택. CRD는 명시 schema/동적 API 연동 시험 |
| Kueue / Trainer / JobSet | 지정 테스트 API의 CRD 목록에 관련 이름 없음 | Kubernetes 1.35 지원 릴리스·상호 의존·AdmissionCheck/topology·두 CPU arch 이미지 확인 후 pin |
| GPU stack | GB10 arm64와 TITAN RTX amd64 각각 Ready/allocatable 1. GPU Operator 설정 이미지 v26.3.2, device plugin v0.19.2 | 현재 점유·실제 driver/runtime·두 노드 collective·cleanup 조합은 T-10에서 검증 |
| serving | 설치/모델 미확인 | 표준 K8s adapter + 모델별 engine; LLM이면 vLLM 후보, KServe는 별도 결정 |
| Helm/uv | PATH 미발견 | 설치는 다음 단계. T-01/12에서 격리 설치 방법·lock 관리 결정 |
| OIDC/storage/observability | Longhorn StorageClass와 DCGM exporter 구성 관측; 사용자 OIDC 미확인 | RWX/권한/성능·발급자·관측 저장 backend는 별도 검증 |

공식 기능 근거(조회일 2026-09-16):

- [FastAPI async](https://fastapi.tiangolo.com/async/): I/O 동시성과 동기 호출 경계를 참고. 동기 Kubernetes client는 bounded 실행자에 분리하는 자체 설계다.
- [Kubernetes Python client](https://github.com/kubernetes-client/python): 공식 client와 호환표를 기준으로 release를 선택한다. Python 언어를 쓴다는 사실만으로 API/CRD 호환을 확정하지 않는다.
- [Kueue TrainJob](https://kueue.sigs.k8s.io/docs/tasks/run/trainjobs/): Trainer v2·TrainJob 연동, runtime/suspend 구조를 확인했다. 실행·회계·checkpoint·시간 집행의 전체 요구 충족은 별도다.
- [AdmissionCheck](https://kueue.sigs.k8s.io/docs/concepts/admission_check/): 추가 실행 승인 조건을 연결하는 지점. 플랫폼의 계층 quota transaction은 자체 구현이다.
- [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html): SKIP LOCKED는 queue 소비 경합 완화에 사용; quota 판정은 일반 row locking과 원자 갱신을 사용한다.
- [kubectl skew](https://kubernetes.io/releases/version-skew-policy/): API server 대비 한 minor 범위. 지정 테스트 cluster와는 같은 minor다. 전체 제품/runtime 지원은 별도 검증이다.
- [vLLM parallelism](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/): 분산 추론 후보의 병렬화 방식 참고. runtime tag/model/network 실측 필요.

정확한 라이브러리 최신 버전을 나열해 설치 결정을 대신하지 않는다. 로컬 설치 버전은 환경 증거이며 제품 lock이 아니다. 첫 구현 T-01은 의존성 metadata/release notes/지원 Python·라이선스·CVE 기준을 확인하고 exact patch+hash를 lock한다. T-07 전 인프라 담당이 cluster release/CRD/API versions를 제공해야 한다.

## 최소 검증 행렬과 증거 양식

| 조합 ID | 환경 | 검증 범위 | 상태 |
|---|---|---|---|
| C-FAKE | 격리 Python 3.12 + 실제 PostgreSQL + fake runtime | API/권한/동시 transaction/outbox/CLI/원장 | 미실행 |
| C-CPU | 지정 K8s + agent/Execution/정책 admission + Job | 실제 UID/RBAC/watch/retry/취소/재시작 | 미실행 |
| C-GPU2 | 서로 다른 2 GPU 노드 + 고정 Kueue/Trainer/JobSet/PyTorch | gang 준비·collective·checkpoint·전체 반환·단절 | 미실행 |
| C-SERVE | 모델/engine 고정 + gateway + 보호 용량 | auth/readiness·학습 경쟁·drain·SLO | 미실행 |
| C-SERVE2 | 분산 모델 1 replica, 실제 2+ 노드 | 부분 준비·rank 장애·streaming·전체 그룹 복구 | 미실행, 초기 필수 여부 미확인 |
| C-UPGRADE | 지원 직전/current API-agent-SDK + DB/CRD | 조회·취소·보고 혼재·migration·rollback 경계 | 미실행 |

증거는 `{test_id,requirement_ids,commit,artifact_digests,versions,cluster_id,namespace,node_uids,gpu_model,driver,cuda,nccl,network,storage,policy_revision,start/end,result,logs_ref,cleanup_evidence,limitations}`로 남긴다. 실제 민감 host/identity는 접근 제한된 evidence 저장소에 두고 공개 문서에는 참조한다. 모의/CPU 결과로 C-GPU2/C-SERVE2를 채우지 않는다.

## 지정 테스트 클러스터의 실제 검증 gate

최신 실제 조회 2026-09-16T13:10:52Z에서 spark-6bd6(arm64 GB10)과 workstation1(amd64 TITAN RTX)이 모두 Ready=True, GPU capacity/allocatable=1/1이었다. workstation2는 cordoned/GPU 미광고다. 이전 Unknown/GPU=0 및 기본 context 1.33 관측은 [environment](environment.md)에 이력으로 남긴다.

C-GPU2/C-SERVE2는 두 노드가 준비됐다는 API 관측만으로 통과하지 않는다. OCI index/arch별 image digest, PyTorch/CUDA/NCCL·dtype/kernel 공통 지원, 실제 collective·checkpoint·노드별 준비와 반환을 검증해야 한다. 동일 버전 문자열만으로 두 arch의 바이너리/연산 의미가 같다고 가정하지 않는다. [혼합 pool/이미지 상세](test-cluster-development.md)

정확한 엔진 버전은 package/chart/CRD/image의 조합으로 고정한다. 이번 설계는 최신 버전을 설치하도록 지시하지 않는다. 기존 RKE2/GPU Operator/Canal/Longhorn을 교체하지 않고 현재 조합의 재사용 가능성을 먼저 검증한다. Longhorn 버전·RWX 실제 사용 조건도 미확인이다.

UR-01은 exec 인증+플랫폼 gateway의 제한된 discovery/get/list/watch/log 계약을 검증한다. 모든 Kubernetes API/protobuf/플러그인 호환을 약속하지 않는다. OIDC/Rancher native 직접 접속은 서버 RBAC로 표현 가능한 scope와 회수 한계를 확인한 후 채택한다.

공식 자료 추가 확인(2026-09-16): [ResourceFlavor](https://kueue.sigs.k8s.io/docs/concepts/resource_flavor/), [TAS](https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/), [다중 아키텍처 이미지](https://kubernetes.io/docs/concepts/containers/images/), [Longhorn RWX](https://longhorn.io/docs/1.12.1/nodes-and-volumes/volumes/rwx-volumes/). 이 문서들은 지원 개념의 근거이며 현 설치 release/실행 검증을 대신하지 않는다.

## v0.3 개발 호스트 검증 추가

별도 제품 저장소의 Python 3.12.10·고정 의존성·로컬 PostgreSQL 16.2에서 첫 API/CLI/fake 경로를 검증했다. 실제 버전/시험 범위는 [개발 증거](development-evidence.md)를 따른다. 이는 위 RKE2/GPU engine 호환을 검증한 결과가 아니다.

## v0.18 구현 연결

[실제 Pod 보고 계약](pod-reporting-contract.md)에 G-03b template v2·별도 수집기·원래 만료 내 backlog·수집 상태/credential 철회·API/CLI를 구현했다. version1 manifest와001~014 migration을 보존하며 기존 agent는 report_profile 미광고 시 v2 admission을 거절한다. 다음 migration은016이다. mandatory 보고·checkpoint·운영 log 보존/GC는 별도 gate다.


## v0.37 실측 조합

RKE2/Kubernetes1.35.5 + Volcano1.15.2 + LWS0.10.0의 신규 설치·4 controller readiness·9 webhook selector/CA, amd64 workstation1/arm64 spark의 CPU gang 용량 대기·2노드 Ready·worker 삭제 후 전체 UID 교체를 검증했다. [증거](../evidence/volcano-lws-2026-09-18.json). 고정 vLLM0.29.0-cu129 amd64/arm64 이미지와 Qwen 모델 revision은 선택/manifest 생성 단계이며 GPU 커널·분산 생성·성능 호환 검증은 아직 없다.
