# `gpuctl` CLI 전체 레퍼런스

`gpuctl` (또는 `gpu-platform`)는 브라우저 UI 없이도 Kube GPU Cloud의 모든 기능을 제어할 수 있는 공식 CLI입니다.

---

## 1. 전역 옵션 (Global Options)

| 옵션 | 환경 변수 | 기본값 | 설명 |
|---|---|---|---|
| `--url <URL>` | `GPU_PLATFORM_URL` | `http://127.0.0.1:8000` | Control Plane API 엔드포인트 |
| `--api-key <KEY>` | `GPU_PLATFORM_API_KEY` | *(없음)* | 헤드리스 `gp_sk_...` Scoped API Key (최우선 적용) |
| `--token-file <PATH>` | `GPU_PLATFORM_TOKEN_FILE` | `.local/alice.token` | Bearer OIDC 토큰 파일 경로 |
| `--credential-context <PATH>` | `GPU_PLATFORM_CREDENTIAL_CONTEXT` | *(없음)* | OIDC 자격 컨텍스트 파일 |
| `--output <json\|table>` | - | `json` | 출력 형식 (`json` 스크립트용 / `table` 사람 가독성용) |
| `--ca-file <PATH>` | - | *(없음)* | 사설 CA 인증서 파일 |
| `--ca-sha256 <HEX>` | - | *(없음)* | 고정(Pinned) TLS CA SHA-256 지문 |
| `--connect-address <IP:PORT>` | - | *(없음)* | URL Host/SNI를 유지한 루프백 TCP 연결 |

---

## 2. 인증 & 상태 진단

```bash
# OIDC Device Code 또는 브라우저 PKCE 로그인 (0600 토큰 파일 저장)
gpuctl login --issuer <OIDC_URL> --client-id <CLIENT_ID> --flow device|pkce

# 서버 버전, 동작 모드(full/headless), 영속 백엔드(postgres/sqlite/memory), 기능 목록
gpuctl version

# 실시간 API 가용성 SLO · P95 지연 · 에러 버짓
gpuctl slo

# 현재 인증된 사용자 및 권한 확인
gpuctl whoami
```

---

## 3. Scoped API Keys (`gpuctl keys`)

```bash
gpuctl keys list
gpuctl keys create --name <NAME> --scope inference:only --scope blueprints:read --ttl-days 30
gpuctl keys rotate <KEY_ID>
gpuctl keys revoke <KEY_ID>
```

---

## 4. 워크스페이스 & 블루프린트 (`gpuctl workspaces`, `gpuctl blueprints`)

```bash
# 원클릭 GPU 워크스페이스
gpuctl workspaces list [--project-id <PROJECT_UUID>]
gpuctl workspaces create --project-id <PROJECT_UUID> --ide jupyterlab|vscode --gpus 1 --idle-timeout-minutes 30
gpuctl workspaces stop <WORKSPACE_ID>

# 검증된 워크로드 블루프린트 앱스토어
gpuctl blueprints list
gpuctl blueprints preview <BLUEPRINT_ID> [--gpus 2] [--hours 4] [--gpu-sku NVIDIA-H100-80GB]
```

---

## 5. GPU 캘린더 예약 (`gpuctl calendar`)

```bash
gpuctl calendar list [--all]
gpuctl calendar availability --gpu-sku NVIDIA-H100-80GB --start-at <ISO8601> --end-at <ISO8601>
gpuctl calendar book --title <TITLE> --gpu-sku NVIDIA-H100-80GB --gpus 4 --start-at <ISO8601> --end-at <ISO8601>
gpuctl calendar cancel <RESERVATION_ID>
```

---

## 6. 공유 모델·데이터셋 레지스트리 (`gpuctl artifacts`)

```bash
gpuctl artifacts list [--kind model|dataset] [--tag <TAG>]
gpuctl artifacts register --kind model --name <NAME> --version <VER> --source-uri hf://... --sha256 <64HEX> --size-gib 15.2
gpuctl artifacts sync-nodes <ARTIFACT_ID> --node <NODE_1> --node <NODE_2>
```

---

## 7. 텔레메트리 · 로그 · 이상 탐지 (`gpuctl telemetry`)

```bash
gpuctl telemetry show <WORKLOAD_ID>
gpuctl telemetry logs <WORKLOAD_ID> --tail 100
gpuctl telemetry anomalies [--baseline 50000]
```

---

## 8. 과금 · 조직 · 운영 (`gpuctl billing`, `orgs`, `webhooks`, `maintenance`, `cluster`)

```bash
# 요금표 및 월간 Chargeback 리포트
gpuctl billing rate-card
gpuctl billing report [--month YYYY-MM] [--csv]

# 조직 및 OIDC 그룹 권한 해석
gpuctl orgs list
gpuctl orgs create --name <ORG_NAME> --gpu-quota 32 --budget 50000000
gpuctl orgs oidc-resolve --group okta:ml-leads --group okta:ml-researchers

# Webhook & Dead-Letter Queue (DLQ)
gpuctl webhooks list
gpuctl webhooks create --url <HTTPS_URL> --topic budget.warning --topic cost.anomaly --hmac-secret <SECRET>
gpuctl webhooks delete <SUB_ID>
gpuctl webhooks dlq [--all]
gpuctl webhooks replay <DELIVERY_ID>

# 유지보수 창
gpuctl maintenance list
gpuctl maintenance schedule --node <NODE> --start-at <ISO8601> --end-at <ISO8601> --reason "driver-upgrade"

# 멀티클러스터 사전 진단 · 부트스트랩 · 플릿 집계
gpuctl cluster preflight --kubeconfig <KC> --write-values cluster-values.json
gpuctl cluster bootstrap --kubeconfig <KC> --namespace gpu-platform --apply
gpuctl --output table cluster fleet --target <KC1>::<CTX1> --target <KC2>::<CTX2>
```

---

## 9. 코어 워크로드 · 서빙 · 크레딧 · 접근 리스

```bash
gpuctl workload submit / list / show / cancel
gpuctl serving ...            # LeaderWorkerSet 서빙 배포·정산·DRA 증명
gpuctl credit grant / entries # 크레딧 부여 및 원장 조회
gpuctl quota show / update    # 프로젝트 쿼터 관리
gpuctl access lease ...       # 단기 범위 한정 클러스터 접근 리스(AccessLease)
```


---

## `v2.3` – `v3.7` 확장 CLI 명령 요약

| 명령 그룹 | 대표 사용 예시 | 설명 |
|---|---|---|
| **자유도 · 앱 · 스마트 슬롯 · 인보이스 (`v3.7`)** | `gpuctl apps deploy --name rag-demo --framework gradio`<br>`gpuctl automations list` · `gpuctl invoices list`<br>`gpuctl calendar find-slots --gpus 4 --hours 4 --auto-book` | 사내 AI 데모 앱(Scale-to-Zero), IF-THEN 자동화 룰, 과제별 공식 인보이스, 캘린더 스마트 빈 슬롯 추천/자동 예약 |
| **일상 UX · 코파일럿 · 팀 온보딩 (`v3.6`)** | `gpuctl ask "좀비 GPU 찾아줘"` · `gpuctl estimate --gpus 4 --hours 6`<br>`gpuctl connect <ws_id> --ide vscode`<br>`gpuctl init-team --name vision-lab --budget 500000`<br>`gpuctl checkpoints list` · `gpuctl checkpoints prune --workload qwen-sft` | 폐쇄망 한/영 자연어 코파일럿, 최단/오프피크/Spot 비교 어드바이저, Zero-SSH IDE 연결 프로파일, 6종 일괄 팀 온보딩, 체크포인트 카탈로그/보존 정리 |
| **자율 운영 · 마이그레이션 · Eval (`v3.5`)** | `gpuctl monitor reap-idle --dry-run` · `gpuctl monitor digest`<br>`gpuctl import-slurm train.sbatch --submit`<br>`gpuctl env create --name llm --base-image pytorch:... --pip vllm`<br>`gpuctl evals list` · `gpuctl budgets set-cap --team-id nlp --monthly-limit 100000` | Idle-GPU Auto-Reaper·일간 다이제스트, Slurm 1-Click 이주, SHA-256 환경 레시피(Kaniko), A/B Eval 조회, 팀 월간 예산 하드 캡 |
| **라이브 클러스터 모니터링 (`v3.4`)** | `gpuctl monitor overview` · `gpuctl monitor nodes`<br>`gpuctl monitor gpus` · `gpuctl monitor idle-radar`<br>`gpuctl monitor alerts` · `gpuctl monitor ack <alert_id>` | 실시간 노드·GPU 상태, 할당-유휴 좀비 GPU 레이더, 내장 경보 조회 및 확인(Ack) |
| **멀티 컨텍스트 & 모니터** | `gpuctl context add lab --url https://...`<br>`gpuctl context use lab`<br>`gpuctl top` | 다중 클러스터 프로파일 전환(`~/.gpuctl/contexts.json`, `0600`) 및 실시간 상태 요약 |
| **1-Click 실행 & 모델 서빙** | `gpuctl run --gpus 2 -- python train.py`<br>`gpuctl run --clone <run_id> --gpus 4`<br>`gpuctl deploy hf://Qwen/Qwen2.5-72B-Instruct` | `.gpignore`·환경캐시 기반 즉시 실행/복제 및 Hugging Face 자동 FP8/TP 서빙 배포 |
| **스토리지·시크릿·진단** | `gpuctl volumes create --name hf-cache --size-gib 500`<br>`gpuctl secrets set HF_TOKEN --value hf_...`<br>`gpuctl diagnose --logs-file err.log` | RWX 공유 볼륨/스냅샷, 암호화 시크릿 금고(자동 마스킹), OOM/XID/NCCL 실패 자동 진단 |
| **지능형 스케줄러 & IAM** | `gpuctl scheduler partitions`<br>`gpuctl scheduler simulate`<br>`gpuctl iam roles` · `gpuctl iam eval` | 10종 스케줄링 알고리즘·파티션·What-If 시뮬레이션·7 프리셋 + AWS 스타일 하이브리드 IAM |
| **AI 학습·GRPO·페더레이션** | `gpuctl training plan-3d --params-b 70`<br>`gpuctl training plan-grpo --params-b 32`<br>`gpuctl federation route --gpus 8` | 3D 병렬화(`TP×PP×DP+ZeRO`), GRPO/RLHF 동거 배치, 멀티클러스터 글로벌 라우팅 |
| **LLMOps · 거버넌스 · 용량** | `gpuctl experiments diff <run_a> <run_b>`<br>`gpuctl llmops export-flywheel --format dpo`<br>`gpuctl guardrails eval-tool deploy_production`<br>`gpuctl capacity roi --gpus 8 --utilization 85`<br>`gpuctl dr export` | 폐쇄망 실험 Diff, 프로덕션 DPO 데이터 플라이휠, 에이전트 Tool 가드레일, Buy-vs-Burst ROI, 서명된 DR 백업 |
| **자율 리컨사일러 & 멀티모달** | `gpuctl reconciler status` · `gpuctl reconciler run-once`<br>`gpuctl multimodal generate-image "H100 rack"`<br>`gpuctl mcp-serve` | 백그라운드 자율 조정 데몬 조회/실행, Flux/SDXL 이미지 생성, AI 에이전트용 MCP 서버 |
| **지능형 자동 GPU 할당 & 실 실행 엔진 (`v4.0.0`)** | `gpuctl allocate --workload-type finetuning_lora --params-b 14 --objective min_cost --dry-run`<br>`gpuctl execution journal` · `gpuctl execution upstreams` · `gpuctl execution probe`<br>`gpuctl storage stats` · `gpuctl storage gc --retention-days 30 --dry-run` | 워크로드 VRAM·TFLOPS 물리 계산 기반 최적 GPU 매칭/원자적 할당, Zero-SSH K8s 액추에이터 저널, 업스트림 추론 서버 프로브, 확장 저장소 통계/보존 GC |
| **로컬 사용자 & RBAC 디렉터리 (`v4.1.0`)** | `gpuctl users list`<br>`gpuctl users create --username alice --password '...' --role Researcher --team nlp` | 7대 프리셋 역할 기반 로컬 사용자 계정 조회·생성 및 IAM 바인딩 자동 동기화 |
| **클러스터 토폴로지 & 모니터링 (`v4.2.0`–`v4.3.0`)** | `gpuctl monitor clusters`<br>`gpuctl monitor topology`<br>`gpuctl monitor topology-sync --mode auto` | 멀티클러스터 목록·패브릭 구성도(IB/Ethernet·NVLink/PCIe·`topo -m` 매트릭스) 조회 및 실시간 동기화 |
