# Troubleshooting & Error Code FAQ

> **English** · [한국어](../ko/troubleshooting.md)

Quick reference for common HTTP status codes, platform error codes, and operational diagnostics across `v4.36.0` (Autonomous Reconciler, WebSocket Workspaces, X.509 cert expiry, and Hard Multi-Tenancy).

---

## 1. Error Code Quick Resolution Matrix

| HTTP | Error Code | Root Cause | Immediate Fix |
|---|---|---|---|
| `401` | `Unauthenticated` | Missing Bearer token, expired OIDC token, or malformed header | Re-run `gpuctl login` or verify `export GPU_PLATFORM_API_KEY="gp_sk_..."` |
| `403` | `Forbidden` | Missing project/team permission, non-admin calling ops API, or `gp_sk_...` key lacks required scope / expired / revoked | Run `gpuctl keys list` to inspect scopes & TTL, or issue a new scoped key |
| `403` | `IpNotAllowed` | Client IP is outside the operator CIDR allowlist (`GPU_PLATFORM_ADMIN_ALLOWED_CIDRS`) | Connect via corporate VPN or update `controlPlane.api.security.adminAllowedCidrs`. Behind a reverse proxy, set `trustProxyHeaders=true` |
| `403` | `ImagePolicyViolation` | Disallowed registry prefix, mutable `:latest` tag, or missing `@sha256:...` digest pin | Call `POST /api/v1/security/image-policy/evaluate` to inspect the rule violation and pin an immutable `@sha256:...` digest |
| `404` | `Not Found` (`/ui`) | Control Plane deployed in headless mode (`GPU_PLATFORM_UI_ENABLED=false`) | Expected behavior. Use `gpuctl`, MCP, or REST API, or redeploy with `controlPlane.api.ui.enabled=true` |
| `409` | `ReservationConflict` | Requested GPU calendar slot exceeds remaining cluster SKU capacity | Inspect `error.details.available_gpus` and `overlapping_reservation_ids`, or run `gpuctl calendar availability` |
| `409` | `ArtifactAlreadyExists` | An artifact with the same `(kind, name, version)` is already registered | Register with a new `version` string or inspect existing entries via `gpuctl artifacts list` |
| `429` | `RateLimited` | Global or per-key token bucket quota exceeded (see `Retry-After` header) | Retry with exponential backoff. For multi-replica setups, tune `GPU_PLATFORM_RATE_LIMIT_RPM`/`BURST` and configure `GPU_PLATFORM_RATE_LIMIT_REDIS_URL` |
| `503` | `DatabaseUnavailable` | PostgreSQL pool timeout or transient DB outage | Check `kubectl -n <ns> get pods`, `GET /health/ready`, and `gpu_platform_db_scrape_ok` on `/metrics` |

---

## 2. Frequently Asked Questions (FAQ)

### Q1. API keys or calendar reservations disappeared after restarting the API pod.
Run `gpuctl version` and inspect `state_store_backend`:
- If it reports `"memory"`, persistent extension storage has not been initialized yet.
- **Fix**: Initialize `platform_ext.kv_records` once in PostgreSQL via `init_platform_extensions(dsn, runtime_roles=[...])`, or point `GPU_PLATFORM_STATE_STORE_URL=sqlite:///data/state.db` to a mounted PVC. After restart, `state_store_backend` reports `"postgres"` or `"sqlite"`.

### Q2. Outbound alerts were not delivered to Slack, Discord, or PagerDuty.
1. Inspect configured channels via `GET /api/v1/ops/alerts/channels` and failed deliveries via `gpuctl webhooks dlq`.
2. Check `gpu_platform_webhook_dlq_pending` on `/metrics`.
3. Send a test ping via `POST /api/v1/ops/alerts/test` or replay any DLQ item losslessly via `gpuctl webhooks replay <DELIVERY_ID>`.

### Q3. A GPU node is skipped during gang placement (`/api/v1/placement/plan`).
Verify whether the node has an active **Maintenance Window**, **Node Cordon/Drain**, or **DCGM XID Self-Healing Quarantine**:
```bash
gpuctl maintenance list
```
Nodes listed under `active_excluded_nodes` or marked cordoned/quarantined are automatically excluded from new placements until maintenance or hardware recovery completes.

### Q4. `/metrics` returns `401 Unauthorized`.
The operator has enabled `GPU_PLATFORM_METRICS_TOKEN`. Include `Authorization: Bearer <METRICS_TOKEN>` in your Prometheus `ServiceMonitor` or `curl` request.

### Q5. How do I verify that the Autonomous Reconciler loop is ticking?
Call `GET /api/v1/ops/reconciler/status` and confirm `daemon_running: true` with an incrementing `tick_count`. The reconciler is wired directly into the FastAPI `lifespan` and defaults to `GPU_PLATFORM_RECONCILER_INTERVAL_SEC=60`.

### Q6. Browser JupyterLab / VS Code WebSocket terminal fails to connect.
1. Confirm your Control Plane image includes the `websockets` package (bundled by default in `deploy/prod/Dockerfile.prod`).
2. If behind Nginx or Kubernetes Ingress, ensure `Upgrade` and `Connection: upgrade` headers are forwarded and that `POST /api/v1/workspaces/live/{ws_id}/session-cookie` issued the `HttpOnly` session cookie.
