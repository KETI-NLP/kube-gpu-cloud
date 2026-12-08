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

    app.add_typer(keys_app, name="keys")
    app.add_typer(blueprints_app, name="blueprints")
    app.add_typer(webhooks_app, name="webhooks")
    app.add_typer(maint_app, name="maintenance")
    app.add_typer(ws_app, name="workspaces")
    app.add_typer(billing_app, name="billing")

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
