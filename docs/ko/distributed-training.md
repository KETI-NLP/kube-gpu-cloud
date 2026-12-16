# 멀티노드 분산 학습 & DCGM XID 하드웨어 자가 치유

> **언어 선택**: [English](../guide/distributed-training.md) · **한국어**

여러 GPU 서버에 걸친 대규모 분산 학습 오케스트레이션과 하드웨어 장애 자동 복구 파이프라인 가이드입니다.

---

## 1. 멀티노드 분산 학습 오케스트레이터

엔드포인트: `POST /api/v1/distributed/jobs` (UI: **스케줄러 & 예약 → Multi-Node Distributed Training Orchestrator**, MCP: `gpu_launch_distributed_job`).

### 지원 백엔드 & 프레임워크

| 백엔드 | Kubernetes 리소스 | 특징 |
|---|---|---|
| `pytorchjob` | `kubeflow.org/v1` `PyTorchJob` | Kubeflow Training Operator 기반 Elastic `minReplicas`/`maxReplicas` 지원 |
| `volcano` | `batch.volcano.sh/v1alpha1` `Job` | `minAvailable: nnodes` 기반 Gang Scheduling 지원 |
| `indexed_job` | 네이티브 `batch/v1` `Job` (`Indexed`) | **별도 CRD 없이 모든 Kubernetes 클러스터에서 동작** (CRD 미설치 시 자동 폴백) |

지원 프레임워크: `torchrun_fsdp`(DDP/FSDP), `deepspeed_zero3`, `megatron_3d`, `grpo_rlhf`.

주요 자동화 기능:
- **네트워크 패브릭 인지 NCCL 튜닝**: `infiniband`/`roce` 선택 시 `NCCL_IB_DISABLE=0`, `ethernet` 시 `1`, `TORCH_NCCL_ASYNC_ERROR_HANDLING=1` 및 `16Gi` `/dev/shm` 자동 구성.
- **Headless Rendezvous Service**: `c10d` 통신용 포트 `29500` Headless Service 자동 생성.
- **Elastic Failover (`POST /api/v1/distributed/jobs/{id}/failover`)**: 장애 노드 발생 시 `restart_generation`을 증가시키고 장애 노드를 `exclude_nodes`(`nodeAffinity NotIn`)에 자동 추가하여 체크포인트(`/checkpoints/latest`)부터 재개합니다.

---

## 2. DCGM XID 하드웨어 자가 치유 파이프라인

엔드포인트: `POST /api/v1/ops/xid-events` (UI: **경보 · 운영 → DCGM XID Hardware Self-Healing**, MCP: `gpu_report_xid_event`).

| 심각도 | NVIDIA XID 코드 | 자동 치유 동작 (`auto_heal: true`) |
|---|---|---|
| **치명적 (`fatal`)** | `48`(DBE ECC), `63`/`64`(Row Remap), `74`(NVLink), `79`(Off-Bus), `94`/`95`(ECC) | 1. 장애 노드 자동 Cordon & `safe_drain`<br>2. 실행 중 Job 체크포인트 대피 & 미완료 장비일지 자동 마감<br>3. 영향받은 Job을 장애 노드 제외(`exclude_nodes`) 상태로 정상 노드에 자동 재큐잉<br>4. Slack / Discord / 서명 Webhook으로 긴급 알림 즉시 발송 |
| **성능 저하 (`degraded`)** | `13`, `31`(MMU Fault), `43`, `45`, `62` | 경보 로그 기록 및 운영 화면 표시 |
| **정보 (`info`)** | 기타 XID | 감사 로그 기록 |
