# Environment Variables & Helm Configuration Reference (`v4.36.0`)

> **English** · [한국어](../ko/configuration.md)

Complete configuration reference for the Control Plane API (`gpu-platform-server api` / `deploy/prod/start_prod.py`) and the universal Helm chart (`deploy/gpu-platform/values.yaml`).

---

## 1. UI, Authentication & Persistent Storage

| Environment Variable | Helm `values.yaml` Path | Default | Description |
|---|---|---|---|
| `GPU_PLATFORM_UI_ENABLED` | `controlPlane.api.ui.enabled` | `true` | Set `false` to disable `/ui` and `/ui/auth/config` (headless API/CLI/MCP-only mode) |
| `GPU_PLATFORM_UI_OIDC_ISSUER` | `controlPlane.api.uiOidc.issuer` | `""` | OIDC Issuer URL for browser `/ui` WebCrypto S256 PKCE SSO |
| `GPU_PLATFORM_UI_OIDC_CLIENT_ID` | `controlPlane.api.uiOidc.clientId` | `""` | Public Client ID for browser `/ui` PKCE SSO |
| `GPU_PLATFORM_UI_OIDC_SCOPE` | `controlPlane.api.uiOidc.scope` | `openid profile email` | OIDC scopes requested during browser sign-in |
| `GPU_PLATFORM_DATABASE_URL` | `database.externalDsnSecret` | `""` | PostgreSQL 16 core DSN (`control.*` 68-migration schema) |
| `GPU_PLATFORM_STATE_STORE_URL` | `controlPlane.api.stateStore.url` | `""` | Auto-detects PostgreSQL `platform_ext.kv_records` when empty; set `sqlite:///data/state.db` for SQLite WAL |
| `GPU_PLATFORM_AUTO_INIT_EXTENSIONS` | `controlPlane.api.stateStore.autoInitPostgres` | `false` | Attempts `platform_ext` schema creation at startup (only when running as DB owner) |
| `GPU_PLATFORM_STORAGE_GC_RETENTION_DAYS` | `maintenance.storageGcRetentionDays` | `30` | Retention window (days) for extension state archive garbage collection |

---

## 2. Security, TLS, Encrypted Vault & Policy Enforcement

| Environment Variable | Helm `values.yaml` Path | Default | Description |
|---|---|---|---|
| `GPU_PLATFORM_SECRETS_KEY` | `controlPlane.api.security.secretsKey` | *(strongly recommended)* | Master key for Fernet/AES encryption of user secrets and stored multi-cluster kubeconfigs |
| `GPU_PLATFORM_DR_SIGNING_SECRET` | `controlPlane.api.security.drSigningSecret` | *(auto-generated)* | HMAC-SHA256 signing secret for DR backup snapshots (`/api/v1/ops/backup/snapshot`) |
| `GPU_PLATFORM_TLS_CERTFILE` | `tls.certFile` | `""` | TLS certificate file path for `deploy/prod/start_prod.py` HTTPS listener |
| `GPU_PLATFORM_TLS_KEYFILE` | `tls.keyFile` | `""` | TLS private key file path for `deploy/prod/start_prod.py` HTTPS listener |
| `GPU_PLATFORM_ADMIN_ALLOWED_CIDRS` | `controlPlane.api.security.adminAllowedCidrs` | `""` | Comma-separated IPv4/IPv6 CIDR allowlist for operator paths (e.g., `10.0.0.0/8,192.168.1.0/24`). Empty allows all |
| `GPU_PLATFORM_TRUST_PROXY_HEADERS` | `controlPlane.api.security.trustProxyHeaders` | `false` | Trust `X-Forwarded-For` behind a verified Ingress or reverse proxy |
| `GPU_PLATFORM_ALLOWED_REGISTRIES` | `controlPlane.api.security.allowedRegistries` | `ghcr.io/gpu-platform/,nvcr.io/nvidia/,127.0.0.1:31547/` | Permitted container image registry prefixes |
| `GPU_PLATFORM_ENFORCE_IMAGE_POLICY` | `controlPlane.api.security.enforceImagePolicy` | `false` | When `true`, blocks `:latest` and non-allowlisted images at submission (`403 ImagePolicyViolation`) |
| `GPU_PLATFORM_PII_GUARDRAIL_MODE` | `controlPlane.api.security.piiGuardrailMode` | `redact` | OpenAI gateway PII/secret guardrail mode (`redact`, `block`, or `off`) |

---

## 3. Autonomous Reconciler, K8s Actuation & Outbound Alerts (`v4.36.0`)

| Environment Variable | Helm `values.yaml` Path | Default | Description |
|---|---|---|---|
| `GPU_PLATFORM_RECONCILER_ENABLED` | `controlPlane.api.reconciler.enabled` | `true` | Enables the FastAPI `lifespan`-wired Autonomous Reconciler (2-stage zombie GPU reaping, pod drift healing, X.509 cert expiry alerts) |
| `GPU_PLATFORM_RECONCILER_INTERVAL_SEC` | `controlPlane.api.reconciler.intervalSeconds` | `60` | Autonomous Reconciler loop cadence in seconds |
| `GPU_PLATFORM_K8S_ACTUATION_LIVE` | `controlPlane.api.actuation.live` | `false` | When `true`, applies real Kubernetes resources (`Pod`, `Job`, `PyTorchJob`, `NetworkPolicy`, `ResourceQuota`) to target clusters |
| `GPU_PLATFORM_AUTOPILOT_ENABLED` | `controlPlane.api.autopilot.enabled` | `false` | Enables secondary Autopilot sweeps (Scale-to-Zero, budget webhooks, DCGM scrape) |
| `GPU_PLATFORM_AUTOPILOT_INTERVAL_S` | `controlPlane.api.autopilot.intervalSeconds` | `60` | Autopilot sweep cadence in seconds |
| `GPU_PLATFORM_DCGM_URL` | `controlPlane.api.autopilot.dcgmUrl` | `""` | NVIDIA DCGM Exporter `/metrics` scrape endpoint for live telemetry and XID fault detection |
| `GPU_PLATFORM_BUDGET_WEBHOOK_URL` | `controlPlane.api.budgetAlerts.webhookUrl` | `""` | Webhook URL notified when project/grant spend crosses 80% or 95% thresholds |
| `GPU_PLATFORM_BUDGET_WEBHOOK_SECRET` | `controlPlane.api.budgetAlerts.webhookSecret` | `""` | HMAC-SHA256 signing secret for budget alert webhooks |
| `GPU_PLATFORM_AUDIT_SINK_URL` | `controlPlane.api.auditSink.url` | `""` | External SIEM endpoint receiving signed audit batches |
| `GPU_PLATFORM_AUDIT_SINK_HMAC_SECRET` | `controlPlane.api.auditSink.hmacSecret` | `""` | HMAC-SHA256 signing secret for SIEM audit payloads |

---

## 4. Rate Limiting, Observability & OpenAI Gateway

| Environment Variable | Helm `values.yaml` Path | Default | Description |
|---|---|---|---|
| `GPU_PLATFORM_RATE_LIMIT_RPM` | `controlPlane.api.rateLimit.rpm` | `600` | Global per-client requests-per-minute quota |
| `GPU_PLATFORM_RATE_LIMIT_BURST` | `controlPlane.api.rateLimit.burst` | `120` | Instantaneous burst allowance |
| `GPU_PLATFORM_RATE_LIMIT_REDIS_URL` | `controlPlane.api.rateLimit.redisUrl` | `""` | Zero-dependency RESP2 Redis URL for multi-replica shared rate limits (auto-fallback to local memory on fault) |
| `GPU_PLATFORM_METRICS_CACHE_TTL_S` | `controlPlane.api.metrics.cacheTtlSeconds` | `5` | Primary DB aggregation cache TTL (seconds) for `/metrics` |
| `GPU_PLATFORM_METRICS_TOKEN` | `controlPlane.api.metrics.bearerTokenSecret` | `""` | Enforces Bearer authentication on `/metrics` when non-empty |
| `GPU_PLATFORM_STRUCTURED_LOGS` | `controlPlane.api.tracing.structuredLogs` | `true` | Emit structured JSON logs with W3C trace correlation |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `controlPlane.api.tracing.otlpEndpoint` | `""` | Async OTLP/HTTP JSON distributed tracing collector URL |
| `GPU_PLATFORM_OPENAI_BACKENDS_JSON` | `controlPlane.api.openaiGateway.backendsJson` | `""` | JSON array of upstream vLLM/SGLang model backends (`model_id`, `upstream_urls`, `lora_adapters`, `fallback_models`, rates) |
| `GPU_PLATFORM_OPENAI_CACHE_TTL_S` | `controlPlane.api.openaiGateway.cacheTtlSeconds` | `300` | TTL (seconds) for zero-cost low-temperature (`<= 0.2`) prompt response caching |
| `GPU_PLATFORM_SCALE_TO_ZERO_IDLE_S` | `controlPlane.api.openaiGateway.scaleToZeroIdleSeconds` | `900` | Idle threshold (seconds) before scaling served inference models down to zero |
| `GPU_PLATFORM_RATE_CARD_JSON` | `controlPlane.api.billing.rateCardJson` | `""` | JSON override for per-SKU hourly microcredit rate cards |
| `GPU_PLATFORM_CLUSTER_CAPACITY_JSON` | - | *(default SKU map)* | Cluster GPU capacity per SKU for calendar reservations (e.g., `{"NVIDIA-H100-80GB": 32}`) |
