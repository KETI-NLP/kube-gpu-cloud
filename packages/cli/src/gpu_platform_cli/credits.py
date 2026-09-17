import json
from pathlib import Path

import typer


def register_credit_cli(app, connection, emit):
    credit = typer.Typer(no_args_is_help=True)
    rates = typer.Typer(no_args_is_help=True)
    budget = typer.Typer(no_args_is_help=True)
    app.add_typer(credit, name="credit")
    credit.add_typer(rates, name="rates")
    credit.add_typer(budget, name="budget")

    @rates.command("show")
    def rate_show(ctx: typer.Context, project: str, kind: str = "training"):
        with connection(ctx) as client:
            emit(client.credit_rates(project, kind))

    @rates.command("publish")
    def rate_publish(
        ctx: typer.Context,
        version: str,
        file: Path,
        key: str = typer.Option(...),
        revision: int = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.publish_credit_rates(version, json.loads(file.read_text()), revision, key))

    @rates.command("bind")
    def rate_bind(
        ctx: typer.Context,
        project: str,
        kind: str,
        file: Path,
        key: str = typer.Option(...),
        revision: int = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.set_credit_binding(
                    project, kind, json.loads(file.read_text()), revision, key
                )
            )

    @credit.command("grant")
    def grant(
        ctx: typer.Context,
        project: str,
        amount: str = typer.Option(...),
        source: str = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
        revision: int = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.grant_credit(
                    {
                        "project_id": project,
                        "amount_microcredits": amount,
                        "source": source,
                        "reason": reason,
                    },
                    revision,
                    key,
                )
            )

    @budget.command("show")
    def budget_show(ctx: typer.Context, scope: str, target: str):
        with connection(ctx) as client:
            emit(client.credit_budget(scope, target))

    @budget.command("set")
    def budget_set(
        ctx: typer.Context,
        scope: str,
        target: str,
        limit: str = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
        revision: int = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.set_credit_budget(
                    scope, target, {"limit_microcredits": limit, "reason": reason}, revision, key
                )
            )

    @credit.command("balance")
    def balance(ctx: typer.Context, project: str):
        with connection(ctx) as client:
            emit(client.credit_balance(project))

    @credit.command("quote")
    def quote(ctx: typer.Context, file: Path):
        with connection(ctx) as client:
            emit(client.credit_quote(json.loads(file.read_text())))

    @credit.command("entries")
    def entries(ctx: typer.Context, project: str, limit: int = 50, cursor: str | None = None):
        with connection(ctx) as client:
            emit(client.credit_entries(project, limit, cursor))

    @credit.command("enforcement")
    def enforcement(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.credit_enforcement())

    @credit.command("enable")
    def enable(
        ctx: typer.Context,
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.enable_credit_enforcement(reason, revision, key))

    corrections = typer.Typer(no_args_is_help=True)
    credit.add_typer(corrections, name="correction")

    @corrections.command("request")
    def correction_request(
        ctx: typer.Context,
        file: Path,
        key: str = typer.Option(...),
        revision: int = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.request_credit_correction(json.loads(file.read_text()), revision, key))

    @corrections.command("decide")
    def correction_decide(
        ctx: typer.Context,
        correction: str,
        decision: str = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
        revision: int = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.decide_credit_correction(
                    correction, {"decision": decision, "reason": reason}, revision, key
                )
            )

    @corrections.command("show")
    def correction_show(ctx: typer.Context, correction: str):
        with connection(ctx) as client:
            emit(client.credit_correction(correction))

    @corrections.command("list")
    def correction_list(
        ctx: typer.Context, project: str, limit: int = 50, cursor: str | None = None
    ):
        with connection(ctx) as client:
            emit(client.credit_corrections(project, limit, cursor))

    @credit.command("period")
    def period(ctx: typer.Context, project: str, start: str = typer.Option(...)):
        with connection(ctx) as client:
            emit(client.credit_period(project, start))

    @credit.command("allocations")
    def allocations(
        ctx: typer.Context,
        project: str,
        start: str = typer.Option(...),
        limit: int = 50,
        cursor: str | None = None,
    ):
        with connection(ctx) as client:
            emit(client.credit_allocations(project, start, limit, cursor))
