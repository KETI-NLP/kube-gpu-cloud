# Operator Production Deployment & Hard Multi-Tenancy Guide

> **Language**: **English** · [한국어 (Korean)](../ko/operator-deployment.md)

Production deployment architecture for platform administrators operating Kube GPU Cloud across one or more Kubernetes GPU clusters.

---

## 1. Dedicated Production Runtime (`deploy/prod/`)

Unlike the local demo sandbox (`docker-compose.demo.yml`), production deployments use [`deploy/prod/Dockerfile.prod`](../../deploy/prod/Dockerfile.prod) and [`deploy/prod/start_prod.py`](../../deploy/prod/start_prod.py):
- **Zero mock services** (no Mock vLLM, no hardcoded demo tokens)
- **Non-root container user** (`gpuplatform`)
- **Native WebSocket support** (`websockets` bundled for live JupyterLab/VS Code terminal tunneling)
- **Autonomous Reconciler enabled by default** (`GPU_PLATFORM_RECONCILER_ENABLED=true`, 60s interval)
- **Optional Native TLS**: Mount certificates and set `GPU_PLATFORM_TLS_CERTFILE` & `GPU_PLATFORM_TLS_KEYFILE`

Start with `./install.sh` or customize `.env` + `docker compose up -d --build`.

---

## 2. Multi-Cluster Registration (Zero-SSH Kubeconfigs)

1. Open **Administration → Clusters (Kubeconfig)**.
2. Upload or paste kubeconfigs from RKE2, k3s, kubeadm, EKS, GKE, or AKS (client-cert or bearer-token auth).
3. Credentials are encrypted at rest using `HKDF-SHA256-CTR + HMAC-SHA256` derived from `GPU_PLATFORM_VAULT_MASTER_KEY`.
4. **Certificate Expiry Monitoring**: Visit the **Kubeconfig Client Certificate Expiry Monitor** strip (or `GET /api/v1/clusters/cert-expiry`) to track remaining days (`D-XXX`) on every cluster's X.509 client certificate.

---

## 3. Hard Multi-Tenancy Kubernetes Isolation

In **Administration → Users & Directory → Teams & Budgets** (or `POST /api/v1/teams/{team_id}/k8s-isolation`), generate and apply a **4-object Kubernetes isolation bundle** per team:

| Object | Enforcement |
|---|---|
| **`Namespace`** (`gp-team-<slug>`) | Dedicated team namespace with Pod Security Standards (`baseline` or `restricted`) |
| **`NetworkPolicy`** (`deny-cross-tenant-ingress`) | Blocks all cross-team Pod traffic while allowing intra-team NCCL/distributed communication, DNS, and control-plane scraping |
| **`ResourceQuota`** (`team-compute-quota`) | Enforces hard K8s-level caps on `requests.nvidia.com/gpu`, `requests.cpu`, `requests.memory`, `requests.storage`, and `persistentvolumeclaims` |
| **`LimitRange`** (`team-default-limits`) | Sets default container CPU/RAM requests & limits to prevent unbounded pods |

---

## 4. Disaster Recovery & Automated Backups

- **PostgreSQL Database**: Back up `pg_data` (or managed RDS/CloudSQL) via standard `pg_dump` / WAL archiving.
- **Signed Logical Control-Plane Snapshot**: Schedule `GET /api/v1/ops/backup/snapshot` (returns SHA-256 verified JSON of all teams, guardrails, grants, node tags, equipment logs, and alert configs with all secrets redacted).
- **Zero-Downtime Pilot Rollouts**: Use `scripts/update_release_pilot_runtime.py` with Compare-And-Swap (`--expected-current-image`, `--expected-current-release-sha256`) and immutable receipt verification.
