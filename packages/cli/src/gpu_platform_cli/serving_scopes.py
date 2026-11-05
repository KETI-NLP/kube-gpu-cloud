"""Operator commands for durable serving execution scopes."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import read_document


def register_scope_cli(serving, connection, emit):
    @serving.command("scope-plan")
    def plan(
        ctx: typer.Context,
        project_id: str,
        scope_id: str,
        spec: Path,
        key: str = typer.Option(...),
    ):
        """Create a dry plan only; the provisioning worker is a separate process."""
        with connection(ctx) as client:
            emit(client.plan_serving_scope(project_id, scope_id, read_document(spec), key))

    @serving.command("scopes")
    def listing(ctx: typer.Context, project_id: str, after_id: str | None = None, limit: int = 50):
        with connection(ctx) as client:
            emit(client.serving_scopes(project_id, after_id=after_id, limit=limit))

    @serving.command("scope")
    def get(ctx: typer.Context, project_id: str, scope_id: str):
        with connection(ctx) as client:
            emit(client.serving_scope(project_id, scope_id))

    @serving.command("scope-events")
    def events(
        ctx: typer.Context,
        project_id: str,
        scope_id: str,
        after_position: int = 0,
        limit: int = 50,
    ):
        with connection(ctx) as client:
            emit(
                client.serving_scope_events(
                    project_id, scope_id, after_position=after_position, limit=limit
                )
            )

    def action(name):
        def run(
            ctx: typer.Context,
            project_id: str,
            scope_id: str,
            reason: str = typer.Option(...),
            revision: int = typer.Option(...),
            key: str = typer.Option(...),
        ):
            with connection(ctx) as client:
                emit(client.change_serving_scope(project_id, scope_id, name, revision, reason, key))

        return run

    serving.command("scope-apply")(action("apply"))
    serving.command("scope-reconcile")(action("reconcile"))
    serving.command("scope-delete")(action("delete"))

    @serving.command("scope-renew")
    def renew(
        ctx: typer.Context,
        project_id: str,
        scope_id: str,
        spec: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Explicitly reapprove a Ready scope; never extend an old group or grant."""
        with connection(ctx) as client:
            emit(
                client.renew_serving_scope(project_id, scope_id, read_document(spec), revision, key)
            )
