"""First-class CLI parity commands for v1.1-v2.2 platform extensions (100% headless API/CLI usable)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated, Any

import typer


def _context_store_path() -> Path:
    custom = os.environ.get("GPU_PLATFORM_CONTEXT_FILE", "").strip()
    if custom:
        return Path(custom)
    return Path.home() / ".gpuctl" / "contexts.json"


def _load_contexts() -> dict[str, Any]:
    path = _context_store_path()
    if not path.is_file():
        return {"current": "", "contexts": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "current": str(data.get("current", "")),
                "contexts": dict(data.get("contexts") or {}),
            }
    except Exception:
        pass
    return {"current": "", "contexts": {}}


def _save_contexts(data: dict[str, Any]) -> None:
    path = _context_store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass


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
    gitops_app = typer.Typer(
        no_args_is_help=True,
        help="Reconcile declarative Kubernetes CRDs (GpuWorkspace, GpuReservation, ModelArtifact).",
    )
    batches_app = typer.Typer(
        no_args_is_help=True, help="Manage 50%-discounted OpenAI Batch API jobs (/v1/batches)."
    )
    canary_app = typer.Typer(
        no_args_is_help=True, help="Manage Canary / Shadow A-B model traffic rules & evaluations."
    )
    sched_app = typer.Typer(
        no_args_is_help=True,
        help="Configure pluggable scheduling policies, priority queue, expedite, preempt/resume & replay.",
    )
    wf_app = typer.Typer(
        no_args_is_help=True,
        help="Manage DAG dependency pipelines, OOM auto-mitigation & Slurm-style Job Arrays.",
    )
    opt_app = typer.Typer(
        no_args_is_help=True,
        help="Run GPU defragmentation planning, team quota lending & node burn-in/straggler checks.",
    )
    iam_app = typer.Typer(
        no_args_is_help=True,
        help="Manage Hybrid IAM preset roles, AWS-style custom policies, bindings & dry-run evaluation.",
    )
    train_app = typer.Typer(
        no_args_is_help=True,
        help="Plan 3D parallelism (TPxPPxDP+ZeRO), Pollux Goodput, Young-Daly & GRPO/RLHF colocation.",
    )
    fed_app = typer.Typer(
        no_args_is_help=True,
        help="Manage multi-cluster GPU federation and global dataset/carbon-aware routing.",
    )
    sbx_app = typer.Typer(
        no_args_is_help=True,
        help="Manage warm isolated Agent Sandbox pools for coding/RL evaluation.",
    )
    ctx_app = typer.Typer(
        no_args_is_help=True,
        help="Switch between named GPU cluster contexts (~/.gpuctl/contexts.json).",
    )
    vol_app = typer.Typer(
        no_args_is_help=True,
        help="Manage shared persistent volumes (RWX/ROX/RWO) and snapshots.",
    )
    sec_app = typer.Typer(
        no_args_is_help=True,
        help="Manage encrypted project secrets (HF_TOKEN, WANDB_API_KEY, etc.).",
    )
    exp_app = typer.Typer(
        no_args_is_help=True,
        help="Air-gapped built-in experiment tracking, metric logging, and run diffs.",
    )
    qreq_app = typer.Typer(
        no_args_is_help=True,
        help="Submit and approve self-service temporary GPU/budget quota increase requests.",
    )
    llmops_app = typer.Typer(
        no_args_is_help=True,
        help="Manage prompt registry, LLM traces & 1-click SFT/DPO/GRPO Data Flywheel exports.",
    )
    guard_app = typer.Typer(
        no_args_is_help=True,
        help="Configure and evaluate AI agent tool-call security guardrails.",
    )
    lineage_app = typer.Typer(
        no_args_is_help=True,
        help="Trace end-to-end Model-Data governance lineage graphs.",
    )
    cron_app = typer.Typer(
        no_args_is_help=True,
        help="Schedule and trigger recurring green-window GPU CronJobs.",
    )
    cap_app = typer.Typer(
        no_args_is_help=True,
        help="Compute Buy-On-Prem vs Cloud-Burst GPU capacity ROI and break-even months.",
    )
    dr_app = typer.Typer(
        no_args_is_help=True,
        help="Export and restore signed tenant DR configuration snapshots.",
    )
    rec_app = typer.Typer(
        no_args_is_help=True,
        help="Inspect and trigger the autonomous background reconciler daemon.",
    )
    mm_app = typer.Typer(
        no_args_is_help=True,
        help="Invoke multimodal audio transcription (Whisper) and image generation (Flux/SDXL).",
    )
    mon_app = typer.Typer(
        no_args_is_help=True,
        help="Inspect live cluster nodes, per-GPU telemetry, allocated-but-idle GPU radar & alerts.",
    )
    env_app = typer.Typer(
        no_args_is_help=True,
        help="Manage deterministic ML Environment Recipes (Dockerfile + Rootless Kaniko Jobs).",
    )
    evals_app = typer.Typer(
        no_args_is_help=True,
        help="Run A/B model and prompt evaluation harnesses with Canary promotion gates.",
    )
    budgets_app = typer.Typer(
        no_args_is_help=True,
        help="Configure and evaluate team/project monthly hard GPU credit budget caps.",
    )
    ckpts_app = typer.Typer(
        no_args_is_help=True,
        help="Browse, retention-prune, 1-click resume & promote training checkpoints.",
    )
    apps_app = typer.Typer(
        no_args_is_help=True,
        help="Deploy & manage in-house AI demo apps (Gradio/Streamlit/ComfyUI/FastAPI) with Scale-to-Zero.",
    )
    auto_app = typer.Typer(
        no_args_is_help=True,
        help="Manage No-Code IF-THEN event automation rules.",
    )
    inv_app = typer.Typer(
        no_args_is_help=True,
        help="Generate official cost-center invoices and 4-Eyes credit top-up requests.",
    )
    exec_app = typer.Typer(
        no_args_is_help=True,
        help="Operate Zero-SSH K8s execution actuator & real upstream inference proxy bridges.",
    )
    storage_app = typer.Typer(
        no_args_is_help=True,
        help="Inspect extension storage stats and run retention garbage collection.",
    )
    users_app = typer.Typer(
        no_args_is_help=True,
        help="Manage local user accounts and role-scoped RBAC directory.",
    )
    clusters_app = typer.Typer(
        no_args_is_help=True,
        help="Register, test, list, and remove Kubernetes GPU clusters via kubeconfig (encrypted at rest).",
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
    app.add_typer(gitops_app, name="gitops")
    app.add_typer(batches_app, name="batches")
    app.add_typer(canary_app, name="canary")
    app.add_typer(sched_app, name="scheduler")
    app.add_typer(wf_app, name="workflows")
    app.add_typer(opt_app, name="optimizer")
    app.add_typer(iam_app, name="iam")
    app.add_typer(train_app, name="training")
    app.add_typer(fed_app, name="federation")
    app.add_typer(sbx_app, name="sandboxes")
    app.add_typer(ctx_app, name="context")
    app.add_typer(vol_app, name="volumes")
    app.add_typer(sec_app, name="secrets")
    app.add_typer(exp_app, name="experiments")
    app.add_typer(qreq_app, name="quota-requests")
    app.add_typer(llmops_app, name="llmops")
    app.add_typer(guard_app, name="guardrails")
    app.add_typer(lineage_app, name="lineage")
    app.add_typer(cron_app, name="cronjobs")
    app.add_typer(env_app, name="env")
    app.add_typer(evals_app, name="evals")
    app.add_typer(budgets_app, name="budgets")
    app.add_typer(ckpts_app, name="checkpoints")
    app.add_typer(apps_app, name="apps")
    app.add_typer(auto_app, name="automations")
    app.add_typer(inv_app, name="invoices")
    app.add_typer(exec_app, name="execution")
    app.add_typer(storage_app, name="storage")
    app.add_typer(users_app, name="users")
    app.add_typer(clusters_app, name="clusters")
    app.add_typer(cap_app, name="capacity")
    app.add_typer(dr_app, name="dr")
    app.add_typer(rec_app, name="reconciler")
    app.add_typer(mm_app, name="multimodal")
    app.add_typer(mon_app, name="monitor")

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

    @cal_app.command("find-slots")
    def cal_find_slots(
        ctx: typer.Context,
        gpu_sku: Annotated[str, typer.Option("--sku")] = "NVIDIA-H100-80GB",
        gpus: Annotated[int, typer.Option("--gpus")] = 4,
        hours: Annotated[int, typer.Option("--hours")] = 4,
        auto_book: Annotated[bool, typer.Option("--auto-book")] = False,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/reservations/calendar/find-slots",
                    json={
                        "gpu_sku": gpu_sku,
                        "gpu_count": gpus,
                        "duration_hours": hours,
                        "auto_book": auto_book,
                    },
                )
            )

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

    @tel_app.command("diagnose")
    def tel_diagnose(
        ctx: typer.Context,
        workload_id: Annotated[str, typer.Option()],
        gpu_util: Annotated[float, typer.Option("--gpu-util")] = 35.0,
        vram_pct: Annotated[float, typer.Option("--vram-pct")] = 55.0,
        dataloader_pct: Annotated[float, typer.Option("--dataloader-pct")] = 0.0,
        nccl_wait_pct: Annotated[float, typer.Option("--nccl-wait-pct")] = 0.0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/telemetry/diagnose-bottleneck",
                    json={
                        "workload_id": workload_id,
                        "gpu_util_pct": gpu_util,
                        "vram_used_pct": vram_pct,
                        "dataloader_time_pct": dataloader_pct,
                        "nccl_wait_pct": nccl_wait_pct,
                    },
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

    # --- GitOps CRD Reconciler ---
    @gitops_app.command("apply")
    def gitops_apply(
        ctx: typer.Context,
        file: Annotated[
            Path, typer.Option("-f", "--file", help="Path to a JSON CRD manifest or list.")
        ],
    ):
        raw = json.loads(file.read_text(encoding="utf-8"))
        payload = (
            raw
            if isinstance(raw, dict) and "manifests" in raw
            else {"manifests": raw if isinstance(raw, list) else [raw]}
        )
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/gitops/reconcile", json=payload))

    # --- OpenAI Batch API (/v1/batches) ---
    @batches_app.command("list")
    def batches_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/v1/batches"))

    @batches_app.command("get")
    def batches_get(ctx: typer.Context, batch_id: str):
        with connection(ctx) as client:
            emit(client.request("GET", f"/v1/batches/{batch_id}"))

    @batches_app.command("process")
    def batches_process(ctx: typer.Context, batch_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/v1/batches/{batch_id}/process"))

    @batches_app.command("cancel")
    def batches_cancel(ctx: typer.Context, batch_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/v1/batches/{batch_id}/cancel"))

    # --- Canary / Shadow A-B Model Routing ---
    @canary_app.command("list")
    def canary_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/openai/canary"))

    @canary_app.command("set")
    def canary_set(
        ctx: typer.Context,
        primary_model: Annotated[str, typer.Option()],
        canary_model: Annotated[str, typer.Option()],
        weight: Annotated[int, typer.Option(min=0, max=100)] = 10,
        shadow: Annotated[bool, typer.Option("--shadow")] = False,
        max_error_rate: Annotated[float, typer.Option()] = 0.05,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/openai/canary",
                    json={
                        "primary_model": primary_model,
                        "canary_model": canary_model,
                        "canary_weight_pct": weight,
                        "shadow_mode": shadow,
                        "max_error_rate": max_error_rate,
                    },
                )
            )

    @canary_app.command("evaluate")
    def canary_evaluate(ctx: typer.Context, primary_model: Annotated[str, typer.Option()]):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/openai/canary/evaluate",
                    json={"primary_model": primary_model},
                )
            )

    # --- Native JSON-RPC 2.0 MCP Server (stdio) ---
    @app.command(
        "mcp-serve",
        help="Start zero-dependency JSON-RPC 2.0 MCP server over stdio for Claude/Gemini/Cursor.",
    )
    def mcp_serve(ctx: typer.Context):
        from gpu_platform_client.mcp_server import GpuCloudMcpServer
        from gpu_platform_client.sdk import GpuCloud

        url = ctx.obj.get("url")
        token = ctx.obj.get("api_key") or ctx.obj.get("token")
        with GpuCloud(url=url, api_key=token) as sdk:
            GpuCloudMcpServer(sdk).serve_stdio()

    # --- Pluggable Scheduler, Priority Queue, Expedite, Explainer & Replay ---
    @sched_app.command("policy")
    def sched_policy(
        ctx: typer.Context,
        algorithm: Annotated[str | None, typer.Option()] = None,
        placement: Annotated[str | None, typer.Option()] = None,
        preemption: Annotated[bool | None, typer.Option("--preemption/--no-preemption")] = None,
    ):
        with connection(ctx) as client:
            if algorithm is None and placement is None and preemption is None:
                emit(client.request("GET", "/api/v1/scheduler/policy"))
            else:
                payload: dict[str, object] = {}
                if algorithm is not None:
                    payload["algorithm"] = algorithm
                if placement is not None:
                    payload["placement_strategy"] = placement
                if preemption is not None:
                    payload["preemption_enabled"] = preemption
                emit(client.request("PUT", "/api/v1/scheduler/policy", json=payload))

    @sched_app.command("queue")
    def sched_queue(ctx: typer.Context, total_gpus: Annotated[int, typer.Option()] = 8):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET", "/api/v1/scheduler/queue", params={"cluster_total_gpus": total_gpus}
                )
            )

    @sched_app.command("submit")
    def sched_submit(
        ctx: typer.Context,
        name: Annotated[str, typer.Option()],
        gpus: Annotated[int, typer.Option(min=1)] = 1,
        priority: Annotated[str, typer.Option()] = "normal",
        team: Annotated[str, typer.Option()] = "default",
        minutes: Annotated[float, typer.Option()] = 60.0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/scheduler/jobs",
                    json={
                        "name": name,
                        "gpus": gpus,
                        "priority_tier": priority,
                        "team_id": team,
                        "estimated_minutes": minutes,
                    },
                )
            )

    @sched_app.command("expedite")
    def sched_expedite(
        ctx: typer.Context,
        job_id: str,
        reason: Annotated[str, typer.Option(help="Audit reason for urgent queue jump.")],
        force_admin: Annotated[bool, typer.Option("--force-admin")] = False,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    f"/api/v1/scheduler/jobs/{job_id}/expedite",
                    json={"reason": reason, "force_admin": force_admin},
                )
            )

    @sched_app.command("explain")
    def sched_explain(
        ctx: typer.Context,
        job_id: str,
        free_gpus: Annotated[int, typer.Option()] = 0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET",
                    f"/api/v1/scheduler/jobs/{job_id}/explain",
                    params={"cluster_free_gpus": free_gpus},
                )
            )

    @sched_app.command("approve")
    def sched_approve(
        ctx: typer.Context,
        job_id: str,
        reject: Annotated[bool, typer.Option("--reject")] = False,
        note: Annotated[str, typer.Option()] = "",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    f"/api/v1/scheduler/jobs/{job_id}/approval",
                    json={"approved": not reject, "note": note},
                )
            )

    @sched_app.command("replay")
    def sched_replay(ctx: typer.Context, job_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/scheduler/jobs/{job_id}/replay", json={}))

    @sched_app.command("partitions")
    def sched_partitions(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/scheduler/partitions"))

    @sched_app.command("simulate")
    def sched_simulate(
        ctx: typer.Context,
        free_gpus: Annotated[int, typer.Option()] = 4,
        total_gpus: Annotated[int, typer.Option()] = 8,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/scheduler/simulate",
                    json={
                        "algorithms": [
                            "fifo",
                            "priority",
                            "easy_backfill",
                            "tiresias_las",
                            "deadline_edf",
                        ],
                        "cluster_nodes": [
                            {"node": "sim-1", "total_gpus": total_gpus, "free_gpus": free_gpus}
                        ],
                    },
                )
            )

    # --- DAG Pipelines & Job Arrays ---
    @wf_app.command("dags")
    def wf_list_dags(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/workflows/dags"))

    @wf_app.command("array-create")
    def wf_array_create(
        ctx: typer.Context,
        name: Annotated[str, typer.Option()],
        spec: Annotated[str, typer.Option(help="Slurm-style array spec, e.g. '0-15%4'.")],
        gpus_per_task: Annotated[int, typer.Option(min=1)] = 1,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/workflows/arrays",
                    json={"name": name, "array_spec": spec, "gpus_per_task": gpus_per_task},
                )
            )

    # --- Defrag, Quota Lending & Node Burn-In ---
    @opt_app.command("loans")
    def opt_loans(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/quotas/lend"))

    @opt_app.command("burn-in-list")
    def opt_burnin_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/nodes/burn-in"))

    # --- Hybrid IAM (Preset Roles + AWS-Style Custom Policies) ---
    @iam_app.command("roles")
    def iam_roles(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/iam/roles"))

    @iam_app.command("policies")
    def iam_policies(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/iam/policies"))

    @iam_app.command("bindings")
    def iam_bindings(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/iam/bindings"))

    @iam_app.command("eval")
    def iam_eval(
        ctx: typer.Context,
        principal: Annotated[list[str], typer.Option("--principal")],
        action: Annotated[str, typer.Option()],
        resource: Annotated[str, typer.Option()] = "*",
        role: Annotated[list[str] | None, typer.Option("--role")] = None,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/iam/evaluate",
                    json={
                        "principals": principal,
                        "action": action,
                        "resource": resource,
                        "extra_roles": role,
                    },
                )
            )

    # --- Distributed Training Algorithms (3D Parallel, Pollux Goodput, Young-Daly) ---
    @train_app.command("plan-3d")
    def train_plan_3d(
        ctx: typer.Context,
        params_b: Annotated[float, typer.Option("--params-b")],
        nodes: Annotated[int, typer.Option()] = 1,
        gpus_per_node: Annotated[int, typer.Option()] = 8,
        gpu_sku: Annotated[str, typer.Option()] = "NVIDIA-H100-80GB",
        precision: Annotated[str, typer.Option()] = "bf16",
        mode: Annotated[str, typer.Option()] = "full_ft",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/training/plan-3d-parallel",
                    json={
                        "model_params_b": params_b,
                        "nodes": nodes,
                        "gpus_per_node": gpus_per_node,
                        "gpu_sku": gpu_sku,
                        "precision": precision,
                        "training_mode": mode,
                    },
                )
            )

    @train_app.command("checkpoint-interval")
    def train_ckpt_interval(
        ctx: typer.Context,
        write_minutes: Annotated[float, typer.Option("--write-minutes")],
        mtbf_hours: Annotated[float, typer.Option("--mtbf-hours")] = 48.0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/training/checkpoint-interval",
                    json={"checkpoint_write_minutes": write_minutes, "mtbf_hours": mtbf_hours},
                )
            )

    @billing_app.command("temporal-shift")
    def billing_temporal_shift(
        ctx: typer.Context,
        duration_hours: Annotated[int, typer.Option()],
        deadline_hours: Annotated[int, typer.Option()] = 24,
        gpus: Annotated[int, typer.Option()] = 4,
        carbon_weight: Annotated[float, typer.Option()] = 0.5,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/finops/temporal-shift",
                    json={
                        "duration_hours": duration_hours,
                        "deadline_hours": deadline_hours,
                        "gpus": gpus,
                        "carbon_weight": carbon_weight,
                    },
                )
            )

    @train_app.command("plan-grpo")
    def train_plan_grpo(
        ctx: typer.Context,
        params_b: Annotated[float, typer.Option("--params-b")],
        gpus: Annotated[int, typer.Option()] = 8,
        group_size: Annotated[int, typer.Option()] = 8,
        algorithm: Annotated[str, typer.Option()] = "grpo",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/ai-workloads/grpo-plan",
                    json={
                        "actor_params_b": params_b,
                        "total_gpus": gpus,
                        "group_size": group_size,
                        "algorithm": algorithm,
                    },
                )
            )

    @fed_app.command("clusters")
    def fed_clusters(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/federation/clusters"))

    @fed_app.command("route")
    def fed_route(
        ctx: typer.Context,
        gpus: Annotated[int, typer.Option()] = 4,
        gpu_sku: Annotated[str | None, typer.Option()] = None,
        dataset: Annotated[str | None, typer.Option()] = None,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/federation/route",
                    json={"gpus": gpus, "gpu_sku": gpu_sku, "dataset_name": dataset},
                )
            )

    @sbx_app.command("list")
    def sbx_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/ai-workloads/sandboxes"))

    @sbx_app.command("acquire")
    def sbx_acquire(
        ctx: typer.Context,
        agent_id: Annotated[str, typer.Option()] = "cli-agent",
        task_id: Annotated[str, typer.Option()] = "",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/ai-workloads/sandboxes/acquire",
                    json={"agent_id": agent_id, "task_id": task_id},
                )
            )

    # --- v3.1.0 Multi-Context Profile Manager ---
    @ctx_app.command("add")
    def ctx_add(
        name: Annotated[str, typer.Argument(help="Context profile name, e.g. prod or lab.")],
        url: Annotated[str, typer.Option("--url")],
        api_key: Annotated[str, typer.Option("--api-key")] = "",
        use: Annotated[bool, typer.Option("--use")] = True,
    ):
        data = _load_contexts()
        data["contexts"][name] = {
            "url": url.rstrip("/"),
            "api_key_set": bool(api_key),
            "api_key": api_key,
        }
        if use or not data["current"]:
            data["current"] = name
        _save_contexts(data)
        emit({"current": data["current"], "saved": name, "url": url.rstrip("/")})

    @ctx_app.command("use")
    def ctx_use(name: Annotated[str, typer.Argument()]):
        data = _load_contexts()
        if name not in data["contexts"]:
            raise typer.BadParameter(f"Unknown context '{name}'")
        data["current"] = name
        _save_contexts(data)
        emit({"current": name, "url": data["contexts"][name]["url"]})

    @ctx_app.command("list")
    def ctx_list():
        data = _load_contexts()
        items = [
            {
                "name": k,
                "active": k == data["current"],
                "url": v.get("url", ""),
                "api_key_set": bool(v.get("api_key")),
            }
            for k, v in sorted(data["contexts"].items())
        ]
        emit({"current": data["current"], "items": items})

    @ctx_app.command("delete")
    def ctx_delete(name: Annotated[str, typer.Argument()]):
        data = _load_contexts()
        existed = data["contexts"].pop(name, None) is not None
        if data["current"] == name:
            data["current"] = next(iter(data["contexts"].keys()), "")
        _save_contexts(data)
        emit({"deleted": existed, "current": data["current"]})

    # --- v3.1.0 Live Terminal Overview (`gpuctl top`) ---
    @app.command(
        "top",
        help="Show live cluster overview (version, SLO, partitions, quick runs & workspaces).",
    )
    def cli_top(ctx: typer.Context):
        with connection(ctx) as client:
            ver = client.request("GET", "/version")
            slo = client.request("GET", "/api/v1/monitoring/slo")
            parts = client.request("GET", "/api/v1/scheduler/partitions")
            runs = client.request("GET", "/api/v1/quick/runs")
            emit(
                {
                    "version": ver.get("version"),
                    "mode": ver.get("mode"),
                    "slo_healthy": slo.get("slo_healthy"),
                    "partitions": len(parts.get("items") or []),
                    "quick_runs": len(runs.get("items") or []),
                    "partition_summary": [
                        {
                            "name": p.get("name"),
                            "algorithm": p.get("algorithm"),
                            "max_gpus": p.get("max_gpus"),
                        }
                        for p in (parts.get("items") or [])
                    ],
                }
            )

    # --- v3.1.0 1-Click Local Run / Clone (`gpuctl run`) ---
    @app.command("run", help="1-Click execute local code on GPUs or clone an existing run.")
    def cli_quick_run(
        ctx: typer.Context,
        command: Annotated[
            list[str] | None, typer.Argument(help="Command to execute, e.g. python train.py")
        ] = None,
        gpus: Annotated[int, typer.Option("--gpus")] = 1,
        gpu_sku: Annotated[str, typer.Option("--gpu-sku")] = "NVIDIA-H100-80GB",
        clone: Annotated[
            str | None, typer.Option("--clone", help="Clone an existing run_id.")
        ] = None,
        pkg: Annotated[
            list[str] | None, typer.Option("--pkg", help="Declarative pip/uv package.")
        ] = None,
        secret: Annotated[
            list[str] | None, typer.Option("--secret", help="Secret name to inject.")
        ] = None,
        volume: Annotated[
            list[str] | None, typer.Option("--volume", help="Volume ID to mount.")
        ] = None,
        name: Annotated[str, typer.Option("--name")] = "",
    ):
        with connection(ctx) as client:
            if clone:
                body: dict[str, Any] = {"gpus": gpus}
                if command:
                    body["command"] = list(command)
                if name:
                    body["name"] = name
                emit(client.request("POST", f"/api/v1/quick/runs/{clone}/clone", json=body))
                return
            cmd_list = list(command or ["python", "train.py"])
            emit(
                client.request(
                    "POST",
                    "/api/v1/quick/run",
                    json={
                        "name": name,
                        "command": cmd_list,
                        "gpus": gpus,
                        "gpu_sku": gpu_sku,
                        "env_packages": list(pkg or []),
                        "secret_names": list(secret or []),
                        "volume_ids": list(volume or []),
                    },
                )
            )

    # --- v3.1.0 1-Click Hugging Face Model Deploy (`gpuctl deploy`) ---
    @app.command(
        "deploy",
        help="1-Click deploy a Hugging Face model (hf://org/model) to OpenAI + Anthropic endpoints.",
    )
    def cli_deploy_hf(
        ctx: typer.Context,
        model_ref: Annotated[str, typer.Argument(help="e.g. hf://Qwen/Qwen2.5-72B-Instruct")],
        gpu_sku: Annotated[str, typer.Option("--gpu-sku")] = "NVIDIA-H100-80GB",
        quantization: Annotated[str, typer.Option("--quantization")] = "auto",
        engine: Annotated[str, typer.Option("--engine")] = "vllm",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/quick/deploy-model",
                    json={
                        "model_ref": model_ref,
                        "gpu_sku": gpu_sku,
                        "quantization": quantization,
                        "engine": engine,
                    },
                )
            )

    # --- v3.1.0 Failed Job Root-Cause Auto-Diagnoser (`gpuctl diagnose`) ---
    @app.command(
        "diagnose",
        help="Analyze failed GPU workload logs/events and suggest immediate fix commands.",
    )
    def cli_diagnose(
        ctx: typer.Context,
        log_text: Annotated[str, typer.Option("--log-text", help="Failure log snippet.")] = "",
        logs_file: Annotated[Path | None, typer.Option("--logs-file")] = None,
        exit_code: Annotated[int | None, typer.Option("--exit-code")] = None,
        job_id: Annotated[str, typer.Option("--job-id")] = "",
    ):
        lines: list[str] = []
        if logs_file and logs_file.is_file():
            lines.extend(logs_file.read_text(encoding="utf-8").splitlines()[-100:])
        if log_text:
            lines.extend(log_text.splitlines())
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/diagnostics/analyze-failure",
                    json={"job_id": job_id, "exit_code": exit_code, "log_lines": lines},
                )
            )

    # --- v3.1.0 Shared Volumes ---
    @vol_app.command("list")
    def vol_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/volumes"))

    @vol_app.command("create")
    def vol_create(
        ctx: typer.Context,
        name: Annotated[str, typer.Option()],
        size_gib: Annotated[int, typer.Option("--size-gib")] = 100,
        access_mode: Annotated[str, typer.Option("--access-mode")] = "RWX",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/volumes",
                    json={"name": name, "size_gib": size_gib, "access_mode": access_mode},
                )
            )

    @vol_app.command("snapshot")
    def vol_snapshot(
        ctx: typer.Context,
        volume_id: str,
        label: Annotated[str, typer.Option()] = "",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST", f"/api/v1/volumes/{volume_id}/snapshot", json={"label": label}
                )
            )

    # --- v3.1.0 Encrypted Secrets Vault ---
    @sec_app.command("list")
    def sec_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/secrets"))

    @sec_app.command("set")
    def sec_set(
        ctx: typer.Context,
        name: str,
        value: Annotated[str, typer.Option("--value")],
        description: Annotated[str, typer.Option()] = "",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/secrets",
                    json={"name": name, "value": value, "description": description},
                )
            )

    @sec_app.command("delete")
    def sec_delete(ctx: typer.Context, name: str):
        with connection(ctx) as client:
            emit(client.request("DELETE", f"/api/v1/secrets/{name}"))

    # --- v3.1.0 Air-Gapped Experiments ---
    @exp_app.command("list")
    def exp_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/experiments/runs"))

    @exp_app.command("diff")
    def exp_diff(
        ctx: typer.Context,
        run_a: str,
        run_b: str,
        metric: Annotated[str, typer.Option()] = "eval_loss",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/experiments/diff",
                    json={"run_a_id": run_a, "run_b_id": run_b, "primary_metric": metric},
                )
            )

    # --- v3.1.0 Self-Service Quota Requests ---
    @qreq_app.command("list")
    def qreq_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/quota-requests"))

    @qreq_app.command("request")
    def qreq_submit(
        ctx: typer.Context,
        team_id: Annotated[str, typer.Option()] = "default-team",
        extra_gpus: Annotated[int, typer.Option("--extra-gpus")] = 4,
        duration_hours: Annotated[int, typer.Option("--duration-hours")] = 72,
        justification: Annotated[str, typer.Option()] = "Paper deadline training burst",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/quota-requests",
                    json={
                        "team_id": team_id,
                        "extra_gpus": extra_gpus,
                        "duration_hours": duration_hours,
                        "justification": justification,
                    },
                )
            )

    @qreq_app.command("decide")
    def qreq_decide(
        ctx: typer.Context,
        request_id: str,
        decision: Annotated[str, typer.Option()] = "approve",
        note: Annotated[str, typer.Option()] = "",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    f"/api/v1/quota-requests/{request_id}/decide",
                    json={"decision": decision, "note": note},
                )
            )

    # --- v3.2.0 LLMOps Flywheel, Tool Guardrails, Lineage, CronJobs, Capacity ROI & DR ---
    @llmops_app.command("prompts")
    def llmops_prompts(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/llmops/prompts"))

    @llmops_app.command("export-flywheel")
    def llmops_export_flywheel(
        ctx: typer.Context,
        fmt: Annotated[str, typer.Option("--format")] = "dpo",
        model: Annotated[str | None, typer.Option()] = None,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/llmops/flywheel/export-dataset",
                    json={"format": fmt, "model": model},
                )
            )

    @guard_app.command("eval-tool")
    def guard_eval_tool(
        ctx: typer.Context,
        tool_name: str,
        args_json: Annotated[str, typer.Option("--args-json")] = "{}",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/guardrails/tools/evaluate",
                    json={"tool_name": tool_name, "arguments": json.loads(args_json)},
                )
            )

    @lineage_app.command("trace")
    def lineage_trace(ctx: typer.Context, node_id: str):
        with connection(ctx) as client:
            emit(client.request("GET", f"/api/v1/lineage/trace/{node_id}"))

    @cron_app.command("list")
    def cron_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/cronjobs"))

    @cron_app.command("trigger")
    def cron_trigger(ctx: typer.Context, cronjob_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/cronjobs/{cronjob_id}/trigger", json={}))

    @cap_app.command("roi")
    def cap_roi(
        ctx: typer.Context,
        gpu_sku: Annotated[str, typer.Option("--gpu-sku")] = "NVIDIA-H100-80GB",
        gpus: Annotated[int, typer.Option("--gpus")] = 8,
        utilization: Annotated[float, typer.Option("--utilization")] = 75.0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/capacity/roi-plan",
                    json={
                        "gpu_sku": gpu_sku,
                        "gpu_count": gpus,
                        "expected_utilization_pct": utilization,
                    },
                )
            )

    @dr_app.command("export")
    def dr_export(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/dr/export", json={}))

    @rec_app.command("status")
    def rec_status(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/reconciler/status"))

    @rec_app.command("run-once")
    def rec_run_once(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/reconciler/run-once", json={}))

    @mm_app.command("generate-image")
    def mm_gen_image(
        ctx: typer.Context,
        prompt: str,
        model: Annotated[str, typer.Option()] = "flux-1-schnell",
        size: Annotated[str, typer.Option()] = "1024x1024",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/v1/images/generations",
                    json={"prompt": prompt, "model": model, "size": size},
                )
            )

    # --- v3.4.0 Live Cluster Monitor CLI (`gpuctl monitor`) ---
    @mon_app.command("overview")
    def mon_overview(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/cluster-monitor/overview"))

    @mon_app.command("nodes")
    def mon_nodes(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/cluster-monitor/nodes"))

    @mon_app.command("gpus")
    def mon_gpus(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/cluster-monitor/gpus"))

    @mon_app.command("idle-radar")
    def mon_idle_radar(
        ctx: typer.Context,
        max_sm: Annotated[float, typer.Option("--max-sm")] = 5.0,
        min_idle_minutes: Annotated[float, typer.Option("--min-idle-minutes")] = 15.0,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET",
                    "/api/v1/cluster-monitor/idle-radar",
                    params={"max_sm_util_pct": max_sm, "min_idle_minutes": min_idle_minutes},
                )
            )

    @mon_app.command("alerts")
    def mon_alerts(
        ctx: typer.Context,
        status: Annotated[str | None, typer.Option()] = None,
    ):
        with connection(ctx) as client:
            params = {"status": status} if status else None
            emit(client.request("GET", "/api/v1/cluster-monitor/alerts", params=params))

    @mon_app.command("ack")
    def mon_ack(ctx: typer.Context, alert_id: str):
        with connection(ctx) as client:
            emit(client.request("POST", f"/api/v1/cluster-monitor/alerts/{alert_id}/ack", json={}))

    # --- v3.5.0 Auto-Reaper, Digest, Slurm Migration, Env Recipes, Evals & Team Budgets ---
    @mon_app.command("reap-idle")
    def mon_reap_idle(
        ctx: typer.Context,
        dry_run: Annotated[bool, typer.Option("--dry-run/--execute")] = True,
        force: Annotated[bool, typer.Option("--force")] = True,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/cluster-monitor/reap-idle",
                    json={"dry_run": dry_run, "force": force},
                )
            )

    @mon_app.command("digest")
    def mon_digest(
        ctx: typer.Context,
        dispatch: Annotated[bool, typer.Option("--dispatch")] = False,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST", "/api/v1/cluster-monitor/daily-digest", json={"dispatch": dispatch}
                )
            )

    # --- v4.2.0 Interactive Cluster Topology CLI (`gpuctl monitor topology`) ---
    @mon_app.command("topology")
    def mon_topology(
        ctx: typer.Context,
        include_k8s: Annotated[bool, typer.Option("--include-k8s/--no-k8s")] = True,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "GET",
                    "/api/v1/cluster-monitor/topology",
                    params={"include_k8s": str(include_k8s).lower()},
                )
            )

    @mon_app.command("topology-sync")
    def mon_topology_sync(
        ctx: typer.Context,
        mode: Annotated[str, typer.Option("--mode")] = "auto",
        seed_demo_if_empty: Annotated[bool, typer.Option("--seed-demo")] = False,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/cluster-monitor/topology/sync",
                    json={"mode": mode, "seed_demo_if_empty": seed_demo_if_empty},
                )
            )

    @mon_app.command("clusters")
    def mon_clusters(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/cluster-monitor/clusters"))

    @app.command("import-slurm")
    def import_slurm_cmd(
        ctx: typer.Context,
        script_file: Annotated[Path, typer.Argument(help="Path to Slurm .sh sbatch script.")],
        auto_submit: Annotated[bool, typer.Option("--submit")] = False,
    ):
        text = script_file.read_text(encoding="utf-8")
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/migrate/slurm",
                    json={"script_text": text, "auto_submit": auto_submit},
                )
            )

    @env_app.command("create")
    def env_create(
        ctx: typer.Context,
        name: Annotated[str, typer.Option()],
        base_image: Annotated[str, typer.Option()],
        pip: Annotated[list[str] | None, typer.Option("--pip")] = None,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/environments",
                    json={"name": name, "base_image": base_image, "pip_packages": pip or []},
                )
            )

    @env_app.command("list")
    def env_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/environments"))

    @evals_app.command("list")
    def evals_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/evals/runs"))

    @budgets_app.command("set-cap")
    def budgets_set_cap(
        ctx: typer.Context,
        team_id: Annotated[str, typer.Option()],
        monthly_limit: Annotated[int, typer.Option()],
        action: Annotated[str, typer.Option()] = "block",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "PUT",
                    "/api/v1/budgets/team-caps",
                    json={
                        "team_id": team_id,
                        "monthly_limit_microcredits": monthly_limit,
                        "action_on_exceed": action,
                    },
                )
            )

    @budgets_app.command("list")
    def budgets_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/budgets/team-caps"))

    # --- v3.6.0 Everyday UX CLI (`ask`, `estimate`, `connect`, `init-team`, `checkpoints`) ---
    @app.command("ask")
    def ask_copilot_cmd(ctx: typer.Context, query: str):
        """Ask the air-gapped Korean/English GPU Cloud Copilot."""
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/copilot/query", json={"query": query}))

    @app.command("estimate")
    def estimate_plan_cmd(
        ctx: typer.Context,
        sku: Annotated[str, typer.Option("--sku")] = "NVIDIA-H100-80GB",
        gpus: Annotated[int, typer.Option("--gpus")] = 4,
        hours: Annotated[float, typer.Option("--hours")] = 6.0,
        team_id: Annotated[str | None, typer.Option("--team-id")] = None,
    ):
        """Compare Fastest Now vs Off-Peak (30% off) vs Spot Backfill (40% off) plans."""
        body: dict[str, Any] = {"gpu_sku": sku, "gpus": gpus, "duration_hours": hours}
        if team_id:
            body["team_id"] = team_id
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/advisor/submit-plan", json=body))

    @app.command("connect")
    def connect_ws_cmd(
        ctx: typer.Context,
        workspace_id: str,
        ide: Annotated[str, typer.Option("--ide")] = "vscode",
        port: Annotated[int, typer.Option("--port")] = 8888,
    ):
        """Generate Zero-SSH VS Code/Cursor/Jupyter connection profile for a workspace."""
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    f"/api/v1/workspaces/{workspace_id}/connect-profile",
                    json={"ide": ide, "local_port": port},
                )
            )

    @app.command("init-team")
    def init_team_cmd(
        ctx: typer.Context,
        name: Annotated[str, typer.Option("--name")],
        role: Annotated[str, typer.Option("--role")] = "researcher",
        budget: Annotated[int, typer.Option("--budget")] = 500_000,
        volume_gib: Annotated[int, typer.Option("--volume-gib")] = 200,
    ):
        """1-Click bootstrap a team (Org/Team + IAM + Budget Cap + Volume + API Key + Welcome Kit)."""
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/onboarding/bootstrap-team",
                    json={
                        "team_name": name,
                        "preset_role": role,
                        "monthly_budget_microcredits": budget,
                        "volume_size_gib": volume_gib,
                    },
                )
            )

    @ckpts_app.command("list")
    def ckpts_list(
        ctx: typer.Context,
        workload_name: Annotated[str | None, typer.Option("--workload")] = None,
    ):
        params = {"workload_name": workload_name} if workload_name else None
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/checkpoints/catalog", params=params))

    @ckpts_app.command("prune")
    def ckpts_prune(
        ctx: typer.Context,
        workload_name: Annotated[str, typer.Option("--workload")],
        keep_last: Annotated[int, typer.Option("--keep-last")] = 2,
        keep_best: Annotated[int, typer.Option("--keep-best")] = 1,
        dry_run: Annotated[bool, typer.Option("--dry-run/--execute")] = True,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/checkpoints/catalog/prune",
                    json={
                        "workload_name": workload_name,
                        "keep_last": keep_last,
                        "keep_best": keep_best,
                        "dry_run": dry_run,
                    },
                )
            )

    # --- v3.7.0 Freedom & Versatility CLI (`apps`, `automations`, `invoices`) ---
    @apps_app.command("deploy")
    def apps_deploy(
        ctx: typer.Context,
        name: Annotated[str, typer.Option("--name")],
        framework: Annotated[str, typer.Option("--framework")] = "gradio",
        gpus: Annotated[int, typer.Option("--gpus")] = 1,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/apps",
                    json={"name": name, "framework": framework, "gpu_count": gpus},
                )
            )

    @apps_app.command("list")
    def apps_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/apps"))

    @auto_app.command("list")
    def auto_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/automations/rules"))

    @inv_app.command("list")
    def inv_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/billing/invoices"))

    # --- v4.0.0 Intelligent Auto-GPU Allocator & Real Execution Engine CLI ---
    @app.command(
        "allocate",
        help="Match or atomically allocate the best live cluster GPU(s) for a workload.",
    )
    def cli_smart_allocate(
        ctx: typer.Context,
        workload_type: Annotated[str, typer.Option("--workload-type")] = "inference",
        params_b: Annotated[float | None, typer.Option("--params-b")] = None,
        vram: Annotated[float | None, typer.Option("--vram")] = None,
        tflops: Annotated[float | None, typer.Option("--tflops")] = None,
        gpus: Annotated[int | None, typer.Option("--gpus")] = None,
        precision: Annotated[str, typer.Option("--precision")] = "bf16",
        objective: Annotated[str, typer.Option("--objective")] = "balanced",
        name: Annotated[str, typer.Option("--name")] = "cli-smart-gpu-job",
        dry_run: Annotated[bool, typer.Option("--dry-run/--claim")] = True,
    ):
        body: dict[str, Any] = {
            "workload_type": workload_type,
            "precision": precision,
            "objective": objective,
            "workload_name": name,
        }
        if params_b is not None:
            body["model_params_b"] = params_b
        if vram is not None:
            body["required_vram_gib"] = vram
        if tflops is not None:
            body["required_tflops"] = tflops
        if gpus is not None:
            body["gpus"] = gpus
        path = "/api/v1/allocator/match" if dry_run else "/api/v1/allocator/allocate"
        with connection(ctx) as client:
            emit(client.request("POST", path, json=body))

    @exec_app.command("journal")
    def exec_journal(ctx: typer.Context, limit: Annotated[int, typer.Option("--limit")] = 20):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/execution/k8s/journal", params={"limit": limit}))

    @exec_app.command("upstreams")
    def exec_upstreams(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/execution/upstreams"))

    @exec_app.command("probe")
    def exec_probe(
        ctx: typer.Context, channel: Annotated[str | None, typer.Option("--channel")] = None
    ):
        body = {"channel": channel} if channel else {}
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/execution/upstreams/probe", json=body))

    @storage_app.command("stats")
    def storage_stats(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/ops/storage/stats"))

    @storage_app.command("gc")
    def storage_gc(
        ctx: typer.Context,
        retention_days: Annotated[int, typer.Option("--retention-days")] = 30,
        dry_run: Annotated[bool, typer.Option("--dry-run/--execute")] = True,
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/ops/storage/gc",
                    json={"retention_days": retention_days, "dry_run": dry_run},
                )
            )

    @users_app.command("list")
    def users_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/users"))

    @users_app.command("create")
    def users_create(
        ctx: typer.Context,
        username: Annotated[str, typer.Option("--username")],
        password: Annotated[str, typer.Option("--password")],
        role: Annotated[str, typer.Option("--role")] = "Researcher",
        email: Annotated[str, typer.Option("--email")] = "",
        team_id: Annotated[str, typer.Option("--team")] = "default",
    ):
        with connection(ctx) as client:
            emit(
                client.request(
                    "POST",
                    "/api/v1/users",
                    json={
                        "username": username,
                        "password": password,
                        "role": role,
                        "email": email,
                        "team_id": team_id,
                    },
                )
            )

    # --- v4.8.0 Multi-Cluster Kubeconfig Registry & Remote HTTP MCP Config CLI ---
    @clusters_app.command(
        "list", help="List all registered Kubernetes clusters (in-cluster + kubeconfig)."
    )
    def clusters_list(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/api/v1/clusters"))

    @clusters_app.command(
        "test", help="Test a kubeconfig file against its Kubernetes API without saving."
    )
    def clusters_test(
        ctx: typer.Context,
        kubeconfig: Annotated[
            str, typer.Option("--kubeconfig", help="Path to kubeconfig YAML/JSON file")
        ],
        context: Annotated[
            str | None, typer.Option("--context", help="Optional kubeconfig context name")
        ] = None,
    ):
        raw = Path(kubeconfig).expanduser().read_text(encoding="utf-8")
        payload: dict[str, Any] = {"kubeconfig": raw}
        if context:
            payload["context"] = context
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/clusters/test", json=payload))

    @clusters_app.command(
        "add",
        help="Register a Kubernetes cluster by uploading a kubeconfig file (encrypted at rest).",
    )
    def clusters_add(
        ctx: typer.Context,
        kubeconfig: Annotated[
            str, typer.Option("--kubeconfig", help="Path to kubeconfig YAML/JSON file")
        ],
        name: Annotated[
            str | None, typer.Option("--name", help="Display name for this cluster")
        ] = None,
        context: Annotated[
            str | None, typer.Option("--context", help="Optional kubeconfig context name")
        ] = None,
        description: Annotated[
            str, typer.Option("--description", help="Cluster notes/location")
        ] = "",
        set_default: Annotated[
            bool, typer.Option("--default/--no-default", help="Set as default cluster")
        ] = False,
        verify: Annotated[
            bool,
            typer.Option("--verify/--no-verify", help="Test live K8s connectivity before saving"),
        ] = True,
    ):
        raw = Path(kubeconfig).expanduser().read_text(encoding="utf-8")
        payload: dict[str, Any] = {
            "kubeconfig": raw,
            "description": description,
            "set_default": set_default,
            "verify_connection": verify,
        }
        if name:
            payload["name"] = name
        if context:
            payload["context"] = context
        with connection(ctx) as client:
            emit(client.request("POST", "/api/v1/clusters", json=payload))

    @clusters_app.command("delete", help="Remove a registered kubeconfig cluster by cluster ID.")
    def clusters_delete(ctx: typer.Context, cluster_id: str):
        with connection(ctx) as client:
            emit(client.request("DELETE", f"/api/v1/clusters/{cluster_id}"))

    @app.command(
        "mcp-config",
        help="Print ready-to-paste Remote HTTP MCP configuration JSON (URL + Bearer key) for Cursor/Antigravity/Claude/Gemini CLI.",
    )
    def mcp_config(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.request("GET", "/mcp/info"))
