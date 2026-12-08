# 지능형 스케줄러 & 하이브리드 IAM 권한 가이드 (`v2.4.0`)

**Kube GPU Cloud**는 10종의 플러그인형 GPU 스케줄링 알고리즘, Slurm 스타일 Partition(큐), 그리고 **7개 프리셋 역할 + AWS IAM 스타일 세분화 정책(Hybrid IAM)** 을 결합해 소규모 연구실부터 대규모 엔터프라이즈 AI 클러스터까지 유연하게 운영할 수 있습니다.

---

## 1. 하이브리드 IAM 권한 모델 (프리셋 역할 + AWS 스타일 정책)

### 7개 기본 프리셋 역할 (10초 설정)
`gpuctl iam roles` 또는 `GET /api/v1/iam/roles`로 바로 조회·바인딩할 수 있습니다.

| 프리셋 역할 | 대상 | 핵심 권한 | 안전 가드레일 |
|---|---|---|---|
| `platform_admin` | 인프라 운영자 | 클러스터 정책·Partition·노드 번인·전체 쿼터 관리 | 감사 원장 변조/삭제는 원천 `Deny` |
| `org_admin` | 연구실장·본부장 | Org 내 팀 쿼터·대여 승인·대형/긴급 승인·FinOps | **4-Eyes(`require_not_owner`)**: 본인 잡 자가 승인 금지 |
| `team_lead` | 팀장·과제책임자 | `high` 우선순위·월간 긴급 패스(`expedite`)·팀 API Key | `borrowed_and_own_team` 범위 선점만 허용 |
| `researcher` | 일반 연구원 | `normal`/`spot` 잡·DAG·Job Array·워크스페이스·아티팩트 | `spot_only`, 본인 잡 취소/재현만 허용 |
| `inference_app` | 프로덕션 AI 앱 | `/v1/chat/completions`, `/v1/embeddings`, `/v1/batches`만 허용 | 스케줄러·워크스페이스 접근 불가 |
| `ai_agent_mcp` | Claude/Gemini/Cursor MCP | 큐 설명(`explain`), 시뮬레이션(`simulate`), 진단, 플랜만 허용 | 선점·승인·노드 격리·정책 변경 명시적 `Deny` |
| `auditor_finops` | 보안감사·재무 담당 | SIEM 감사 해시체인·SOC2 번들·Chargeback 읽기 전용 | 모든 실행·변경 액션 차단 |

### AWS 스타일 커스텀 정책 & Permission Boundary
평가 순서는 **`Explicit Deny > Explicit Allow > Default Deny`** 이며, `permission_boundary_policy_id`를 바인딩하면 어떤 역할이 추가되더라도 경계 상한(예: `max_gpus: 4`)을 초과할 수 없습니다.

```bash
# 프리셋 역할 목록 확인
gpuctl iam roles

# Dry-Run 권한 시뮬레이션
gpuctl iam eval --principal user:alice --action jobs:submit --resource gp:org/keti:queue/train-shared
```

---

## 2. 10종 플러그인형 스케줄링 알고리즘 & What-If 시뮬레이터

| 알고리즘 | 추천 상황 | 핵심 동작 |
|---|---|---|
| `fifo` | 단순·예측 가능한 선착순 | 제출 순서 우선 (긴급 패스 예외) |
| `priority` | 티어 중심 운영 | `emergency > high > normal > spot` + 기아 방지 에이징 |
| `drf` | GPU·CPU·RAM 혼합 워크로드 | Dominant Resource Fairness로 다차원 공정성 보장 |
| `fair_share_decay` | 다수 팀 장기 공정성 (Slurm 방식) | 최근 사용량에 반감기 적용해 덜 쓴 팀 우선 |
| `sjf_fast_lane` | 대화형 디버깅 + 대형 학습 혼재 | `<= 2 GPU`, `<= 30분` 짧은 잡 즉시 통과 |
| **`easy_backfill`** | 대형 Gang 학습 + 소형 잡 혼재 | 선두 대형 잡 시작 시각을 지연시키지 않는 소형 잡을 빈 GPU에 즉시 끼워 실행 |
| **`tiresias_las`** | 실행 시간 추정이 어려운 연구 환경 | 실제 소비한 `GPU × 경과시간`이 적은 잡 우선 (시간 어뷰징 면역) |
| **`deadline_edf`** | 마감 시간이 명확한 실험·배치 | 마감 여유(`slack`)가 촉박할수록 우선순위 상승 + 달성 가능성 검증 |
| **`heterogeneity_affinity`** | H100/A100/L4 이기종 혼합 클러스터 | `llm_fp8` 등 SKU 가속 배수가 큰 잡을 상위 GPU에 우선 매칭 |
| **`multifactor`** | 운영자 커스텀 튜닝 | `w_age`, `w_fairshare`, `w_tier`, `w_deadline`, `w_size` 가중치 합산 |

### 적용 전 What-If 시뮬레이션 & Partition(큐) 조회
```bash
# 내장 Slurm 스타일 Partition(큐) 조회 (debug-fast, train-shared, h100-vip, spot-backfill)
gpuctl scheduler partitions

# 현재 대기열에 5개 알고리즘을 비파괴 시뮬레이션 비교
gpuctl scheduler simulate --total-gpus 8 --free-gpus 4

# 알고리즘 전환 (예: EASY Backfilling + Bin-Pack)
gpuctl scheduler policy --algorithm easy_backfill --placement bin_pack
```

---

## 3. 단계적 선점(Scoped Preemption) & 4-Eyes 승인

- **선점 순서**: `preemption_scope: "borrowed_and_own_team"` 설정 시 ① **`spot`** → ② **타 팀 차용(`borrowed`)분** → ③ **요청자 본인 팀 `normal`** 순으로 선점하여 타 팀의 정상 할당 잡을 보호합니다. 선점된 잡 소유자에게는 체크포인트 ID와 자동 재개 안내가 `preemption_notifications`로 통보됩니다.
- **4-Eyes 자가 승인 방지**: `require_four_eyes_approval: true` 활성화 시 제출자 본인이 승인 API를 호출하면 `403 SelfApprovalForbidden`으로 차단됩니다(비상 시 감사 기록을 남기는 `force_admin: true` 예외 지원).
