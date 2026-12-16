# Kube GPU Cloud 한국어 문서 (`v4.36.0`)

> **언어 선택**: [English (Default)](../index.md) · **한국어 (Korean)**

**Kube GPU Cloud** (`KETI-NLP/kube-gpu-cloud`)는 온프레미스·하이브리드 Kubernetes GPU 클러스터를 **멀티 클러스터 AI/GPU 클라우드**로 통합 운영하는 오픈소스 플랫폼입니다.  
Blackwell, H200/H100, A100, V100, TITAN RTX, GB10 및 CPU 전용 노드를 단일 Control Plane으로 통합하여 다음 기능을 SSH 없이 제공합니다:

- **APEX v5 혼합 CPU+GPU 스케줄러** & **NVIDIA DRA v1** 자동 감지
- **원클릭 Live GPU 워크스페이스** (JupyterLab · VS Code Web · TensorBoard, **WebSocket 터널링**, Git 자동 클론, 공용 Pip/HF 캐시)
- **멀티노드 분산 학습** (`PyTorchJob`, `VolcanoJob`, CRD 무의존 `IndexedJob`) — NCCL 자동 튜닝 & Elastic Failover
- **3-Tier 스토리지 & 레지스트리 허브** (NVMe · Managed/Adopted PVC + CSI 스냅샷 · S3/NFS · Zero-SSH 파일 브라우저 · SHA-256 청크 업로드 & AWS SigV4 Presigned URL)
- **연구 과제(`Grant`) 정산 & i-Tube 22컬럼 장비일지(`.xlsx`)** — 노드별 커스텀 태그 & 사용자 기본값 자동입력
- **무인 자율 운영**: 60초 주기 **Background Reconciler 데몬**, **DCGM XID 하드웨어 자가 치유**, **2단계 좀비 GPU 자동 회수기**, **통합 Admin 승인 인박스**, **인증서 만료 모니터** & **Slack/Discord/HMAC Webhook 알림**
- **팀별 Hard Multi-Tenancy K8s 격리** (`Namespace` + `NetworkPolicy` + `ResourceQuota` + `LimitRange`)
- **82개 Streamable HTTP MCP 도구 (`/mcp`)**

---

## 라이브 웹 콘솔 미리보기

![Kube GPU Cloud 한국어 대시보드 (다크 모드)](../assets/images/ui-overview-ko-dark.png)

| 라이트 테마 | 멀티 클러스터 패브릭 토폴로지 | 무인 자율 운영 & XID 자가 치유 |
|---|---|---|
| ![라이트 오버뷰](../assets/images/ui-overview-light.png) | ![패브릭 토폴로지](../assets/images/ui-fabric-topology.png) | ![자율 운영](../assets/images/ui-autonomous-ops.png) |

---

## 역할별 시작 가이드

| 역할 | 추천 문서 | 주요 내용 |
|---|---|---|
| **플랫폼 관리자 / 운영자** | [1분 빠른 시작](quickstart.md) → [프로덕션 배포](operator-deployment.md) | `./install.sh` 설치, kubeconfig 등록, 팀 격리, 알림·DR 백업 설정 |
| **ML / AI 연구자** | [ML 연구자 가이드](researcher-guide.md) → [분산 학습](distributed-training.md) | 스마트 GPU 할당, JupyterLab/VS Code 실행, 데이터 업로드, Loss 비교, 멀티노드 학습 |
| **AI 에이전트 사용자 (MCP)** | [AI 에이전트 · MCP 가이드](mcp-ai-agent-guide.md) | Antigravity · Cursor · Claude · Gemini CLI에 `/mcp`와 `gp_sk_...` 키 연결 |
| **연구실 / 과제 책임자** | [연구 과제 & i-Tube 장비일지](grants-and-equipment-logs.md) | 노드 태그 지정, 자동 작성 장비일지, 과제별 `.xlsx` 정산 리포트 출력 |
| **SRE / 클러스터 운영** | [자율 운영 · 자가 치유](autonomous-ops.md) | Reconciler 데몬, XID 자동 격리, 2단계 좀비 회수기, 승인 인박스, 인증서 만료 경고 |

---

## 1분 빠른 시작

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
./install.sh
```

설치 후 **`http://localhost:8000/ui`** 에 접속하여 클러스터 kubeconfig를 등록하고 바로 시작하세요.
