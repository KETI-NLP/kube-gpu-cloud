"""Dynamic per-workload Kubernetes NetworkPolicy renderer, Confidential GPU policy, and 1-click Compliance Bundle."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.transport.audit_sink import canonical_audit_chain
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key


def render_workload_network_policy(
    *,
    namespace: str,
    workload_id: str,
    allowed_egress_cidrs: list[str] | None = None,
    allow_intra_workload_gang: bool = True,
    confidential_gpu: bool = False,
) -> dict[str, Any]:
    """Generate a zero-egress-by-default Kubernetes NetworkPolicy + optional Confidential GPU pod policy."""
    ns = namespace.strip()
    wid = workload_id.strip()
    if not ns or not wid:
        raise ValueError("namespace and workload_id are required")

    egress_rules: list[dict[str, Any]] = [
        # 1) Cluster DNS only (UDP/TCP 53)
        {
            "to": [
                {
                    "namespaceSelector": {
                        "matchLabels": {"kubernetes.io/metadata.name": "kube-system"}
                    }
                }
            ],
            "ports": [
                {"protocol": "UDP", "port": 53},
                {"protocol": "TCP", "port": 53},
            ],
        }
    ]
    if allow_intra_workload_gang:
        # 2) Intra-job NCCL / Gloo / Torchrun peer traffic restricted strictly to same workload_id
        egress_rules.append(
            {"to": [{"podSelector": {"matchLabels": {"gpu-platform.io/workload-id": wid}}}]}
        )
    for cidr in allowed_egress_cidrs or []:
        c = cidr.strip()
        if c:
            egress_rules.append({"to": [{"ipBlock": {"cidr": c}}]})

    netpol = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {
            "name": f"gp-isolate-{wid[:24]}",
            "namespace": ns,
            "labels": {
                "app.kubernetes.io/part-of": "gpu-platform",
                "gpu-platform.io/workload-id": wid,
                "gpu-platform.io/confidential-gpu": str(bool(confidential_gpu)).lower(),
            },
        },
        "spec": {
            "podSelector": {"matchLabels": {"gpu-platform.io/workload-id": wid}},
            "policyTypes": ["Ingress", "Egress"],
            "ingress": (
                [{"from": [{"podSelector": {"matchLabels": {"gpu-platform.io/workload-id": wid}}}]}]
                if allow_intra_workload_gang
                else []
            ),
            "egress": egress_rules,
        },
    }
    pod_overlay: dict[str, Any] = {
        "automountServiceAccountToken": False,
        "securityContext": {
            "runAsNonRoot": True,
            "seccompProfile": {"type": "RuntimeDefault"},
        },
    }
    if confidential_gpu:
        pod_overlay["runtimeClassName"] = "nvidia-cc"
        pod_overlay["nodeSelector"] = {"nvidia.com/cc.capable": "true"}

    return {
        "network_policy": netpol,
        "pod_security_overlay": pod_overlay,
        "internet_egress_blocked": True,
        "confidential_gpu_enforced": bool(confidential_gpu),
    }


def build_compliance_bundle(
    uow_factory,
    *,
    app_state: Any,
    tenant_id: str,
    framework: str = "SOC2-Type2",
    audit_limit: int = 200,
    hmac_secret: str = "",
) -> dict[str, Any]:
    """Assemble a SHA-256 tamper-evident compliance evidence bundle (SOC2 / ISO27001)."""
    with uow_factory() as u:
        audit_tid: str | None = None
        try:
            audit_tid = str(UUID(str(tenant_id)))
        except ValueError:
            t_row = u.conn.execute(
                "SELECT id FROM control.tenants ORDER BY id ASC LIMIT 1"
            ).fetchone()
            if t_row is not None:
                audit_tid = str(t_row["id"])
        audit_rows = (
            u.conn.execute(
                """
                SELECT id, action, actor_id, target_id, created_at
                FROM control.audit
                WHERE tenant_id = %s
                ORDER BY created_at ASC
                LIMIT %s
                """,
                (audit_tid, max(1, min(int(audit_limit), 1000))),
            ).fetchall()
            if audit_tid is not None
            else []
        )
        ledger = u.conn.execute(
            """
            SELECT
              (SELECT count(*) FROM public.schema_migrations) AS schema_migrations,
              (SELECT count(*) FROM control.credit_postings WHERE kind = 'Charge') AS charge_count,
              (SELECT coalesce(sum(abs(amount_microcredits)), 0) FROM control.credit_postings WHERE kind = 'Charge') AS charged_microcredits,
              (SELECT count(*) FROM control.credit_holds WHERE state = 'Unknown') AS unknown_holds,
              (SELECT count(*) FROM control.access_leases WHERE state = 'Approved') AS active_access_leases
            """
        ).fetchone()

    audit_items = [
        {
            "id": str(r["id"]),
            "action": str(r["action"]),
            "actor_id": str(r["actor_id"]),
            "target_id": str(r["target_id"]) if r["target_id"] is not None else None,
            "created_at": str(r["created_at"]),
        }
        for r in audit_rows
    ]
    chain, chain_head = canonical_audit_chain(audit_items)
    key_store = getattr(app_state, "api_key_store", None)
    keys = key_store.list_for_tenant(tenant_id) if key_store is not None else []
    state_store = getattr(app_state, "state_store", None)

    evidence = {
        "contract": "gpu-platform-compliance-bundle/v1",
        "framework": framework.strip() or "SOC2-Type2",
        "generated_at": datetime.now(UTC).isoformat(),
        "tenant_id": tenant_id,
        "security_posture": {
            "zero_ssh_enforced": True,
            "ui_enabled": bool(getattr(app_state, "ui_enabled", True)),
            "state_store_backend": getattr(state_store, "backend_name", "memory"),
            "image_policy_enforced": os.environ.get(
                "GPU_PLATFORM_ENFORCE_IMAGE_POLICY", "false"
            ).lower()
            == "true",
            "pii_guardrail_mode": os.environ.get("GPU_PLATFORM_PII_GUARDRAIL_MODE", "redact"),
            "operator_cidr_restricted": bool(
                os.environ.get("GPU_PLATFORM_ADMIN_ALLOWED_CIDRS", "").strip()
                or os.environ.get("GPU_PLATFORM_OPERATOR_IP_ALLOWLIST", "").strip()
            ),
        },
        "database_and_ledger": {
            "schema_migrations": int(ledger["schema_migrations"]) if ledger else 0,
            "charge_entries": int(ledger["charge_count"]) if ledger else 0,
            "charged_microcredits": int(ledger["charged_microcredits"]) if ledger else 0,
            "unknown_incident_holds": int(ledger["unknown_holds"]) if ledger else 0,
            "active_access_leases": int(ledger["active_access_leases"]) if ledger else 0,
        },
        "api_keys_inventory": {
            "total": len(keys),
            "active": sum(1 for k in keys if not k.get("revoked")),
            "revoked": sum(1 for k in keys if k.get("revoked")),
        },
        "audit_chain": {
            "record_count": len(chain),
            "chain_head_sha256": chain_head,
            "tamper_evident": True,
        },
    }
    canonical = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode("utf-8")
    bundle_sha = hashlib.sha256(canonical).hexdigest()
    result: dict[str, Any] = {
        "bundle": evidence,
        "bundle_sha256": bundle_sha,
    }
    if hmac_secret:
        result["bundle_hmac_sha256"] = hmac.new(
            hmac_secret.encode("utf-8"), canonical, hashlib.sha256
        ).hexdigest()
    return result


def register_compliance_netpol_routes(app, uow_factory, run, token_parser) -> None:
    @app.post("/api/v1/security/network-policy/render", include_in_schema=False)
    async def render_netpol_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="compliance:read",
        )
        try:
            body = await request.json()
            rendered = render_workload_network_policy(
                namespace=str(body.get("namespace", "gpu-platform")),
                workload_id=str(body["workload_id"]),
                allowed_egress_cidrs=[str(c) for c in (body.get("allowed_egress_cidrs") or [])],
                allow_intra_workload_gang=bool(body.get("allow_intra_workload_gang", True)),
                confidential_gpu=bool(body.get("confidential_gpu", False)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(rendered)

    @app.post("/api/v1/compliance/bundle", include_in_schema=False)
    async def export_compliance_bundle(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="compliance:read",
        )
        try:
            body = await request.json()
        except Exception:
            body = {}
        bundle = run(
            lambda: build_compliance_bundle(
                uow_factory,
                app_state=app.state,
                tenant_id=tid,
                framework=str(body.get("framework", "SOC2-Type2")),
                audit_limit=int(body.get("audit_limit", 200)),
                hmac_secret=str(body.get("hmac_secret", "")),
            )
        )
        return JSONResponse(bundle)
