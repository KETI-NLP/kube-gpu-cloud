import json
from pathlib import Path

import typer


def register_recovery_cli(app, connection, emit):
    recovery = typer.Typer(no_args_is_help=True)
    app.add_typer(recovery, name="recovery")

    @recovery.command("issuer-register")
    def register(
        ctx: typer.Context,
        file: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.recovery_change(
                    "recovery/issuers", json.loads(file.read_text()), revision, key
                )
            )

    @recovery.command("issuer-revoke")
    def revoke(
        ctx: typer.Context,
        issuer: str,
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.recovery_change(
                    f"recovery/issuers/{issuer}:revoke", {"reason": reason}, revision, key
                )
            )

    @recovery.command("issuers")
    def issuers(ctx: typer.Context, project: str, limit: int = 50, after: str | None = None):
        with connection(ctx) as client:
            emit(
                client.recovery_list(
                    "recovery/issuers", {"project_id": project, "limit": limit, "after_id": after}
                )
            )

    @recovery.command("challenge")
    def challenge(
        ctx: typer.Context,
        workload: str,
        issuer: str = typer.Option(...),
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.recovery_change(
                    f"workloads/{workload}/recovery",
                    {"issuer_id": issuer, "reason": reason},
                    revision,
                    key,
                )
            )

    @recovery.command("show")
    def show(ctx: typer.Context, challenge: str):
        with connection(ctx) as client:
            emit(client.recovery_show(challenge))

    @recovery.command("list")
    def listing(ctx: typer.Context, workload: str, limit: int = 50, after: str | None = None):
        with connection(ctx) as client:
            emit(
                client.recovery_list(
                    f"workloads/{workload}/recovery", {"limit": limit, "after_id": after}
                )
            )

    @recovery.command("evidence")
    def evidence(
        ctx: typer.Context,
        challenge: str,
        file: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.recovery_change(
                    f"recovery/{challenge}/evidence", json.loads(file.read_text()), revision, key
                )
            )

    @recovery.command("decide")
    def decide(
        ctx: typer.Context,
        challenge: str,
        decision: str = typer.Option(...),
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.recovery_change(
                    f"recovery/{challenge}:decide",
                    {"decision": decision, "reason": reason},
                    revision,
                    key,
                )
            )

    @recovery.command("reconcile")
    def reconcile(ctx: typer.Context, project: str):
        with connection(ctx) as client:
            emit(client.accounting_reconciliation(project))
