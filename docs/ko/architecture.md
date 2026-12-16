# 시스템 아키텍처 & 보안 모델

> **언어 선택**: [English](../architecture/overview.md) · **한국어**

Kube GPU Cloud는 **Control Plane과 멀티 클러스터 Data Plane의 완전 분리** 및 **Zero-SSH Kubernetes API 제어**를 핵심 원칙으로 설계되었습니다.

---

## 전체 구성도

```mermaid
flowchart TB
    subgraph Access["클라이언트 인터페이스 (단일 Bearer 인증 · RBAC)"]
        WEB["웹 콘솔 (/ui)<br/>모듈화 SPA · Strict CSP"]
        MCP["Streamable HTTP MCP (/mcp)<br/>82개 권한 범위 AI 에이전트 도구"]
        CLI["gpuctl CLI · Python SDK · OpenAI SDK"]
    end

    subgraph CP["Control Plane (FastAPI + PostgreSQL 16 + Redis 7)"]
        IAM["인증 · 거버넌스<br/>Local/OIDC · Scoped API Key · 팀 · 가드레일 · 4-Eyes"]
        SCHED["APEX v5 스케줄러 & 스마트 할당기<br/>혼합 CPU+GPU · Fair-Share · 노드 태그 · 분산 학습"]
        DATA["3-Tier 스토리지 & 레지스트리 허브<br/>PVC · CSI 스냅샷 · 청크/SigV4 · OCI 레지스트리"]
        COMPLY["연구 과제 & i-Tube 장비일지<br/>과제 정산 리포트 · 22컬럼 .xlsx 자동 생성"]
        LOOP["자율 Reconciler 데몬 (Lifespan)<br/>좀비 회수 · TTL GC · 인증서 만료 · XID 자가 치유 · Webhook"]
    end

    subgraph DP["등록된 멀티 Kubernetes GPU 클러스터 (암호화 Kubeconfig)"]
        K1["클러스터 A (예: Blackwell / V100)"]
        K2["클러스터 B (예: TITAN RTX / GB10 / CPU-Only)"]
    end

    WEB & MCP & CLI --> IAM
    IAM --> SCHED & DATA & COMPLY & LOOP
    SCHED & DATA & LOOP -->|"HTTPS / WSS K8s API (Zero-SSH)"| K1 & K2
```

---

## 핵심 보안 원칙

1. **Zero-SSH 원칙**: 모든 하드웨어 탐색, DRA v1 `ResourceClaimTemplate`, Job/Workspace 배포, PVC/CSI 스냅샷, 노드 Cordon/Drain, Pod 로그 조회가 SSH 없이 Kubernetes API로만 동작합니다.
2. **Append-Only 정산 원장**: 모든 GPU 점유·반납·과금 기록이 PostgreSQL 원장에 불변 기록되어 팀별 정산과 감사 추적을 보장합니다.
3. **다층 방어(Defense-in-Depth)**: Control Plane의 Scoped API Key·팀 쿼터·가드레일·4-Eyes 승인 위에, Data Plane의 Hard Multi-Tenancy(`Namespace` + `NetworkPolicy` + `ResourceQuota` + `LimitRange`)를 이중 적용합니다.
4. **엄격한 브라우저 보안**: `/ui`는 외부 CDN을 전혀 사용하지 않으며, Strict CSP(`script-src 'self'`, `connect-src 'self' ws: wss:`, `frame-ancestors 'none'`)와 `HttpOnly; SameSite=Lax` 워크스페이스 쿠키를 적용합니다.
