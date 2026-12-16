# Security Model & Threat Controls

> **English** · [한국어](../ko/security-model.md)

This document details the trust boundaries, Hard Multi-Tenancy isolation, least-privilege database and Kubernetes RBAC roles, encryption architecture, and tamper-evident audit integrity of **Kube GPU Cloud `v4.36.0`**.

---

## 1. Trust Boundaries & Zero-SSH Principle

Kube GPU Cloud **completely eliminates host SSH access, `sudo`, and node reboots from normal operational paths**:
- All control-plane orchestration, scheduling, node cordon/drain, browser workspace WebSocket tunneling, settlement, and recovery run exclusively over **TLS-protected Kubernetes APIs and HTTPS Control Plane APIs**.
- Workload and workspace pods enforce hardened pod security defaults: `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, Linux capabilities `drop: ["ALL"]`, and `automountServiceAccountToken: false`.

---

## 2. Defense-in-Depth Authentication & Authorization

| Layer | Mechanism | Threat Mitigated |
|---|---|---|
| **Interactive User Auth** | OIDC RFC 8628 Device Flow (`gpuctl login`), browser WebCrypto S256 PKCE (`/ui`), workspace `HttpOnly` session cookies | Eliminates plaintext password exposure; enforces `0600` local token permissions |
| **Service / CI / MCP Auth** | Scoped API Keys (`gp_sk_...`) — plaintext displayed once, **only SHA-256 hash stored**, narrow scopes + project pinning + TTL + 1-step rotation/revocation | Minimizes blast radius and enables instant credential revocation |
| **Hard Multi-Tenancy (`v4.36.0`)** | 4-object Kubernetes tenant bundle per team: dedicated `Namespace` + default-deny cross-tenant `NetworkPolicy` + `ResourceQuota` + `LimitRange` | Prevents cross-tenant lateral movement and noisy-neighbor resource exhaustion |
| **Encrypted Secrets Vault** | Fernet (AES-128-CBC + HMAC-SHA256) encryption for stored multi-cluster kubeconfigs and user secrets (`GPU_PLATFORM_SECRETS_KEY`) | Protects cluster credentials even if database backups are exfiltrated |
| **Short-Lived Cluster Sessions (`AccessLease`)** | 60s–3,600s TTL, minimal `workload-observer` / `project-observer` profiles, instant invalidation via `revocation_generation` bump | Eliminates shared long-lived kubeconfig files |
| **Operator Network Boundary** | Global IPv4/IPv6 CIDR allowlist (`PolicyEnforcementMiddleware` via `GPU_PLATFORM_ADMIN_ALLOWED_CIDRS`) | Blocks internet access to admin/audit/billing endpoints (`403 IpNotAllowed`) |

---

## 3. PostgreSQL Least-Privilege 5-Role Separation

Production Helm deployments never share a single superuser credential. Five dedicated non-superuser PostgreSQL login roles are strictly enforced and verified at startup via `verify_pilot_role()`:

| DB Role | DDL / Ownership | `control.*` Privileges | `platform_ext.kv_records` | `public.schema_migrations` |
|---|---|---|---|---|
| `gp_migration` | DB/schema owner (migrations only) | Owner | Owner | Write |
| `gp_api` | None (`CREATE`/`TRUNCATE` denied) | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` only |
| `gp_worker` | None | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` only |
| `gp_serving_scope_worker` | None | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` only |
| `gp_user_serving_worker` | None | `SELECT, INSERT, UPDATE, DELETE` | `USAGE`, `SELECT, INSERT, UPDATE, DELETE` | `SELECT` only |

- All `PUBLIC` schema, table, and function grants are explicitly `REVOKE`d.
- Cross-role membership inheritance (`SET ROLE` privilege escalation) is forbidden and verified via `pg_has_role`.

---

## 4. Container Supply-Chain & AI Inference Security

1. **Container Image Supply-Chain Gate (`GPU_PLATFORM_ENFORCE_IMAGE_POLICY=true`)**:
   - Blocks images outside `GPU_PLATFORM_ALLOWED_REGISTRIES`.
   - Rejects mutable `:latest` tags and requires immutable `@sha256:<64hex>` digests.
   - Release CI (`.github/workflows/release-images.yml`) attaches **Sigstore Cosign keyless signatures**, **CycloneDX SBOMs**, and **SLSA Build Provenance**.
2. **OpenAI Gateway PII & Secret Guardrails (`GPU_PLATFORM_PII_GUARDRAIL_MODE`)**:
   - Detects AWS Access Keys (`AKIA...`), API secrets (`sk-...`), PEM private keys, JWTs, emails, national IDs, and phone numbers before upstream inference — applying `redact` or `block`.
3. **Kubernetes Admission Enforcement**:
   - `ValidatingAdmissionPolicy` (`failurePolicy: Fail`, `parameterNotFoundAction: Deny`) and minimal `NetworkPolicy` block unauthorized pods/jobs at the Kubernetes API server and kernel layers.

---

## 5. Tamper-Evident Audit Hash Chain, Ledger Integrity & Signed DR Backups

- **Append-Only Credit Ledger (`control.credit_postings`)**: SQL triggers and `CHECK` constraints guarantee charges, grants, adjustments, and incident dispositions cannot be altered or double-charged.
- **SHA-256 Audit Hash Chain (`GET /api/v1/audit/export`)**:
  - Every audit event chains `SHA-256(prev_sha256 || canonical_json(record))` and returns the terminal head in `X-Audit-Chain-Head`.
  - `audit_sink.py` delivers signed batches (`X-GPU-Platform-Audit-Signature`) to external SIEM or WORM storage.
- **Signed Disaster Recovery Snapshots (`v4.36.0`)**:
  - `POST /api/v1/ops/backup/snapshot` exports signed full-state backups authenticated with `GPU_PLATFORM_DR_SIGNING_SECRET` (HMAC-SHA256).
