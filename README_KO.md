# Kube GPU Cloud (`KETI-NLP/kube-gpu-cloud`)

> **[English README (Default)](README.md)** · **[한국어 문서 포털](https://keti-nlp.github.io/kube-gpu-cloud/ko/)** · **[English Docs](https://keti-nlp.github.io/kube-gpu-cloud/)**

[![Release](https://img.shields.io/badge/release-v4.36.0-blue)](docs/releases/v4.36.0.md)
[![CI Quality](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml/badge.svg)](https://github.com/KETI-NLP/kube-gpu-cloud/actions/workflows/ci-quality.yml)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-009688)](https://keti-nlp.github.io/kube-gpu-cloud/ko/)
[![Kubernetes](https://img.shields.io/badge/kubernetes-%3E%3D1.34%20(DRA)-326CE5)](docs/ko/architecture.md)
[![MCP](https://img.shields.io/badge/MCP-82%20Tools-6366F1)](docs/ko/mcp-ai-agent-guide.md)

**Kube GPU Cloud**는 온프레미스·하이브리드 Kubernetes GPU 클러스터를 **엔터프라이즈 멀티 클러스터 AI/GPU 클라우드**로 통합 운영하는 오픈소스 플랫폼입니다.  
Blackwell, H200/H100, A100, V100, TITAN RTX, GB10 및 CPU 전용 서버까지 이기종 자원을 하나로 묶어 **APEX v5 혼합 CPU+GPU 스케줄링**, **NVIDIA DRA v1**, **원클릭 GPU 워크스페이스(WebSocket IDE)**, **멀티노드 분산 학습**, **무인 자율 운영·DCGM XID 자가 치유**, **연구 과제·i-Tube 22컬럼 장비일지**, 그리고 **82개 Streamable HTTP MCP 도구**를 SSH 없이 제공합니다.

### 실제 웹 콘솔 미리보기 (`v4.36.0`)

![Kube GPU Cloud 한국어 대시보드 (다크 모드)](docs/assets/images/ui-overview-ko-dark.png)

| 멀티 클러스터 패브릭 토폴로지 & 라이브 텔레메트리 | 무인 자율 운영 · 알림 · DCGM XID 자가 치유 |
|---|---|
| ![패브릭 토폴로지](docs/assets/images/ui-fabric-topology.png) | ![자율 운영 콘솔](docs/assets/images/ui-autonomous-ops.png) |

*다크/라이트 테마와 영문/한국어 실시간 언어 전환을 기본 지원합니다.*

---

## 1분 프로덕션 설치

단 한 줄로 **PostgreSQL 16 + Redis 7 + 프로덕션 전용 Control Plane(`deploy/prod/Dockerfile.prod`)** 을 기동합니다.

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
./install.sh
```

| 설치 모드 | 명령어 | 권장 용도 |
|---|---|---|
| **프로덕션 Docker Compose** | `./install.sh` | 외부 Kubernetes 클러스터 kubeconfig를 1분 만에 등록·운영 |
| **Kubernetes Helm 차트** | `./install.sh --mode helm` | 클러스터 내부 네이티브 설치 (`deploy/gpu-platform`) |
| **Zero-GPU 3분 로컬 샌드박스** | `docker compose -f docker-compose.demo.yml up --build` | GPU 없는 노트북에서 가상 GPU·Mock vLLM 체험 |
| **헤드리스 API / CLI / MCP 전용** | `GPU_PLATFORM_UI_ENABLED=false` | 웹 콘솔(`/ui`) 비활성화, 순수 API/CLI/MCP 모드 |

설치 완료 후 접속 주소:
- **웹 콘솔**: `http://localhost:8000/ui` (클러스터 kubeconfig 등록 · 팀/가드레일 설정 · 개인 API 키 발급)
- **원격 MCP 엔드포인트**: `http://localhost:8000/mcp` (82개 AI 에이전트 도구, 로컬 CLI 설치 불필요)
- **OpenAPI 문서**: `http://localhost:8000/api/v1/extensions/docs`

---

## 핵심 기능 요약 (`v4.36.0`)

| 영역 | 주요 기능 |
|---|---|
| **멀티 클러스터 & 관찰성** | 암호화 kubeconfig 등록(`HKDF + HMAC-SHA256`), NAT/포트포워딩 API URL 오버라이드, X.509 인증서 만료 모니터(`D-30`/`D-7`), 실시간 GPU·NVLink·PCIe 토폴로지, 서비스 배치도 및 SM/VRAM/온도/전력 텔레메트리 |
| **스케줄링 & 스마트 할당** | **APEX v5** 혼합 CPU+GPU 스케줄러(CPU-Only 라우팅, Anti-Stranding, Fair-Share, 4-Eyes 승인), 물리 기반 5차원 스마트 GPU 할당기, 시각적 예약 캘린더, 서버별 커스텀 태그(`benchmark`, `itube-tracked`) |
| **워크스페이스 & 실험 추적** | 원클릭 **JupyterLab / VS Code Web / TensorBoard** Pod 배포(DRA v1 자동 감지), **HttpOnly 쿠키 + 양방향 WebSocket 터널링**, Git 자동 클론(`initContainer`), 공용 Pip/HF 캐시(`/root/.cache`), 다중 실험 Loss Curve 오버레이 비교 |
| **멀티노드 분산 학습** | **Kubeflow `PyTorchJob` · `VolcanoJob` · CRD 무의존 K8s `IndexedJob`** 자동 생성/배포, `torchrun`/DeepSpeed ZeRO-3, NCCL IB/Ethernet 튜닝 및 노드 장애 시 체크포인트 기반 **Elastic Failover** |
| **3-Tier 스토리지 & 레지스트리** | Tier-1 NVMe, Tier-2 Managed/Adopted PVC + CSI 스냅샷/복원 + TTL GC, Tier-3 S3/MinIO/NFS, Zero-SSH 파일 브라우저, **SHA-256 Resumable 청크 업로드**, **AWS SigV4 Presigned URL**, 멀티 클러스터 컨테이너 레지스트리 허브 |
| **연구 과제 & i-Tube 장비일지** | 연구 과제(`Grant`)별 GPU-hr/비용/장비일지 통합 정산 리포트(`.xlsx`/`.csv`/JSON), 국가연구시설장비 **i-Tube 22컬럼 표준 엑셀(`.xlsx`)** 자동 생성, 2단계 자동 초안/완료 기록 및 사용자 기본값 프로필 자동입력 |
| **무인 자율 운영 & 자가 치유** | 60초 주기 **상시 백그라운드 Reconciler 데몬**, **2단계 좀비 GPU 자동 회수기**(`keep-alive` 예외), **DCGM XID 하드웨어 자가 치유**(XID 48/64/74/79/94/95 자동 격리·재큐잉·알림), **통합 Admin 승인 인박스**, 노드 `Cordon/Safe Drain/Uncordon`, **Slack/Discord/HMAC 서명 Webhook 알림**, 서명된 DR 백업 스냅샷 |
| **보안 & Hard Multi-Tenancy** | 팀별 월간 예산·동시 GPU 쿼터, OpenRouter 스타일 가드레일, Hybrid IAM, 팀별 **K8s 4종 격리 번들**(`Namespace` + `NetworkPolicy` + `ResourceQuota` + `LimitRange`), PII 가드레일 내장 OpenAI 게이트웨이 |
| **AI 에이전트 연동 (MCP)** | 서버 내장 **Streamable HTTP MCP (`/mcp`)** 82개 도구 — Antigravity, Cursor, Claude Desktop, Windsurf, Gemini CLI에 URL과 `gp_sk_...` 키만 등록하면 즉시 사용 |

---

## AI 에이전트 10초 연결 (MCP)

웹 콘솔 `/ui` → **AI 에이전트 연결 (MCP)** 에서 개인 API 키를 발급한 뒤 에이전트 설정에 붙여넣으세요:

```json
{
  "mcpServers": {
    "kube-gpu-cloud": {
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer gp_sk_your_personal_key"
      }
    }
  }
}
```

---

## 한국어 문서 바로가기

- [한국어 문서 홈](docs/ko/index.md)
- [1분 빠른 시작 가이드](docs/ko/quickstart.md)
- [ML 연구자 가이드 (스마트 할당 · 워크스페이스 · 스토리지 · Loss 비교)](docs/ko/researcher-guide.md)
- [AI 에이전트 & MCP 82개 도구 가이드](docs/ko/mcp-ai-agent-guide.md)
- [멀티노드 분산 학습 & DCGM XID 자가 치유](docs/ko/distributed-training.md)
- [연구 과제(Grant) & i-Tube 22컬럼 장비일지 가이드](docs/ko/grants-and-equipment-logs.md)
- [무인 자율 운영 · 알림 · 승인 인박스 · 노드 유지보수](docs/ko/autonomous-ops.md)
- [프로덕션 배포 · Hard Multi-Tenancy · DR 백업](docs/ko/operator-deployment.md)
- [시스템 아키텍처 & 보안 모델](docs/ko/architecture.md)
- [API · CLI · 환경 변수 레퍼런스](docs/ko/api-cli-reference.md)
- [최신 릴리스 노트 (`v4.36.0`)](docs/releases/v4.36.0.md)
