# 사용자 GPU checkpoint 실측 범위 — v0.84

기반 v0.83 `1e64d3c`의 사용자 CPU/RWO checkpoint 수용에 이어 실제 CUDA/NCCL을 검증한다.
사용자는 남은 전체 범위의 개발을 계속하도록 지시했다. 기존34개 보존 DB는 열지 않고
`.local/workloads-v084/live/`의 새 DB/agent/API/worker만 사용한다.

2026-09-21 KST 읽기 전용 nvidia-smi 관측에서 workstation1 TITAN RTX610.43.02,
spark-6bd6 GB10580.95.05 모두 compute process 없음/util0%를 확인했다. GB10 메모리는
N/A이며 추정하지 않는다. 실행 직전 node/기존 controller UID·Ready/pressure·GPU
광고/기존 Pod 요청량·캐시 이미지·현재 GPU 점유를 다시 확인한다.

- tag `8421a012ab`, 새 `gpu-platform-dev-p-voltrain-8421a012ab` namespace.
- 기존과 같은21bootstrap·전용1Gi RWO PVC2/replica2, 먼저 CPU write/read/remount4Job.
- GPU는 두 노드 각1개·총2개, CPU 각2core/RAM4Gi, 동시2rank, 순차3attempt/6rank Job.
- baseline4step, save2step, explicit child restore2→4step. 각 상한60초,
  source+restore 계보의 잔여 시간·quota/Credit은 기존 규칙을 유지한다.
- 고정 digest의 기존 두 NGC 이미지만 사용한다. 새 이미지/model 다운로드·host 변경은0이다.
- 사용자가 제출한 GPU 예제는 `torch.cuda.device_count()==1`, CUDA model/tensor,
  NCCL DDP/all_gather를 사용한다. RDMA/동일 호스트 P2P 요구 없이 Socket 경로를 시험한다.
- JSON checkpoint는 사용자 코드가 저장·해석한다. 플랫폼은 model format을 강제하지 않는다.
- GPU-ms + CPU-millicore-ms/1000을 μC로 차감하는 시험 가격, memory 가격0.
  새 내부 예산에서 양 meter·3hold Released·보류0·immutable ledger/charge 일치를 확인한다.
- 저장·복원 수치1.5/1.875, baseline1.875, 양 rank SDK ACK/Retired·Restorable,
  새 Pod UID와 동일 승인 PVC/PV UID를 검증한다.
- 종료 후 UID 조건부 workload/저장소/namespace/전용 RBAC·Queue 회수, PV/Longhorn
  volume 부재·SA401 확인, API/worker/agent/새 DB 정지. 기존 controller는 유지한다.

실패 시 결과·원본·회계는 보존하며 타 사용자의 GPU 작업을 중지하지 않는다.
이 시험은 작은 사용자 모델의2노드·60초 수용이다. 장기 학습/임의 모델 호환·ETA SLA,
CSI HA·node loss·독립 물리 반환·호스트 filesystem 수리·추론 수용과 구분한다.

실행기는 `validate_user_gpu_checkpoint_live.py`이며 plan만 생성한 뒤 정확한 plan SHA와
명시 execute로 실행한다. 원시 결과는 `.local/workloads-v084/`에 기록한다.
