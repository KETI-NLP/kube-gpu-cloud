# System Architecture Overview

> **Language**: **English** · [한국어 (Korean)](../ko/architecture.md)

Kube GPU Cloud follows a strict **Control Plane vs. Multi-Cluster Data Plane** separation with **Zero-SSH Kubernetes actuation**.

---

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Access["Client Surfaces (Uniform Bearer Auth & RBAC)"]
        WEB["Web Console (/ui)<br/>Modular SPA + Strict CSP"]
        MCP["Streamable HTTP MCP (/mcp)<br/>82 Role-Scoped AI Agent Tools"]
        CLI["gpuctl CLI · Python SDK · OpenAI SDK"]
    end

    subgraph CP["Control Plane (FastAPI + PostgreSQL 16 + Redis 7)"]
        IAM["Identity & Governance<br/>Local Auth · OIDC SSO · Scoped API Keys · Teams · Guardrails · 4-Eyes"]
        SCHED["APEX v5 Scheduler & Smart Allocator<br/>Mixed CPU+GPU · Fair-Share · Node Tags · Calendar · Distributed"]
        DATA["Storage & Registry Engine<br/>3-Tier Volumes · CSI Snapshots · Chunked/SigV4 · OCI Registry Hub"]
        COMPLY["Grants & i-Tube Compliance<br/>Grant Reports · 22-Col .xlsx · Auto-Draft/Finalize"]
        LOOP["Autonomous Reconciler Lifespan Daemon<br/>Zombie Reaper · TTL GC · Cert Expiry · XID Self-Heal · Webhooks"]
    end

    subgraph DP["Registered Kubernetes GPU Clusters (Encrypted Kubeconfigs)"]
        K1["Cluster A (e.g. Blackwell / V100)"]
        K2["Cluster B (e.g. TITAN RTX / GB10 / CPU-Only)"]
    end

    WEB & MCP & CLI --> IAM
    IAM --> SCHED & DATA & COMPLY & LOOP
    SCHED & DATA & LOOP -->|"HTTPS / WSS K8s API (Zero-SSH)"| K1 & K2
```

---

## Key Architectural Principles

1. **Zero-SSH Everywhere**: All GPU discovery, DRA v1 `ResourceClaimTemplate` creation, Job/Workspace launches, PVC provisioning, CSI snapshots, node cordoning/draining, and Pod log streaming run exclusively over authenticated Kubernetes APIs.
2. **Append-Only Settlement Ledger**: Compute credit accounting, reservations, and releases are recorded durably in PostgreSQL, supporting multi-team chargeback, monthly budget enforcement, and audit compliance.
3. **Defense-in-Depth Multi-Tenancy**:
   - **Control Plane**: Scoped API keys (`gp_sk_...`), per-cluster RBAC, team concurrent GPU limits, monthly budget caps, OpenRouter-style Guardrail profiles, and 4-Eyes approval gates.
   - **Data Plane**: Hard Multi-Tenancy K8s bundles (`Namespace` + Pod Security Standards + `NetworkPolicy` + `ResourceQuota` + `LimitRange`).
4. **Hands-Free Control Loop**: FastAPI's `lifespan` runs `AutonomousReconcilerLoop` continuously alongside real outbound Slack/Discord/Signed Webhook delivery.
5. **Strict Browser Security**: `/ui` enforces `Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; connect-src 'self' ws: wss:; frame-ancestors 'none'`, zero external CDNs, and `HttpOnly; SameSite=Lax` workspace proxy cookies.
