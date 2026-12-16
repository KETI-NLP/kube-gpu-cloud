# Autonomous Operations, Alerts & Admin Stability

> **Language**: **English** · [한국어 (Korean)](../ko/autonomous-ops.md)

Kube GPU Cloud `v4.36.0` runs hands-free fleet hygiene and operational safety controls from **Observability → Alerts & Ops** (Admin-only).

---

## 1. Autonomous Background Reconciler Daemon

Wired directly into the FastAPI `lifespan`, `AutonomousReconcilerLoop` runs continuously (default every 60s, configurable via `GPU_PLATFORM_RECONCILER_INTERVAL_SEC` or `PUT /api/v1/ops/reconciler/config`):

1. **2-Stage Zombie GPU Auto-Reaper**: Scans active GPUs below `sm_threshold_pct` (default `5%`) — Stage 1 warns owners at `warn_idle_minutes` (default `30m`), Stage 2 auto-checkpoints, reclaims GPUs, and closes equipment logs at `reclaim_idle_minutes` (default `60m`). Jobs/nodes tagged `keep-alive` or `interactive-debug` are exempted.
2. **Expired Volume TTL GC**: Cleans up unused PVC/data volumes past their configured TTL.
3. **Kubeconfig X.509 Certificate Expiry Monitor**: Inspects decrypted `client_cert_data` PEM certificates across all registered clusters (`GET /api/v1/clusters/cert-expiry`) and dispatches warnings at **D-30** (`warn`) and **D-7** (`critical`).
4. **K8s Job Sync & Equipment Log Auto-Finalizer**: Syncs running Kubernetes jobs and automatically closes linked `InProgress` equipment logs upon completion.

Trigger an immediate manual pass anytime via `POST /api/v1/ops/reconciler/tick` or the **Run Tick Now** button.

---

## 2. Outbound Alert Channels (Slack · Discord · Signed Webhooks)

Manage real-time outbound alert delivery via `/api/v1/ops/alert-channels*`:
- Supports **Slack Block Kit**, **Discord Embeds**, and generic JSON webhooks.
- Attaches `X-GPU-Platform-Signature: sha256=<hmac>` when a `signing_secret` is configured.
- Includes bounded retry logic, `POST /api/v1/ops/alert-channels/{id}/test`, and persistent delivery audit history (`GET /api/v1/ops/alert-channels/deliveries`).

---

## 3. Unified Admin Approval Inbox

View and decide all pending governance requests in a single queue (`GET /api/v1/admin/inbox`, `POST /api/v1/admin/inbox/{kind}/{id}/decide`):
- **4-Eyes `PendingApproval` Scheduler Jobs**
- **Temporary GPU Quota Boost Requests**
- **Team Credit Top-Up Requests**

---

## 4. Node Maintenance Workflow (`Cordon` / `Safe Drain` / `Uncordon`)

Isolate GPU servers safely for driver upgrades or hardware service (`POST /api/v1/clusters/{cid}/nodes/{node}/maintenance`):
- **`cordon`**: Patches Kubernetes node `spec.unschedulable=true` to stop new scheduling.
- **`safe_drain`**: Cordons the node, gracefully evacuates running jobs (`PausedByPreemption` with `checkpoint_triggered=true`), and auto-finalizes open equipment logs.
- **`uncordon`**: Returns the node to active scheduling.

---

## 5. SHA-256 Signed DR Logical Backup Snapshots

Export a portable JSON backup of tenant teams, guardrails, node tags, equipment log templates/logs, research grants, maintenance states, and alert channel configs (with all credentials and signing secrets automatically `[REDACTED]`):

```bash
curl -H "Authorization: Bearer $ADMIN_KEY" \
  http://localhost:8000/api/v1/ops/backup/snapshot -o backup.json
```
