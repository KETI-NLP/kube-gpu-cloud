# 1분 빠른 시작 가이드

> **언어 선택**: [English](../guide/quickstart.md) · **한국어**

Docker Compose(외부 Kubernetes GPU 클러스터 연동 권장), Helm(클러스터 내부 설치), 또는 Zero-GPU 로컬 샌드박스 중 원하는 방식으로 **Kube GPU Cloud `v4.36.0`** 을 1분 만에 띄울 수 있습니다.

---

## 방법 1: 1분 프로덕션 Docker Compose (권장)

**PostgreSQL 16 + Redis 7 + 프로덕션 전용 Zero-Mock Control Plane**(`deploy/prod/Dockerfile.prod`)을 원커맨드로 실행합니다.

```bash
git clone https://github.com/KETI-NLP/kube-gpu-cloud.git
cd kube-gpu-cloud
./install.sh
```

`./install.sh`가 자동으로 수행하는 작업:
1. 안전한 `0600` 권한 `.env` 생성 (PostgreSQL 비밀번호 및 256-bit `GPU_PLATFORM_VAULT_MASTER_KEY` 자동 발급)
2. `docker compose up -d --build`로 프로덕션 스택 빌드 및 기동
3. `http://127.0.0.1:8000/livez` 준비 상태 확인 후 접속 URL 출력

포트 변경 예시:
```bash
./install.sh --port 8080
```

---

## 방법 2: Kubernetes Helm 차트 설치

활성화된 `kubectl` 클러스터에 바로 배포합니다:

```bash
./install.sh --mode helm --namespace gpu-platform
```

---

## 방법 3: Zero-GPU 3분 로컬 샌드박스

GPU가 없는 노트북에서 전체 UI·스케줄러·FinOps·OpenAI 게이트웨이를 체험합니다:

```bash
docker compose -f docker-compose.demo.yml up --build
```

---

## 최초 접속 후 3분 설정 순서

1. **`/ui` 접속**: `http://localhost:8000/ui`를 열면 최초 실행(`has_users: false`) 시 **PlatformSuperAdmin** 계정 생성 마법사가 자동으로 나타납니다.
2. **Kubernetes 클러스터 등록**: **관리 · 보안 → 클러스터 등록 (Kubeconfig)** 에서 kubeconfig YAML/JSON을 업로드 또는 붙여넣고 **Test Connection First → + Register Cluster** 를 클릭합니다.
   - *공유기 포트포워딩/NAT 환경이라면*: **API Server URL Override** 에 외부 주소(예: `https://<IP>:26443`)를 입력하고 **Skip TLS Verify** 를 체크하세요.
3. **팀 · 가드레일 · 사용자 생성**: **사용자 디렉터리** 에서 팀별 월간 예산·동시 GPU 쿼터·가드레일을 설정하고 연구원 계정을 발급합니다.
4. **AI 에이전트 연결 (선택)**: **AI 에이전트 연결 (MCP)** 에서 개인 `gp_sk_...` 키를 발급받아 에이전트 설정에 복사합니다.

---

## 헤드리스 모드 (웹 UI 비활성화)

브라우저 콘솔(`/ui`)을 완전히 끄려면 `GPU_PLATFORM_UI_ENABLED=false`로 설정하세요. 모든 REST API, `gpuctl` CLI, 82개 MCP 도구는 그대로 동작합니다.
