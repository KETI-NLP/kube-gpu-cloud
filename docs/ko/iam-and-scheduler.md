# 지능형 스케줄러(APEX v5) & 하이브리드 IAM 권한 가이드 (`v4.36.0`)

> [English](../guide/iam-and-scheduler.md) · **한국어**

**Kube GPU Cloud `v4.36.0`**은 연구실과 대규모 AI 클러스터를 위해 검증된 **Core 4 + APEX v5 지능형 스케줄링 알고리즘**, Slurm 스타일 Partition(큐), 그리고 **7개 프리셋 역할 + 팀 가드레일 + 멀티클러스터 범위 IAM 정책(Hybrid IAM)**을 결합합니다.

---

## 1. 하이브리드 IAM 권한 모델 (프리셋 역할 + 팀 가드레일 + AWS 스타일 정책)

### 7개 기본 프리셋 역할 (10초 설정)
`gpuctl iam roles` 또는 `GET /api/v1/iam/roles`로 바로 조회·바인딩할 수 있으며, Web UI의 **Users & Access** 탭에서 팀·클러스터별 권한과 예산 가드레일을 함께 부여할 수 있습니다.

| 프리셋 역할 | 대상 | 핵심 권한 | 안전 가드레일 |
|---|---|---|---|
| `platform_admin` | 인프라 운영자 | 클러스터 등록·정책·Partition·노드 유지보수·하드 멀티테넌시·전체 쿼터 | 감사 원장 변조/삭제는 원천 `Deny` |
| `org_admin` | 연구실장·본부장 | Org 내 팀 쿼터·대형/긴급 승인·과제(Grant)·FinOps 정산 | **4-Eyes(`require_not_owner`)**: 본인 잡 자가 승인 금지 |
| `team_lead` | 팀장·과제책임자 | `high` 우선순위·월간 긴급 패스(`expedite`)·팀 API Key·장비일지 검토 | `borrowed_and_own_team` 범위 선점만 허용 |
| `researcher` | 일반 연구원 | `normal`/`spot` 잡·워크스페이스·분산 학습·체크포인트·장비일지 제출 | `spot_only`, 본인 잡 취소/재현만 허용 |
| `inference_app` | 프로덕션 AI 앱 | `/v1/chat/completions`, `/v1/embeddings`, `/v1/batches`만 허용 | 스케줄러·워크스페이스 접근 불가 |
| `ai_agent_mcp` | Claude/Gemini/Cursor MCP | 82개 MCP 도구 중 허용된 조회·할당·시뮬레이션·일지 작성 | 선점·승인·노드 격리·정책 변경 명시적 `Deny` |
| `auditor_finops` | 보안감사·재무 담당 | SIEM 감사 해시체인·SOC2 번들·과제 Chargeback 읽기 전용 | 모든 실행·변경 액션 차단 |

### AWS 스타일 커스텀 정책 & Permission Boundary
평가 순서는 **`Explicit Deny > Explicit Allow > Default Deny`** 이며, `permission_boundary_policy_id` 또는 팀 가드레일(허용 클러스터 목록, 허용 GPU SKU, 최대 동시 GPU 수, 월간 예산 상한)을 바인딩하면 어떤 역할이 추가되더라도 경계 상한을 초과할 수 없습니다.

```bash
# 프리셋 역할 목록 확인
gpuctl iam roles

# Dry-Run 권한 시뮬레이션
gpuctl iam eval --principal user:alice --action jobs:submit --resource gp:org/keti:queue/train-shared
```

---

## 2. Core 4 + APEX v5 지능형 스케줄링 알고리즘

`v4.23`–`v4.26` 대규모 이기종 GPU+CPU 시뮬레이션 벤치마크를 거쳐 실효성이 검증된 **핵심 4종 알고리즘**으로 정예화했으며, **`apex_v5`가 기본 알고리즘**입니다.

| 알고리즘 | 추천 상황 | 핵심 동작 |
|---|---|---|
| **`apex_v5`** *(기본값)* | 이기종 멀티클러스터 (H100/RTX Pro 6000/GB10/TITAN + CPU 혼합) | 예상 소요 시간(SRPT/LAS), GPU 가속 친화도(저사양 GPU 배치 시 성능 손실이 작으면 하위 GPU로 자동 라우팅), Fair-Share, 기아 방지 에이징, CPU/GPU 혼합 최적 배치를 통합 계산 |
| **`easy_backfill`** | 대형 Gang 분산 학습 + 소형 실험 혼재 | 선두 대형 잡의 예약 시작 시각을 지연시키지 않는 소형 잡을 빈 GPU에 즉시 끼워 실행하여 유휴율 최소화 |
| **`fair_share_decay`** | 다수 연구팀의 장기 공정성 보장 (Slurm 방식) | 최근 사용량에 반감기(decay)를 적용해 최근 적게 사용한 팀에 우선순위 부여 |
| **`drf`** | GPU·CPU·RAM 다차원 혼합 워크로드 | Dominant Resource Fairness로 CPU 잡과 GPU 잡 간 다차원 자원 공정성 보장 |

> 과거 호환성(`fifo`, `priority`, `sjf_fast_lane`, `tiresias_las`, `deadline_edf`, `heterogeneity_affinity`, `multifactor`)을 요청하는 구버전 API 클라이언트는 안전하게 대응되는 코어 정책으로 매핑됩니다.

### 적용 전 What-If 시뮬레이션 & Partition(큐) 조회
```bash
# 내장 Slurm 스타일 Partition(큐) 조회 (debug-fast, train-shared, h100-vip, spot-backfill)
gpuctl scheduler partitions

# 현재 대기열에 핵심 알고리즘을 비파괴 시뮬레이션 비교
gpuctl scheduler simulate --total-gpus 8 --free-gpus 4

# 알고리즘 전환 (예: APEX v5 + Bin-Pack)
gpuctl scheduler policy --algorithm apex_v5 --placement bin_pack
```

---

## 3. 단계적 선점(Scoped Preemption) & 4-Eyes 승인

- **선점 순서**: `preemption_scope: "borrowed_and_own_team"` 설정 시 ① **`spot`** → ② **타 팀 차용(`borrowed`)분** → ③ **요청자 본인 팀 `normal`** 순으로 선점하여 타 팀의 정상 할당 잡을 보호합니다. 체크포인트가 완료된 잡만 안전하게 선점되며 소유자에게 자동 재개 알림이 전송됩니다.
- **4-Eyes 자가 승인 방지**: `require_four_eyes_approval: true` 활성화 시 제출자 본인이 승인 API를 호출하면 `403 SelfApprovalForbidden`으로 차단됩니다(비상 시 감사 기록을 남기는 `force_admin: true` 예외 지원).
- **통합 관리자 승인함**: Web UI **Admin Ops → Unified Approval Inbox**에서 대형 GPU 잡, 긴급 패스, 프로젝트/과제 예산 증액 요청을 한 화면에서 승인·반려할 수 있습니다.
