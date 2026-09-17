# 환경 조사 — 개발 호스트와 실행 클러스터

2026-09-17 후속 읽기 전용 재조사: [CPU 통합 준비](cpu-integration-preparation.md)에 cluster UID/endpoint/CA bundle hash·노드 상태·StorageClass·bootstrap credential의 권한 조회를 기록했다. 아래 시점별 이력을 덮어쓰지 않는다.


조사일: 2026-09-16. 로컬 관측 시작 시각 20:51:17 KST (11:51:17 UTC); 원격 조회는 같은 세션의 후속 읽기 전용 검사. 상태: 읽기 전용 관측. 설치·GPU 실행 없음.

## 현재 기준 — v0.2 검토본

사용자가 이 테스트 클러스터를 **향후 개발·검증 대상**으로 확정했다. 첨부 test_cluster.yaml/local의 RKE2 v1.35.5+rke2r2가 기준이며 기본 KUBECONFIG의 별도 1.33 cluster는 조사 이력이다. 최신 실제 조회(2026-09-16T13:10:52Z)는 GB10/arm64와 TITAN RTX/amd64 두 노드 모두 Ready/GPU allocatable=1이다. workstation2는 cordoned다. 아래 Unknown/GPU=0 기록은 복구 전 이력으로 읽는다.

이번 v0.2에서는 이 증거를 기준으로 [배치 상세](test-cluster-development.md)와 [검토서](design-review.md)를 작성했다. 현재 작업 순서는 설계→사용자 검토→개발이며 구현·설치·GPU 실행은 아직 없다. 실제 잔여 용량·혼합 runtime·namespace·시간 예산은 별도 검증/결정 대상이다.

## 출처와 저장소

사용자 지시로 09의 A 프롬프트만 이번 작업에 적용했다. B 프롬프트와 문서의 설치/전송 명령은 다음 단계 예시다. 시작 시 `/home/san/backup/gpu_platform`에는 비어 있는 `.git`, `.agents`, `.codex`만 있었다. 현재 경로 및 상위 경로의 AGENTS.md가 없었고 기존 코드·설정·테스트도 없었다. `git status --short`는 `not a git repository`로 실패했다. branch/commit/기존 미커밋 변경은 판정할 수 없다. 새 Git 저장소는 만들지 않았다.

첨부 `gpu-platform-python-handoff-2026-09-16-v1.zip`에서 경로 이탈·덮어쓰기를 검사한 뒤 `docs/handoff/gpu-cluster-research/`로 복원했다. 내부 MANIFEST의 Markdown 11개 모두 SHA-256 일치. ZIP SHA-256은 `8adfddfc02d64111e4eb60fac2691b198b390d31fc4bf28023afe2dbe0c0ff1c`; 외부 `.zip.sha256`은 제공되지 않아 송신본과 ZIP 전체 대조는 불가. 내부 해시 일치는 작성자 신뢰 검증이 아니다. 원본 문서는 수정하지 않았다.

읽기 순서: README → 09 → 08 → 07 → 06 → 05(전체 1,099행) → 10. 01~04는 복원·무결성 확인만 했으며 이번 설계의 규범은 05~10과 최신 사용자 요청이다.

## 개발 호스트 관측

| 항목 | 확인값 | 방법·한계 |
|---|---|---|
| 호스트 | san-Precision-5820-Tower | platform.node; 실행 클러스터 노드라는 증거 없음 |
| OS/kernel | Ubuntu 24.04.4 LTS / Linux 6.17.0-35-generic x86_64 | os-release, platform |
| CPU / RAM | 논리 CPU 16, affinity 16 / MemTotal 65,511,332 kB | os.cpu_count, /proc/meminfo; 제품 가용 용량 보장 아님 |
| 작업 디스크 | 총 3,748,542,050,304 / free 439,571,271,680 bytes | shutil.disk_usage 관측 시점 값 |
| 사용자 | uid/gid 1000/1000 | root 권한을 가정하지 않음 |
| Python | 3.12.10, /home/san/miniforge3/bin/python3 | 현재 환경. 제품 환경으로 재사용 확정 아님 |
| Docker CLI / Compose | 29.5.2 / v5.1.4 | 버전 명령 성공 |
| Docker daemon | 접근 미확인: permission denied | docker version의 Server 조회 실패. 미설치로 해석하지 않음 |
| kubectl | v1.35.3 (kustomize v5.7.1) | client version |
| Git | 2.43.0 | version |
| uv / Helm / psql / Podman | PATH에서 찾지 못함 | 호스트 전체 미설치로 단정하지 않음 |
| 로컬 GPU | 모델·개수·driver 미확인 | nvidia-smi 조회 exit 9, driver 통신 실패. GPU 부재라는 뜻 아님 |

활성 Python의 배포 메타데이터만 조회했다(import/GPU 초기화 없음): Pydantic 2.12.4, SQLAlchemy 2.0.23, Alembic 1.18.4, Typer 0.21.1, torch 2.8.0, pytest 9.0.3, psycopg 3.3.4. FastAPI/Uvicorn/Kubernetes client/asyncpg는 이 Python의 배포 메타데이터에서 발견하지 못했다. 이 목록은 의존성 lock이나 호환 시험 결과가 아니다.

## 접근 가능한 원격 Kubernetes — 제품 실행 대상으로 미지정

KUBECONFIG 환경변수가 가리키는 읽기 가능한 파일이 있었다. 원문·인증서·token·서버 URL은 출력/저장하지 않았다. 기본 ~/.kube/config와 in-cluster 신원은 없었다. `kubectl config view`는 current-context와 namespace 필드만 선택 출력했다.

| 항목 | 관측값 | 해석 |
|---|---|---|
| current-context | 5a068f30-1b7c-11f1-9ccf-246e96592200@mlx-kpb4r/p-keti-airc-h200-128 | 기존 설정 이름. H200·128 GPU의 실제 존재를 증명하지 않음 |
| 기본 namespace | p-keti-airc-h200-128 | 시험 namespace나 설치 허가로 간주하지 않음 |
| API server | v1.33.4, linux/amd64 | `kubectl --request-timeout=8s get --raw=/version` 성공 |
| 노드 목록 | Forbidden | 현재 service account는 cluster-scope nodes list 불가 |
| CRD 목록 | Forbidden | Kueue/Trainer/JobSet 설치·버전 미확인; 없다고 판정하지 않음 |
| namespace ResourceQuota | 읽기 성공 | 아래 snapshot만 확인 |

첫 sandbox 조회는 네트워크 제한으로 실패했고, 허용된 읽기 전용 네트워크 조회로 서버 버전·quota를 확인했다. 노드/CRD의 서버 RBAC 거절은 우회하지 않았다. Secret, Pod spec/env/log, ConfigMap 본문, kubeconfig 원문은 조회하지 않았다. 클러스터 변경은 0건이다.

quota snapshot: `default`의 Services 128/128, Jobs 124/128, Pods 3/2240, 저장소 클래스 `ddn-keti-airc` 요청 2000Gi/320Ti. 이는 quota 소비량이며 실제 동작 수·공간 성능·가용 GPU가 아니다. `test-zone-quota`는 PriorityClass=`test-zone` scope에서 GPU 요청 상한/소비 0/0이다. 전체 namespace의 모든 GPU 상한이 0이라는 의미가 아니다. 다른 PriorityClass별 quota도 존재하지만 GPU 필드의 공백을 무제한으로 해석하지 않는다. 서비스 quota는 이미 가득 차 있으므로 이 namespace를 시험 대상으로 쓰려면 운영자가 별도 용량/namespace를 결정해야 한다. 기존 Service/Job을 정리하지 않는다.

클라이언트 1.35와 서버 1.33은 두 minor 차이다. 공식 kubectl 지원 skew ±1을 벗어나므로 후속 검증에 서버와 맞는 별도 client가 필요하다. 현재 조회 성공은 지원 조합 인증이 아니다. [Kubernetes version skew](https://kubernetes.io/releases/version-skew-policy/)

## 미확인 입력과 책임·시점

책임은 담당 **역할**이며 실제 사람은 미배정이다. 질문을 전달했으나 답변 없는 값을 채우지 않는다.

| ID | 필요한 입력 | 책임 / 필요한 시점 | 영향·독립 진행 |
|---|---|---|---|
| ENV-01 | 제품 실행 cluster, 시험 namespace, read/write/install 허용 범위 | 인프라 운영 / T-07 전 | 현재 context 재사용 미확정; fake 구현 독립 가능 |
| ENV-02 | 노드·GPU 모델/VRAM/개수, driver/CRI/plugin, Kubernetes/CRD 버전 | 인프라 / T-07~10 전 | GPU inventory/export 제공 필요; 이름에서 추측 금지 |
| ENV-03 | Ethernet/IB/RoCE/NIC·대역폭·방화벽·topology | 인프라 / PoC 전 | RDMA 의무화하지 않음; collective/성능 baseline 필요 |
| ENV-04 | 공유/객체 저장소·PVC 접근 모드/UID/GID·registry·폐쇄망 | 저장소/인프라 / T-07 전 | checkpoint·artifact·이미지 접근 결정 |
| ENV-05 | OIDC issuer/flow, TLS/DNS, 사용자 신뢰·SSH/root 권한 | 보안/플랫폼 / T-03 운영 강화 전 | 격리 수준 미확인; local dev identity만 독립 구현 |
| ENV-06 | 사용자·팀·동시/대기 작업·로그량의 현재/성장/상한 | 제품/운영 / 부하 시험 전 | 성능 수치 미확정; 계측 계약 설계 가능 |
| ENV-07 | 시간·보호·유예·기간 예산 hard limit 필요 여부 | 제품/운영 / T-09 정책 설정 전 | 의미 먼저 고정, 수치와 FR-16 출시 단계 보류 |
| ENV-08 | 대표 학습/모델·ETA callback·checkpoint 형식 | 연구 담당 / T-10~11 전 | 표준 PyTorch DDP 제안, 임의 모델 호환 주장 금지 |
| ENV-09 | 기본/분산 추론의 초기 필수 여부·모델·SLO·최소 용량 | 서비스 담당 / M4 진입 전 | 분산 추론은 독립 그룹 계약 설계, 출시 범위 미확정 |
| ENV-10 | GPU 수·총 GPU-hour·실행시간·중단 기준·정리 담당 | 운영/사용자 / 실제 PoC 전 | 이번 작업에서는 실행하지 않음 |
| ENV-11 | RPO/RTO·감사/자산 보존·DB 위치/HA·키 복원 | 운영/보안 / M3 검증 전 | 복원 절차 설계, 실측 완료로 기록 금지 |

## 사용자 지정 테스트 클러스터 — 후속 입력으로 기준 갱신

위 ‘접근 가능한 원격 Kubernetes’는 최초 기본 KUBECONFIG의 조사 이력이다. 이후 사용자가 **test_cluster.yaml**을 첨부하고 이 클러스터를 테스트에 사용한다고 지정했다. 아래가 후속 PoC의 대상 기준이며 위 1.33 서버/namespace Service 포화와 혼동하지 않는다. 조회일 2026-09-16, 이 세션에서 확인(기록 시각 21:08 KST). 파일은 저장소에 복사하지 않았다.

파일 경로: `/home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml`. context는 `local`(current)과 `rancher`. `local`만 명시적으로 조회했고 global context를 바꾸지 않았다. 둘의 동일 cluster 여부는 검증하지 않았다. 두 설정 모두 CA 포함·TLS skip=false, 인증 필드는 token, exec plugin 없음. token 내용·만료·권한 전체는 출력/추정하지 않았다. 기본 namespace는 지정되지 않아 도구상 default이며 **시험 namespace 확정이 아니다**.

명령은 모두 `kubectl --kubeconfig <첨부 경로> --context local --request-timeout=8s`로 고정했고 `/version`, nodes 선택 필드, CRD 이름/버전, StorageClass, namespace 이름, GPU Operator/kube-system Deployment·DaemonSet 이미지, ResourceQuota 목록만 읽었다. Pod 환경/로그·Secret·ConfigMap 본문·token 원문을 조회하지 않았다.

| 노드 | arch / Ready / scheduling | API의 GPU 관측 | CPU / allocatable memory | 해석 |
|---|---|---|---|---|
| spark-6bd6 | arm64 / True / cordon·taint 미표시 | nvidia.com/gpu=1; NVIDIA-GB10 | 20 / 125513944Ki | API상 Ready GPU 노드. free GPU·실제 연산 검증은 아님 |
| workstation1 | amd64 / Unknown / unreachable NoSchedule·NoExecute | nvidia.com/gpu=1; NVIDIA-TITAN-RTX | 16 / 65561300Ki | 마지막 광고값일 수 있음; 가용 GPU로 합산 금지 |
| workstation2 | amd64 / True / unschedulable=true, NoSchedule | GPU resource/model 미표시 | 16 / 65561008Ki | 물리 GPU 없음으로 단정 불가. 현재 일반 scheduling 불가 |

API server와 3개 kubelet 모두 `v1.35.5+rke2r2`, container runtime `containerd://2.2.3-k3s1`. local kubectl 1.35.3은 이 서버와 같은 minor다. 개발 호스트가 이 노드 중 하나인지 확인하지 않았다.

노드 label: spark driver `580.95.05`, CUDA runtime `13.0`, GPU memory label 없음; workstation1 driver `610.43.02`, CUDA runtime `13.3`, memory label `24576`. 모두 **노드 label 관측**이며 실제 현재 driver/runtime 질의나 지원 조합 인증이 아니다. GPU operator driver DaemonSet 이미지 `580.126.20-ubuntu24.04`와도 값이 달라 desired image를 실제 driver로 대체해 기록하지 않는다. TITAN 노드의 Unknown 원인·실제 VRAM/가동 상태·네트워크 대역폭은 미확인이다.

기존 구성 관측:

- GPU Operator deployment image `nvcr.io/nvidia/gpu-operator:v26.3.2`; device plugin DaemonSet `v0.19.2`; toolkit `v1.19.1`; NFD `v0.18.3`; DCGM exporter `4.5.3-4.8.2-distroless`. 이미지 설정 확인이며 모든 Pod 건강/기능 지원 검증이 아니다.
- `rke2-canal` 이미지 Calico `v3.32.0-build20260511`, Flannel `v0.28.4-build20260511`; ingress nginx `v1.14.5-hardened2`. NIC/IB/RoCE·NetworkPolicy 실제 강제는 별도 검증.
- StorageClass `longhorn`, `longhorn-static`, provisioner `driver.longhorn.io`, binding `Immediate`. RWX 지원 여부·현재 PVC 접근·checkpoint 성능/완료 semantics는 시험하지 않았다.
- CRD 전체 목록 읽기 성공. NVIDIA/Calico/Longhorn/Rancher/cert-manager 등의 CRD가 존재하고 Kueue·Trainer·JobSet의 알려진 CRD 이름은 목록에 없었다. 이 API에 해당 CRD가 등록되지 않은 관측이며 다른 실행 엔진의 부재까지 일반화하지 않는다.
- ResourceQuota `-A` 목록은 항목 0개. 이것이 외부 정책/LimitRange/물리 용량 제한 부재를 뜻하지 않는다.

ENV 갱신: ENV-01의 테스트 cluster만 지정됨; 시험 namespace·write/install 범위는 미지정. ENV-02는 위 API 관측만 부분 확인, ENV-03/04는 CNI/StorageClass 구성만 부분 확인. ENV-05의 사용자 OIDC/발급 모델은 미확인(첨부는 token 인증). ENV-10의 GPU 수/총량/시간·중단 기준은 여전히 미정. 이번 원격 조사는 성공했으며 실제 workload·설치 변경은 0건이다.

설계 영향: 현재 Ready GPU 노드가 1대이므로 실제 2노드 학습/분산 추론 gate는 미충족. 운영자가 workstation1을 복구하거나 다른 Ready GPU 노드를 제공한 뒤 distinct node·장치·CPU arch·학습 이미지·CUDA/NCCL 조합을 검증해야 한다. arm64/amd64·GB10/TITAN 혼합 지원을 자동 가정하지 않는다. 기존 구성 변경은 다음 단계다. 사용자 접근 제한과 kubeconfig 발급·회수는 [UR-01 상세 설계](cluster-access.md)에 반영했다.

## 연결 상태 재확인 — 2026-09-16T13:09:36.795577+00:00

사용자의 연결 상태 질문에 첨부 test_cluster.yaml/local로 nodes 선택 필드를 다시 읽었다. API 조회 성공. spark-6bd6은 Ready=True / allocatable GPU=1, workstation1은 Ready=True / allocatable GPU=0, workstation2는 Ready=True / GPU resource 미표시 / unschedulable=true다. workstation1의 앞선 Ready=Unknown 관측은 이 최신 상태로 갱신한다. 노드 연결은 복구됐지만 GPU allocatable 0의 원인은 이번 조회로 확인하지 않았다. 실제 2노드 GPU 실행 준비 완료는 여전히 확인되지 않았다. 제품 구현·설치·실행·설정 변경은 하지 않았다.

## workstation1 전원 복구 후 재확인 — 2026-09-16T13:10:52.513855+00:00

사용자가 workstation1 전원 복구를 알려 재조회했다. workstation1은 Ready=True, NVIDIA-TITAN-RTX, GPU capacity=1/allocatable=1, cordon·taint 없음으로 확인됐다. spark-6bd6도 Ready=True, GPU capacity=1/allocatable=1이다. workstation2는 Ready=True이나 GPU resource 미표시·cordoned 상태를 유지한다. workstation1의 GPU device plugin/toolkit/feature discovery/DCGM exporter/operator validator Pod는 Running·Ready=true, 기존 CUDA validator Pod는 Succeeded다. 기존 컨트롤러가 실행한 validator의 상태를 조회했으며 이번 세션에서 GPU 작업을 실행한 것은 아니다. allocatable은 이미 실행 중인 Pod의 요청을 차감한 잔여량이 아니다. 두 GPU 노드의 API상 준비는 확인됐지만 실제 분산 학습·혼합 arm64/amd64 및 GPU/runtime 호환·현재 GPU 점유는 검증하지 않았다.
