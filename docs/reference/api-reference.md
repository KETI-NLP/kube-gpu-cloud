# REST, WebSocket, OpenAI & MCP API Reference (`v4.36.0`)

> **Language**: **English** · [한국어 (Korean)](../ko/api-cli-reference.md)

All authenticated endpoints accept `Authorization: Bearer <access_token_or_gp_sk_key>`.  
Interactive live OpenAPI documentation is available at `GET /api/v1/extensions/docs` and `GET /api/v1/extensions/openapi.json`.

---

## Core Endpoint Groups

### Clusters, Topology & Certificates
- `GET /api/v1/clusters` · `POST /api/v1/clusters` · `PUT /api/v1/clusters/{id}` · `DELETE /api/v1/clusters/{id}`
- `POST /api/v1/clusters/test-kubeconfig` · `GET /api/v1/clusters/fleet-summary`
- `GET /api/v1/clusters/cert-expiry` *(Admin — X.509 client certificate expiry `D-XX`)*
- `GET /api/v1/monitor/cluster/topology` · `GET /api/v1/monitor/cluster/services` · `GET /api/v1/monitor/cluster/storage`

### Smart GPU Allocator, APEX v5 Scheduler & Distributed Training
- `POST /api/v1/allocator/match` · `POST /api/v1/allocator/allocate` · `POST /api/v1/allocator/allocations/{id}/release`
- `POST /api/v1/scheduler/jobs` · `GET /api/v1/scheduler/queue` · `POST /api/v1/scheduler/simulate` · `GET /api/v1/scheduler/estimate-cost`
- `POST /api/v1/scheduler/jobs/{id}/metrics` · `GET /api/v1/scheduler/jobs/{id}/metrics` · `POST /api/v1/scheduler/metrics/compare`
- `POST /api/v1/distributed/jobs` · `GET /api/v1/distributed/jobs` · `POST /api/v1/distributed/jobs/{id}/failover`

### Live Interactive Workspaces (HTTP + WebSocket)
- `POST /api/v1/workspaces/live` · `GET /api/v1/workspaces/live` · `DELETE /api/v1/workspaces/live/{ws_id}`
- `POST /api/v1/workspaces/live/{ws_id}/session-cookie` *(Issues `HttpOnly` cookie)*
- `GET /api/v1/workspaces/live/{ws_id}/open[/rest]` *(Browser reverse proxy)*
- `WS /api/v1/workspaces/live/{ws_id}/open[/rest]` *(Bidirectional WebSocket tunnel for JupyterLab / VS Code)*

### 3-Tier Storage, File Browser, Chunked Upload & Registries
- `GET/POST/DELETE /api/v1/volumes` · `POST /api/v1/volumes/{id}/snapshot` · `POST /api/v1/volumes/{id}/resize`
- `GET/POST/DELETE /api/v1/volumes/{id}/files` *(Zero-SSH script/config browser)*
- `POST /api/v1/volumes/{id}/uploads/init` · `PUT /api/v1/volumes/{id}/uploads/{uid}/chunk` · `POST /api/v1/volumes/{id}/uploads/{uid}/complete`
- `POST /api/v1/volumes/{id}/presigned-url` *(AWS SigV4 PUT/GET + PVC Gateway Pod)*
- `GET/POST/DELETE /api/v1/registries` · `POST /api/v1/registries/provision-in-cluster`

### Node Tags, Equipment Logs (i-Tube) & Research Grants (`과제`)
- `GET /api/v1/nodes/tags` · `PUT /api/v1/clusters/{cid}/nodes/{node}/governance`
- `GET/PUT /api/v1/equipment-logs/defaults` · `GET/POST /api/v1/equipment-logs/templates`
- `GET/POST /api/v1/equipment-logs` · `POST /api/v1/equipment-logs/{id}/finalize` · `GET /api/v1/equipment-logs/export?fmt=xlsx|csv`
- `GET/POST/DELETE /api/v1/grants` · `GET /api/v1/grants/{grant_code}/report?fmt=json|xlsx|csv`

### Autonomous Operations, XID Self-Healing & Hard Multi-Tenancy *(Admin)*
- `GET /api/v1/admin/inbox` · `POST /api/v1/admin/inbox/{kind}/{id}/decide`
- `POST /api/v1/clusters/{cid}/nodes/{node}/maintenance` (`cordon` | `safe_drain` | `uncordon`)
- `GET/PUT /api/v1/ops/zombie-reaper/policy` · `POST /api/v1/ops/zombie-reaper/run`
- `GET /api/v1/ops/reconciler/status` · `PUT /api/v1/ops/reconciler/config` · `POST /api/v1/ops/reconciler/tick`
- `GET/POST/DELETE /api/v1/ops/alert-channels` · `POST /api/v1/ops/alert-channels/{id}/test`
- `GET/POST /api/v1/ops/xid-events` *(DCGM XID hardware self-healing)*
- `GET/POST /api/v1/teams/{team_id}/k8s-isolation` *(4-object K8s isolation bundle)*
- `GET /api/v1/ops/backup/snapshot` *(SHA-256 signed DR backup)*

### OpenAI-Compatible Gateway & Streamable HTTP MCP
- `POST /v1/chat/completions` · `GET /v1/models` · `POST /v1/batches`
- `GET /mcp/info` · `POST /mcp` *(JSON-RPC 2.0 Streamable HTTP MCP — 82 tools)*
