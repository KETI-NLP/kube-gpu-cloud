"""First-class CLI parity commands for v1.1-v1.5 platform extensions (100% headless API/CLI usable)."""

from __future__ import annotations

from typing import Annotated

import typer


def register_extension_cli(app: typer.Typer, connection, emit) -> None:
    keys_app = typer.Typer(no_args_is_help=True, help="Manage scoped API keys (gp_sk_...).")
    blueprints_app = typer.Typer(
        no_args_is_help=True, help="Browse & cost-preview verified blueprints."
    )
    webhooks_app = typer.Typer(
        no_args_is_help=True, help="Manage event webhooks & Dead-Letter Queue."
    )
    maint_app = typer.Typer(no_args_is_help=True, help="Manage GPU node maintenance windows.")
    ws_app = typer.Typer(no_args_is_help=True, help="Launch & manage interactive GPU workspaces.")
    billing_app = typer.Typer(
        no_args_is_help=True, help="Inspect GPU rate card & Chargeback reports."
    )
    orgs_app = typer.Typer(no_args_is_help=True, help="Manage Orgs, Teams & OIDC group RBAC sync.")
    cal_app = typer.Typer(
        no_args_is_help=True, help="Book & inspect advance GPU calendar reservations."
    )
    art_app = typer.Typer(
        no_args_is_help=True, help="Manage shared Model & Dataset artifact registry."
    )
    tel_app = typer.Typer(
        no_args_is_help=True, help="Inspect GPU telemetry, logs & cost/zombie anomalies."
    )
    sweeps_app = typer.Typer(
        no_args_is_help=True, help="Manage hyperparameter sweeps, early-stopping & backfill."
    )
    comp_app = typer.Typer(
        no_args_is_help=True, help="Generate NetworkPolicy isolation & SOC2/ISO27001 bundles."
    )

    app.add_typer(keys_app, name="keys")
    app.add_typer(blueprints_app, name="blueprints")
    app.add_typer(webhooks_app, name="webhooks")
    app.add_typer(maint_app, name="maintenance")
    app.add_typer(ws_app, name="workspaces")
    app.add_typer(billing_app, name="billing")
    app.add_typer(orgs_app, name="orgs")
    app.add_typer(cal_app, name="calendar")
    app.add_typer(art_app, name="artifacts")
    app.add_typer(tel_app, name="telemetry")
    app.add_typer(sweeps_app, name="sweeps")
    app.add_typer(comp_app, name="compliance")

    @app.command(
        "doctor", help="Diagnose API connectivity, TLS, auth/scopes, storage backend, and SLO."
    )
    def doctor(ctx: typer.Context):
        checks: list[dict[str, object]] = []
        with connection(ctx) as client:
            for name, method, path in (
                ("health_ready", "GET", "/health/ready"),
                ("server_version", "GET", "/version"),
                ("monitoring_slo", "GET", "/api/v1/monitoring/slo"),
            ):
                resp = client.http.request(method, path)
                ok = 200 <= resp.status_code < 300
                detail: object = resp.status_code
                if ok:
                    try:
                        body = resp.json()
                        if name == "server_version":
                            detail = f"v{body.get('version')} mode={body.get('mode')} store={body.get('state_store_backend')}"
                        elif name == "monitoring_slo":
                            detail = f"slo_healthy={body.get('slo_healthy')} avail={body.get('availability_observed')}"
                        else:
                            detail = "ready"
                    except Exception:
                        detail = "ok"
                checks.append(
                    {"check": name, "passed": ok, "status": resp.status_code, "detail": detail}
                )
        emit({"healthy": all(c["passed"] for c in checks), "url": ctx.obj["url"], "checks": checks})

    @app.command("chaos-drill", help="Run non-destructive control-plane chaos resilience drill.")
    def chaos_drill(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/ops/chaos/drill"))

    @app.command("version", help="Show server release version, mode (full/headless), and features.")
    def server_version(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/version"))

    @app.command("slo", help="Show live API availability SLO, P95 latency, and error budget.")
    def show_slo(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/monitoring/slo"))

    # --- Scoped API Keys ---
    @keys_app.command("list")
    def keys_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/api-keys"))

    @keys_app.command("create")
    def keys_create(
        ctx: typer.Context,
        name: Annotated[str, typer.Option(help="Human-readable API key name.")],
        scope: Annotated[
            list[str] | None, typer.Option("--scope", help="Allowed scope (repeatable).")
        ] = None,
        project_id: Annotated[
            str | None, typer.Option(help="Optional project UUID restriction.")
        ] = None,
        ttl_days: Annotated[int, typer.Option(min=1, max=365)] = 30,
    ):
        payload: dict[str, object] = {
            "name": name,
            "scopes": scope or ["inference:only"],
            "ttl_days": ttl_days,
        }
        if project_id:
            payload["project_id"] = project_id
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/api-keys", json=payload))

    @keys_app.command("rotate")
    def keys_rotate(ctx: typer.Context, key_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/api-keys/{key_id}/rotate"))

    @keys_app.command("revoke")
    def keys_revoke(ctx: typer.Context, key_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/api-keys/{key_id}/revoke"))

    # --- Verified Blueprints ---
    @blueprints_app.command("list")
    def bp_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/blueprints"))

    @blueprints_app.command("preview")
    def bp_preview(
        ctx: typer.Context,
        blueprint_id: str,
        gpus: Annotated[int | None, typer.Option()] = None,
        hours: Annotated[float | None, typer.Option()] = None,
        gpu_sku: Annotated[str | None, typer.Option()] = None,
    ):
        payload: dict[str, object] = {}
        if gpus is not None:
            payload["gpus"] = gpus
        if hours is not None:
            payload["duration_hours"] = hours
        if gpu_sku:
            payload["gpu_sku"] = gpu_sku
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/blueprints/{blueprint_id}/preview", json=payload))

    # --- Webhooks & DLQ ---
    @webhooks_app.command("list")
    def wh_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/ops/webhooks"))

    @webhooks_app.command("create")
    def wh_create(
        ctx: typer.Context,
        url: Annotated[str, typer.Option(help="Target webhook URL.")],
        topic: Annotated[list[str], typer.Option("--topic", help="Subscribed topic (repeatable).")],
        hmac_secret: Annotated[str, typer.Option(help="Optional HMAC-SHA256 signing secret.")] = "",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/ops/webhooks",
                    json={"url": url, "topics": topic, "hmac_secret": hmac_secret},
                )
            )

    @webhooks_app.command("delete")
    def wh_delete(ctx: typer.Context, subscription_id: str):
        with connection(ctx) as client:
            emit(client.request("DELETE", f"/api/v1/ops/webhooks/{subscription_id}"))

    @webhooks_app.command("dlq")
    def wh_dlq(
        ctx: typer.Context,
        include_replayed: Annotated[
            bool, typer.Option("--all", help="Include replayed items.")
        ] = False,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET",
                    "/api/v1/ops/webhooks/dlq",
                    params={"include_replayed": str(include_replayed).lower()},
                )
            )

    @webhooks_app.command("replay")
    def wh_replay(ctx: typer.Context, delivery_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/ops/webhooks/dlq/{delivery_id}/replay"))

    # --- Maintenance Windows ---
    @maint_app.command("list")
    def maint_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/ops/maintenance-windows"))

    @maint_app.command("schedule")
    def maint_schedule(
        ctx: typer.Context,
        node: Annotated[str, typer.Option(help="Kubernetes GPU node hostname.")],
        start_at: Annotated[str, typer.Option(help="ISO-8601 UTC window start.")],
        end_at: Annotated[str, typer.Option(help="ISO-8601 UTC window end.")],
        reason: Annotated[str, typer.Option()] = "scheduled-maintenance",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/ops/maintenance-windows",
                    json={"node": node, "start_at": start_at, "end_at": end_at, "reason": reason},
                )
            )

    # --- Interactive GPU Workspaces ---
    @ws_app.command("list")
    def ws_list(ctx: typer.Context, project_id: Annotated[str | None, typer.Option()] = None):
        params = {"project_id": project_id} if project_id else None
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/workspaces", params=params))

    @ws_app.command("create")
    def ws_create(
        ctx: typer.Context,
        project_id: Annotated[str, typer.Option()],
        ide: Annotated[str, typer.Option()] = "jupyterlab",
        gpus: Annotated[int, typer.Option(min=1, max=8)] = 1,
        idle_timeout_minutes: Annotated[int, typer.Option(min=1, max=1440)] = 30,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/workspaces",
                    json={
                        "project_id": project_id,
                        "ide": ide,
                        "gpus": gpus,
                        "idle_timeout_minutes": idle_timeout_minutes,
                    },
                )
            )

    @ws_app.command("stop")
    def ws_stop(ctx: typer.Context, workspace_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/workspaces/{workspace_id}/stop"))

    # --- Billing & Chargeback ---
    @billing_app.command("rate-card")
    def billing_rate_card(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/billing/rate-card"))

    @billing_app.command("report")
    def billing_report(
        ctx: typer.Context,
        month: Annotated[str | None, typer.Option(help="YYYY-MM (default: current month).")] = None,
        csv_output: Annotated[
            bool, typer.Option("--csv", help="Output raw CSV chargeback.")
        ] = False,
    ):
        params: dict[str, str] = {"fmt": "csv" if csv_output else "json"}
        if month:
            params["month"] = month
        with connection(ctx) as client:
            if csv_output:
                resp = client.http.request("GET", "/api/v1/billing/report", params=params)
                if not resp.is_success:
                    raise typer.Exit(3 if resp.status_code in {401, 403, 404} else 5)
                typer.echo(resp.text, nl=False)
            else:
                emit(client.request("GET", "/api/v1/billing/report", params=params))

    # --- Orgs, Teams & OIDC Group RBAC ---
    @orgs_app.command("list")
    def orgs_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/orgs"))

    @orgs_app.command("create")
    def orgs_create(
        ctx: typer.Context,
        name: Annotated[str, typer.Option()],
        gpu_quota: Annotated[int, typer.Option()] = 8,
        budget: Annotated[int, typer.Option()] = 10_000_000,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/orgs",
                    json={
                        "name": name,
                        "gpu_quota": gpu_quota,
                        "monthly_budget_microcredits": budget,
                    },
                )
            )

    @orgs_app.command("oidc-resolve")
    def orgs_oidc_resolve(
        ctx: typer.Context,
        group: Annotated[list[str], typer.Option("--group", help="OIDC group claim (repeatable).")],
    ):
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/orgs/oidc-resolve", json={"groups": group}))

    # --- GPU Calendar Reservations ---
    @cal_app.command("list")
    def cal_list(ctx: typer.Context, all_items: Annotated[bool, typer.Option("--all")] = False):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET",
                    "/api/v1/reservations/calendar",
                    params={"include_cancelled": str(all_items).lower()},
                )
            )

    @cal_app.command("book")
    def cal_book(
        ctx: typer.Context,
        title: Annotated[str, typer.Option()],
        gpus: Annotated[int, typer.Option()],
        start_at: Annotated[str, typer.Option()],
        end_at: Annotated[str, typer.Option()],
        gpu_sku: Annotated[str, typer.Option()] = "NVIDIA-H100-80GB",
        project_id: Annotated[str, typer.Option()] = "default",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/reservations/calendar",
                    json={
                        "title": title,
                        "gpu_count": gpus,
                        "gpu_sku": gpu_sku,
                        "start_at": start_at,
                        "end_at": end_at,
                        "project_id": project_id,
                    },
                )
            )

    @cal_app.command("availability")
    def cal_avail(
        ctx: typer.Context,
        start_at: Annotated[str, typer.Option()],
        end_at: Annotated[str, typer.Option()],
        gpu_sku: Annotated[str, typer.Option()] = "NVIDIA-H100-80GB",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET",
                    "/api/v1/reservations/calendar/availability",
                    params={"gpu_sku": gpu_sku, "start_at": start_at, "end_at": end_at},
                )
            )

    @cal_app.command("cancel")
    def cal_cancel(ctx: typer.Context, reservation_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/reservations/calendar/{reservation_id}/cancel"))

    # --- Shared Model & Dataset Artifact Registry ---
    @art_app.command("list")
    def art_list(
        ctx: typer.Context,
        kind: Annotated[str | None, typer.Option()] = None,
        tag: Annotated[str | None, typer.Option()] = None,
    ):
        params = {}
        if kind:
            params["kind"] = kind
        if tag:
            params["tag"] = tag
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/artifacts", params=params or None))

    @art_app.command("register")
    def art_register(
        ctx: typer.Context,
        name: Annotated[str, typer.Option()],
        version: Annotated[str, typer.Option()],
        source_uri: Annotated[str, typer.Option()],
        sha256: Annotated[str, typer.Option()],
        kind: Annotated[str, typer.Option()] = "model",
        size_gib: Annotated[float, typer.Option()] = 0.0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/artifacts",
                    json={
                        "kind": kind,
                        "name": name,
                        "version": version,
                        "source_uri": source_uri,
                        "sha256": sha256,
                        "size_gib": size_gib,
                    },
                )
            )

    @art_app.command("sync-nodes")
    def art_sync(
        ctx: typer.Context,
        artifact_id: str,
        node: Annotated[list[str], typer.Option("--node", help="Target GPU node (repeatable).")],
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST", f"/api/v1/artifacts/{artifact_id}/sync-nodes", json={"nodes": node}
                )
            )

    # --- Real-Time Telemetry, Logs & Anomalies ---
    @tel_app.command("show")
    def tel_show(ctx: typer.Context, workload_id: str):
        with connection(ctx) as client:
            emit(client.request("GET", f"/api/v1/telemetry/workloads/{workload_id}"))

    @tel_app.command("logs")
    def tel_logs(ctx: typer.Context, workload_id: str, tail: Annotated[int, typer.Option()] = 50):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET", f"/api/v1/telemetry/workloads/{workload_id}/logs", params={"tail": tail}
                )
            )

    @tel_app.command("anomalies")
    def tel_anomalies(
        ctx: typer.Context,
        baseline: Annotated[int, typer.Option()] = 50_000,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/telemetry/evaluate-anomalies",
                    json={"baseline_hourly_microcredits": baseline},
                )
            )

    # --- Hyperparameter Sweeps & Backfill ---
    @sweeps_app.command("list")
    def sweeps_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/sweeps"))

    @sweeps_app.command("backfill")
    def sweeps_backfill(ctx: typer.Context, idle_gpus: Annotated[int, typer.Option()] = 4):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST", "/api/v1/sweeps/backfill-plan", json={"idle_cluster_gpus": idle_gpus}
                )
            )

    # --- Compliance, NetworkPolicy & Carbon FinOps ---
    @comp_app.command("bundle")
    def compliance_bundle(
        ctx: typer.Context,
        framework: Annotated[str, typer.Option()] = "SOC2-Type2",
    ):
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/compliance/bundle", json={"framework": framework}))

    @comp_app.command("netpol")
    def compliance_netpol(
        ctx: typer.Context,
        workload_id: Annotated[str, typer.Option()],
        namespace: Annotated[str, typer.Option()] = "gpu-platform",
        confidential_gpu: Annotated[bool, typer.Option("--confidential-gpu")] = False,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/security/network-policy/render",
                    json={
                        "namespace": namespace,
                        "workload_id": workload_id,
                        "confidential_gpu": confidential_gpu,
                    },
                )
            )

    @billing_app.command("carbon")
    def billing_carbon(
        ctx: typer.Context,
        gpus: Annotated[int, typer.Option()] = 1,
        hours: Annotated[float, typer.Option()] = 1.0,
        gpu_sku: Annotated[str, typer.Option()] = "NVIDIA-H100-80GB",
        region: Annotated[str, typer.Option()] = "kr-seoul",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/finops/carbon-report",
                    json={
                        "region": region,
                        "workloads": [
                            {
                                "workload_id": "cli-estimate",
                                "gpu_sku": gpu_sku,
                                "gpus": gpus,
                                "duration_hours": hours,
                            }
                        ],
                    },
                )
            )
