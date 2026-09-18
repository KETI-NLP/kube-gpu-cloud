# v0.39 실제 분산 추론 수용 실행기

2026-09-18. 기반 `ef077f6`. R-04b-GPU의 **실행 준비·자동 검증 경로**를 구현했다. 실제 모델 실행은 아직 하지 않았다. [v0.38 배포 초안](serving-drafts-contract.md)과 별도인 운영자 진단 도구이며 중앙 quota/Credit admission을 대체하지 않는다. 제품 API·DB schema028·serving=false는 그대로다.

## 현재 관측과 진행 조건

지정 local 테스트 클러스터를 다시 조회했다. workstation1/spark-6bd6의 UID가 기존 pin과 같고 Ready·schedulable·GPU1씩이며 Volcano/LWS4 controller의 UID·현재 generation·Available/updated replica1을 확인했다. 현재 활성 GPU 요청 Pod가 없고, 기존 device-plugin에서 읽기 전용 nvidia-smi로 두 노드의 compute process 목록이 비어 있음을 확인했다. 이는 관측 시점의 결과이며 자원 예약이 아니다.

workstation1 여유는 약35.75GiB로 준비 기준39.42GiB보다 약3.67GiB 작다. 이 기준은 고정 amd64 이미지의 압축 크기×3+10GiB이며 실제 압축 해제 크기나 정확한 추가 필요량을 측정한 값이 아니다. 다른 노드의 디스크 여유를 합산하지 않는다. 이미지 cache 삭제·드라이버 변경·image pull·모델 weight 다운로드·GPU 실행을 하지 않았다. 정확한 시각·bytes는 [검증 JSON](../evidence/inference-trial-2026-09-18.json)에 있다.

기본 모드는 읽기 전용이다. `--execute`를 주어도 storage/identity/readiness/process 점검에 실패하면 생성0으로 끝난다. 실제 실행 전에 환경을 한 번 더 조회한다. 이미 승인·설치한 stack을 재설치하지 않는다.

## 고정 입력과 실행 경계

[실행기](../../scripts/validate_inference_live.py), [검증 계약 코드](../../scripts/serving_trial_contract.py), [모델 파일 lock](../../deploy/serving-trial-lock.json)을 사용한다. 기존 vLLM0.29.0-cu129의 architecture별 digest와 Qwen2.5-0.5B-Instruct revision을 유지한다. 공개 모델 API에서 고정 revision의 weight LFS SHA256/크기를 읽고 config·tokenizer 파일의 SHA256도 고정했다. 모델 weight 자체는 내려받지 않았다. [고정 모델 메타데이터](https://huggingface.co/api/models/Qwen/Qwen2.5-0.5B-Instruct/revision/7ae557604adf67be50417f59c2c2f167def9a775?blobs=true).

실제 실행은 새 namespace, ResourceQuota, NetworkPolicy, 전용 Volcano Queue, invocation Secret, LWS1개를 만든다.2GPU·4CPU·16GiB RAM·8GiB ephemeral 요청 상한이며 그룹은2노드×GPU1, TP1/PP2다. ServiceAccount token 자동 mount와 사용자 임의 이미지/명령을 허용하지 않는다. 공유 stack과 default/root Queue를 수정하지 않는다. vLLM image는 정상 container runtime cache에 남을 수 있으며 시험 정리가 cache 삭제를 뜻하지 않는다.

NetworkPolicy는 같은 trial의 Pod 간 통신, kube-system DNS, private/reserved IPv4 대역을 제외한 외부 TCP443을 허용한다. 공개 endpoint·NodePort·LoadBalancer는 만들지 않는다. 로컬127.0.0.1 kubectl port-forward로 진단 요청을 보내고 즉시 종료한다. 이 경로는 Kubernetes 권한을 이용한 진단 터널이므로 운영 gateway 또는 NetworkPolicy 부정 data-plane 검증으로 계산하지 않는다. invocation Secret은 메모리에서 생성하고 cluster Secret에만 전달하며 로컬 journal·로그에 원문을 쓰지 않는다.

## 통과 판정

1. cluster/node/controller UID, generation, Ready·압력 상태·taint, filesystem 관측 신선도, GPU Pod/compute process 부재를 검사한다. 미확인 값을 정상으로 취급하지 않는다.
2. LWS UID→StatefulSet→Pod 소유 관계와 두 현재 rank를 확인한다. namespace/node UID를 다시 조회하고 실제 container imageID·containerID·restartCount0, 고정 command/args/resources/security/env와 모델 파일 hash를 대조한다. 이름·label만으로 소유권을 부여하지 않는다.
3. 각 rank의 vLLM 로그에서 world size2, DP0, PP0/1, PCP0, TP0을 확인한다. 고정 릴리스의 [rank 로그 형식](https://github.com/vllm-project/vllm/blob/v0.29.0/vllm/distributed/parallel_state.py)을 따른다. Pod Ready나 두 독립 모델 replica만으로 통과하지 않는다.
4. token 누락/오류가 /v1/models와 /v1/completions 양쪽에서401인지 확인하고, 올바른 token으로 고정 모델의 비어 있지 않은 생성 결과를 받는다. 최대8 token·비스트리밍 진단이며 품질/성능 평가는 아니다. 파일/로그/요청 수집 전후 Pod·container identity가 바뀌면 증거를 버린다.
5. worker를 UID precondition으로 삭제하고 실제 부분 readiness를 관측한다. leader/worker가 모두 새 UID로 바뀐 후 같은 파일·rank·인증·생성 요청 검사를 반복한다. 부분 준비 상태를 Ready로 표시하지 않는다. 운영 gateway withdrawal·stream 복구는 아직 검증하지 않는다.
6. namespace→Queue 순서로 UID·소유자 annotation을 확인해 제거하고 각각404를 확인한다. 이후 노드 신원·건강, 활성 GPU 요청 부재, 두 GPU compute process 부재를 다시 관측해야 accepted=true다. API 삭제만으로 GPU 반환이 확인됐다고 기록하지 않는다.

새 이미지 pull, 혼합 TITAN RTX/GB10의 kernel·메모리·NCCL·모델 엔진 호환은 **실행 전까지 미검증**이다. 이 실행기의 합성 HTTP/cluster 테스트를 실제 GPU 수용과 구분한다. 새로운 요청이 GPU를 차지하거나 반환 관측에 실패하면 보수적으로 미확정으로 남는다.

## 시간 제한·장애·정리

고정900초 절대 기한을 모든 Pod의 [프로세스 감시 코드](../../scripts/probes/serving_guard.py)에 전달한다. image pull 후 늦게 시작하거나 LWS가 새 Pod를 만들어도 만료된 기한이면 엔진을 시작하지 않는다. 실행 중에는 wall/monotonic 시간으로 제한하고 자식 process group에 TERM, 최대3초 후 KILL을 보낸다. CLI 종료 신호도 정리 경로로 연결한다.

StatefulSet은 Pod template의 activeDeadlineSeconds를 허용하지 않아 해당 필드를 넣지 않는다. 실제 서버 dry-run에서 LWS와 두 rank의 StatefulSet template3개가 수용되고 이후 GET404임을 확인했다. namespace는 UID를 확인한 기존 lws-system을 사용했다. 이 namespace는 시험용 webhook selector 대상이 아니므로 새 trial namespace의 webhook 동작 전체를 시험했다고 주장하지 않는다. [Kubernetes1.35.5 validation](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/apis/apps/validation/validation.go).

이 감시는 노드 정지·OS 중단·프로세스 탈출·중앙/노드 네트워크 단절에서도 GPU 반환을 보장하는 독립 fencing이 아니다. 프로세스가 끝나도 Pod가 재시작하며 GPU 요청을 유지할 수 있다. 따라서 삭제 확인과 후속 GPU 관측을 별도 조건으로 둔다. 정확한 allocation 종료 시각이나 Credit 정산을 만들지 않는다.

로컬 기록은0600 파일·fsync·atomic replace로 보존한다. POST 직전에 uncertain_create, 응답 후 UID를 기록한다. 이름 충돌은 덮어쓰지 않는다. 생성 응답이 유실된 최상위 namespace/Queue는 자동 채택·삭제하지 않고 미확정으로 남긴다. 자신의 확인된 namespace가 삭제되면 그 안의 응답 유실 자식은 정리된 것으로 취급한다. namespace 삭제가 불확실하면 Queue를 먼저 삭제하지 않는다. 프로세스 강제 종료 후에는 같은 journal의 `--cleanup-only`로 재개하며 UID나 소유 annotation이 달라졌으면 중단한다.

## 실행·검증 순서

기본 점검과 서버 dry-run은 GPU를 실행하지 않는다. output directory는 새 경로를 지정하여 이전 journal을 덮어쓰지 않는다.

```bash
.venv/bin/python scripts/validate_inference_live.py \
  --kubeconfig /home/san/.codex/attachments/2f28e0cb-c19f-4be8-a57b-7e2cf3aeeb32/test_cluster.yaml \
  --stack-record .local/serving-v037/stack-install.json \
  --directory .local/inference-next-preflight --server-dry-run
```

공간 확보 후 새 점검이 통과하면 같은 인자와 **새 directory**, `--server-dry-run` 대신 `--execute`로 실행한다. 오류/중단 후 정리는 원래 directory와 `--cleanup-only`를 사용한다. 이 절차는 제품 사용자용 API/CLI 실행 기능이 아니라 고정 모델 수용을 위한 운영자 도구다.

## 요구사항과 다음 개발

| 티켓 | 이번 결과 | 남은 기준 |
|---|---|---|
| R-04b-GPU 준비 / FR-87·AT-45 | 고정 파일 lock, 자동 환경 gate, 두 세대 rank/model/request 증거, UID 정리·반환 관측, 로컬 실패 경계·실제 dry-run | 공간 확보 후 실제 GPU 실행 전체 여정 |
| R-04c1 / FR-49·50·46 | 기존 지속 초안·quota/Credit preflight 유지 | 실제 승인·예약과 구분 유지 |
| R-04c2 | 기존 원장을 재사용할 실행 주체/attempt 연결 필요 | 검증된 profile/cluster binding, quota/Credit 원자 transaction, serving 전용 coordinator, grant/Unknown/정산 |
| R-04c3 | 진단 token 실패 검사는 준비됨 | 운영 invocation audience/gateway·NetworkPolicy 부정 시험·withdrawal/drain·독립 deadline |

후속 R-04c2는 별도 Credit 원장 복제로 해결하지 않는다. 기존 workload/attempt를 공통 회계 주체로 재사용하려면 serving 소유 경로를 batch scheduler/worker·cancel·복구에서 분리하는 migration·port 계약부터 검증한다. 이 연결 없이 진단 journal을 실행 승인 자료로 자동 수용하거나 serving capability를 켜지 않는다.
