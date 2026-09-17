# v0.15 — 실제 GPU·Credit·독립 복구 통합 검증

2026-09-17, 기반6dfadbe(v0.14). **지정 테스트 클러스터에서 CUDA 연산, 실행 중 취소, Pod 강제 종료에 따른 실패, agent 생성 후 프로세스 장애, 독립 관측자 승인 복구를 검증했다.** GPU Job8개를 순차 실행했고 실제 할당 합계53,000GPU-ms를 시험 가격53,000μC로 정산했다. 두 namespace의 시험 자원26개·Job/Pod를 정리하고 네 SA credential의 인증200→401을 확인했다. 전체 결과는 [기계 판독 증거](../evidence/gpu-cluster-2026-09-17.json)에 있다.

멀티노드 학습·추론·운영 수용은 아직 아니다. 사용자가 승인한 테스트 클러스터 개발 범위 안에서 API/CLI만 사용했다. 이미지 선택은 [공식 PyTorch2.5.1/CUDA12.4 조합](https://docs.pytorch.org/get-started/previous-versions/)과 [공식 이미지 manifest](https://hub.docker.com/layers/pytorch/pytorch/2.5.1-cuda12.4-cudnn9-runtime/images/sha256-c8268a92a69bd500f8be0e665b2630ee006dadaf7bfbc24249141b15ff622755?tab=layers)를 확인하고 실제 레지스트리 응답 hash로 고정했다.

## 환경과 안전한 실행 범위

개발 호스트 `san-Precision-5820-Tower`/Python3.12.10에서 API·worker·CLI·agent를 별도 프로세스로 실행했다. 새 `.local/gpu-live-v015/postgres`, `.local/gpu-hold-v015/postgres`의 PostgreSQL16.2/스키마011을 사용했다. **기존 `.local/postgres`와 `.local/cpu-live/postgres`에는 접속/seed/정정하지 않았다.** 과거 Unknown250m·256Mi/open interval·조사Open/revision2는 해결한 것으로 표시하지 않는다.

| 항목 | 실제 확인 |
|---|---|
| cluster | 첨부 test_cluster.yaml의 명시적 local context; kube-system UID6ed4093c-ef08-4bab-947c-d60283ac91d1 |
| node | workstation1, AMD64, UIDcc37d04e-4cc6-4613-b278-7b1f5ee6bea2, Ready/schedulable, v1.35.5+rke2r2 |
| GPU | NVIDIA TITAN RTX24GiB, allocatable1; driver610.43.02 라벨과 실제 nvidia-smi 조회 일치 |
| 사전 점유 | Kubernetes GPU 요청 중인 활성 Pod0; device-plugin의 nvidia-smi에서 compute process0, utilization0%, memory33MiB |
| image | docker.io/pytorch/pytorch@sha256:c8268a92a69bd500f8be0e665b2630ee006dadaf7bfbc24249141b15ff622755 |
| 런타임 | 실제 torch2.5.1+cu124/CUDA12.4, TITAN RTX, 32×32 행렬 결과 sum8575959040.0 |
| 자원 | 작업당1GPU/1000m CPU/2Gi RAM, 최대60초. namespace quota도1GPU/1CPU/2Gi/1Pod/1Job |
| 신원 | agent-execution/workload/recovery-observer SA. Runtime은900초 TokenRequest의 제한 SA 사용; 관리자 kubeconfig는 준비·검증 로그/실패 주입·정리에만 사용 |
| 보안 설정 | UID65532, restricted PSA, read-only root, privilege escalation 금지, capabilities drop ALL, SA token 자동 마운트 없음 |

최초 validator 컨테이너에는 nvidia-smi가 없어서 실행되지 않았다. device-plugin 컨테이너의 읽기 전용 nvidia-smi로 확인했다. 기존 daemonset·driver·node 설정은 변경하지 않았다. 3,337,937,647bytes 압축 이미지의 AMD64 manifest/hash를 검증했다. GPU를 요청하지 않는 CPU 준비 Job1개로 이미지를 먼저 받았고 `NVIDIA_VISIBLE_DEVICES=void`를 명시했다. 이미지 layer는 노드 cache에 남아 있으며 global cache를 삭제하지 않았다.

## 실제 작업 결과

GPU 원시 사용량은 PodScheduled→container finishedAt 구간이다. CUDA utilization이나 kernel 실행 시간과 다르며 시작 준비·고정 대기·종료 지연도 포함한다. 아래 μC는 **시험용1μC/GPU-ms, CPU/RAM0μC** 가격이고 실제 요금이 아니다. 각 새 DB에1,000,000μC를 지급하고 tenant/team/project/principal 예산을 API/CLI로 설정·명시 활성화했다. 각 작업의 최초 hold는60초+정리 margin30초=90,000μC였다.

| 사례 / workload 앞부분 | 실제 결과 | GPU-ms=정산μC |
|---|---|---:|
| 첫 실행13e65e98 | CUDA 성공, Quantity 표기 비교 결함으로 agent 중단. 수정 후 같은 Job 증거를 재처리했으나 시작 확인창 만료로 플랫폼 Cancelled/StartWindowExpired. 정상 시험 통과와 구분 | 2,000 |
| 새 정상e8a5d96b | Running→Finished/Succeeded, 실제 CUDA 로그·imageID 일치 | 3,000 |
| 빠른 취소083f0717 | Finished/Cancelled. 컨테이너는 취소보다 먼저 자연 완료(exit0), 강제 종료 증거로 계산하지 않음 | 3,000 |
| 생성 직후 프로세스 장애7f8d0697 | 실제 Job POST 성공 뒤 agent os._exit(73), worker 재시작·agent 재실행, 같은 Job UID를 재조정→Succeeded | 3,000 |
| 독립 복구0057fdfb | 실행 agent 정지/비활성화, terminal 관측 미전송→Unknown. 별도 SA 서명·다른 관리자 승인→Finished/Cancelled, 조사Recovered | 3,000 |
| 실행 중 취소dc41cd46 | 고정20초 대기 profile. deadline patch 후 실제 컨테이너 exit137, Finished/Cancelled, 남은 hold/물리 예약 반환 | 10,000 |
| 첫 실패 주입 시도3ce139bb | 플랫폼Running이지만 실제 Pod가Pending여서 주입 도구가 중단. 주입하지 않은 기존 Job을 재개해 Succeeded로 정산. 실패 시험 통과로 계산하지 않음 | 23,000 |
| 재실행 실패 주입7763e2a2 | 실제 Running 확인 뒤 해당 Pod만 UID/resourceVersion 조건 DELETE(grace1초). 플랫폼 Failed, 전체 종료 증거 후 정산·반환 | 6,000 |

각 작업의 원시 ledger와 hold.finalized가 정확히 일치하고 hold.state=Released, unconsumed/provisional=0, project reserved GPU/CPU=0, 회계 대조consistent를 확인했다. GPU-ms53,000, CPU53,000,000 millicore-ms, RAM113,816,633,344,000 byte-ms다. 두 DB의 최종 내부 Credit 잔여는 각각986,000μC와961,000μC다. 완료 Job/Pod는 각 시험마다 제품 cleanup으로 삭제했다. 일부 강제 종료 Pod의 컨테이너 로그는 kubelet에서 이미 회수되어 조회할 수 없었다. 해당 메시지를 CUDA 출력으로 해석하지 않고 terminal 상태·UID·종료 시각을 증거로 남겼다.

## 실제 실행에서 발견한 결함과 수정

### 자원 표기 정규화

v0.14의 문자열 subset 비교는 요청 `1000m/2048Mi`와 Kubernetes 응답 `1/2Gi`를 다르게 판단했다. 실제 Job은 성공했지만 agent가 `Job ownership/spec conflict`로 종료 증거를 거절했다. [Kubernetes Quantity 의미](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)에 맞춰 [정확한 유리수 비교](../../packages/agent/src/gpu_platform_agent/quantities.py)를 추가했다.

정규화는 container resources의 requests/limits에만 적용한다. CPU·memory·GPU 수량을 float 없이 비교하고 **추가 장치/누락 자원·다른 실제 수량은 거절**한다. name/securityContext 등 다른 필드는 여전히 원래 비교를 적용한다. 입력은80자·exponent±24 이내로 제한하고 NaN/음수/bool/잘못된 단위는 거절한다. 일반 Kubernetes Quantity 라이브러리 전체를 구현한 것은 아니며 이 플랫폼의 고정 자원 범위를 검증하는 비교기다. 기존 manifest hash와 저널을 변경하지 않아 첫 실제 Job 증거를 그대로 복구했다.

### 확실한 실행 중 취소 시험

기본 smoke는 약2초에 계산을 마쳐 사용자 취소와 자연 완료가 경합했다. operator의 digest/UID 고정 config에 `gpu_smoke_hold_seconds` 옵션을 추가했다. 허용값은 **정수0 또는20만**이며 기본0의 명령/manifest는 이전 버전과 동일하다. 20은 CUDA 결과 출력 후 프로세스와 할당을20초 유지한다. 임의 script/무제한 대기는 받지 않고 기존 최대60초 Job deadline도 유지한다. CPU profile에는 이 옵션을 사용할 수 없다.

대기 옵션도 config hash에 포함되어 기존 journal의 설정을 덮어쓸 수 없다. 별도 namespace·agent·DB를 만들었으며 관측자는 동일 설정으로 manifest를 재구성한다. 이는 GPU를 보유한 프로세스의 종료 시험이며 실행 중 CUDA kernel이나 분산 collective의 선점 보장은 아니다.

## 독립 복구의 실제 증거

실행 agent의 별도 OS 프로세스 호출을 중단하고 플랫폼 agent를 비활성화했다. 실행 token을 타인에게 전달하지 않았으며 미처리 agent 프로세스도 남기지 않았다. 별도 `recovery-observer` SA/token과 로컬 키로 terminal Job/Pod·node/namespace UID·원래 manifest를 읽었다. requester operator, 새 observer owner, approver bob은 서로 다른 신원이다. **이 세 신원은 한 검증 세션에서 운영한 시험 신원이며 서로 다른 조직의 사람 검토를 수행했다는 뜻은 아니다.** bob 관리자 권한과 observer 신원은 새 시험 DB에만 만들었다.

관측 유실 때 caseOpen/revision1, open interval1, available=null/exposure_blocked=true, held87,000μC+provisional3,000μC를 확인했다. worker를 중지해 challenge 원본을 고정한 후 독립 collector를 별도 프로세스로 실행했다. 서명/전체 종료 증거를 제출하고 bob이 승인했다. 동일 승인 재전송은 같은 응답이었다. 사용량3,000GPU-ms·금액3,000μC 정산, 남은 hold 해제, quota0, 조사Recovered가 원자 적용됐다.

승인 API는 실행 journal이나 Kubernetes 객체를 변경하지 않는다. 증거를 보존한 뒤 운영 단계에서 journal을 로컬 refresh해 terminal proof를 저장하고 stale 관측을 재전송하지 않은 채 제품 cleanup을 실행했다. 원래 실패 CPU 사건은 데이터가 없는 상태이므로 이 성공 사례와 별개로 계속 보존한다. 서명 위조/누락/철회·만료 거절과 동시 승인/rollback은 기존 fixture 증거이며 모든 경우를 실제 cluster에서 다시 주입한 것은 아니다.

## 권한·정리·재현

첫 namespace의 실행/관측 SA에 SSAR22개와 실제 Secrets GET403 두 개, 총24개를 검증했다. observer는 Job create/delete·Pod patch/exec를 할 수 없으며 양쪽 모두 타 namespace Job create, 다른 node GET, node patch, TokenRequest가 거절됐다. 서버 dry-run에서 GPU2 요청은 quota403, privileged/allowPrivilegeEscalation Pod는 restricted PSA403이었다. 두 번째 namespace는 같은 역할 템플릿을 사용하고 실제 작업·정리·신원200→401을 검증했으며24개 전체를 반복하지 않았다. NetworkPolicy default-deny **객체**는 설치했지만 ingress/egress data plane 차단 시험은 하지 않았다.

두 namespace `gpu-platform-dev-p-gpu-v015`, `gpu-platform-dev-p-gpu-v015-hold`에서 Job/Pod 및 예상치 못한 workload/storage 객체가 없음을 확인한 뒤, 이번 생성13개씩을 run annotation·UID/resourceVersion 조건으로 제거했다. Namespace/cluster RBAC 부재와4개 SA credential의200→401을 확인하고 로컬 SA token·observer 개인키 파일을 삭제했다. 모든 로컬 API/worker/agent/DB 프로세스도 중지했다. DB·journal·서명/관측 결과는 Git 제외 경로에 보존한다.

재현용 [검증 도구](../../scripts/validate_gpu_live.py)는 `--directory`, `--scenario`를 명시한다. 명시적 전용 namespace 생성 기록과 현재 UID/run annotation을 확인한다. API/worker/CLI/agent를 별도 프로세스로 시작하고, 실제 Job/원장/hold/대조 결과를 저장하며 성공한 Job을 정리한다. `--resume`은 미완료 결과와 원래 idempotency key를 보존하는 재개용이다. 완료 결과를 덮어쓰지 않는다. 실제 node 단절을 만드는 도구는 아니다.

```bash
# 새 전용 namespace/제한 SA·config·created.json 준비 후에만 실행한다.
.venv/bin/python scripts/validate_gpu_live.py --directory NEW_PRIVATE_RUN_DIRECTORY \
  --scenario normal --kubeconfig APPROVED_TEST_KUBECONFIG
```

`normal-confirmed`, `cancel`, `lost-create`, `recovery`, `failed-pod` 등 상세 동작은 `--help`를 따른다. kubeconfig는 log 조사·명시적 failed-pod 주입의 operator 권한이며 제품 agent에는 SA token만 전달한다. 일회성 preflight/bootstrap/security/admission/cleanup/export helper는 `.local/gpu-live-v015`와 `.local/gpu-hold-v015`에 보존한다. **이미 정리한 namespace/삭제한 token으로 이 세션 helper를 재실행하지 않는다.** 새 UID·SA token·빈 상태로 준비해야 한다.

## 회귀와 남은 gate

전체 회귀 결과는 [개발 증거](development-evidence.md)에 기록한다. 새로운23개 시험은 Quantity 동등 표기·초과/추가 자원 거절·security 비교 보존, hold 옵션 타입/값 제한·CPU 거절·manifest/config 불변을 검사한다. API `gpu_job_adapter=experimental-single-gpu-smoke-tested`는 이 제한된 실제 시험 이력이다. `gpu_execution/kubernetes/multi_node_training/serving/cluster_access/offline_deadline/physical_spending_ceiling=false`는 범용/운영 기능의 미완료를 유지한다.

다음은 **G-02 실제2노드 학습**이다. workstation1 AMD64/Turing과 spark-6bd6 ARM64의 호환 framework/image·GPU compute capability·network/collective·저장소를 다시 조사한다. 그 결과에 맞춰 Python distributed adapter와 rank/world-size/gradient 동기화·부분 실패·전체 GPU-time/Credit 정산을 함께 구현한다. 아직 지원하는 것으로 표시하지 않는다. report/ETA/checkpoint, 추론, 제한 kubeconfig와 CR-05 node partition·독립 deadline·restore/운영 역할/부하는 계속 남는다.
