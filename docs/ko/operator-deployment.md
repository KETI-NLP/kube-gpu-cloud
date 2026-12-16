# 프로덕션 배포 & 팀별 Hard Multi-Tenancy 격리

> **언어 선택**: [English](../guide/operator-deployment.md) · **한국어**

실제 운영 환경에 Kube GPU Cloud를 안전하게 배포하고 멀티 클러스터·멀티 팀을 하드 격리하는 운영자 가이드입니다.

---

## 1. 프로덕션 전용 런타임 (`deploy/prod/`)

로컬 데모(`docker-compose.demo.yml`)와 분리된 프로덕션 전용 [`deploy/prod/Dockerfile.prod`](../../deploy/prod/Dockerfile.prod) 및 [`deploy/prod/start_prod.py`](../../deploy/prod/start_prod.py)를 사용합니다:
- Mock 서비스 전면 제거(실 PostgreSQL DSN 필수)
- Non-root 컨테이너 사용자(`gpuplatform`)
- `websockets` 패키지 번들(실시간 JupyterLab/VS Code WebSocket 터널 지원)
- Autonomous Reconciler 데몬 기본 활성화(`60s`)
- 자체 TLS 인증서 지원(`GPU_PLATFORM_TLS_CERTFILE`, `GPU_PLATFORM_TLS_KEYFILE`)

---

## 2. 멀티 클러스터 Kubeconfig 암호화 등록

- RKE2, k3s, kubeadm, EKS, GKE, AKS kubeconfig(클라이언트 인증서 / Bearer 토큰) 지원
- `GPU_PLATFORM_VAULT_MASTER_KEY` 기반 `HKDF-SHA256-CTR + HMAC-SHA256` 암호화 저장
- **클러스터 등록** 페이지 상단에서 모든 클러스터 X.509 인증서 만료 잔여일(`D-XXX`)을 실시간 확인

---

## 3. 팀별 Hard Multi-Tenancy K8s 4종 격리 번들

**사용자 디렉터리 → Teams & Budgets** (또는 `POST /api/v1/teams/{team_id}/k8s-isolation`)에서 팀별 4종 K8s 격리 리소스를 생성·적용할 수 있습니다:

| 리소스 | 격리 역할 |
|---|---|
| **`Namespace`** (`gp-team-<slug>`) | 팀 전용 네임스페이스 + Pod Security Standards(`baseline` / `restricted`) 강제 |
| **`NetworkPolicy`** (`deny-cross-tenant-ingress`) | 타 팀 Pod 간 네트워크 트래픽 차단(팀 내부 NCCL 통신·DNS·컨트롤 플레인만 허용) |
| **`ResourceQuota`** (`team-compute-quota`) | K8s 레벨 GPU(`nvidia.com/gpu`) · CPU · RAM · 스토리지 · PVC 개수 상한 강제 |
| **`LimitRange`** (`team-default-limits`) | 컨테이너 기본 CPU/RAM 요청·상한 자동 적용 |
