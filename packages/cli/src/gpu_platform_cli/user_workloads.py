"""Server-backed user submissions, distinct from legacy trial workload commands."""

from pathlib import Path
from typing import Annotated

import typer
from gpu_platform_client.workload_plans import read_document


def register_user_workloads(app, connection, emit):
    group = typer.Typer(no_args_is_help=True)
    app.add_typer(group, name="user-workload")

    @group.command("submit")
    def submit(ctx: typer.Context, file: Path, key: Annotated[str, typer.Option()]):
        with connection(ctx) as client:
            emit(client.submit_user_workload(read_document(file), key))

    @group.command("status")
    def status(ctx: typer.Context, identity: str):
        with connection(ctx) as client:
            emit(client.user_workload(identity))

    @group.command("checkpoints")
    def checkpoints(ctx: typer.Context, identity: str):
        with connection(ctx) as client:
            emit(client.user_checkpoints(identity))

    @group.command("restore")
    def restore(
        ctx: typer.Context,
        identity: str,
        revision: Annotated[int, typer.Option()],
        reason: Annotated[str, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(client.restore_user_workload(identity, revision, reason, key))

    @group.command("progress")
    def progress(ctx: typer.Context, identity: str):
        with connection(ctx) as client:
            emit(client.user_workload_progress(identity))

    @group.command("spec")
    def spec(ctx: typer.Context, identity: str):
        """Explicitly retrieve raw argv/environment; owner or project manager only."""
        with connection(ctx) as client:
            emit(client.user_workload_spec(identity))

    @group.command("list")
    def page(ctx: typer.Context, project: str, after_position: int = 0, limit: int = 50):
        with connection(ctx) as client:
            emit(client.user_workloads(project, after_position, limit))

    @group.command("preflight")
    def preflight(ctx: typer.Context, identity: str):
        with connection(ctx) as client:
            emit(client.preflight_user_workload(identity))

    @group.command("start")
    def start(
        ctx: typer.Context,
        identity: str,
        revision: Annotated[int, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        """Execute a bounded CPU or two-node torchrun program using its registered route."""
        with connection(ctx) as client:
            emit(client.start_user_workload(identity, revision, key))

    @group.command("reserve")
    def reserve(
        ctx: typer.Context,
        identity: str,
        revision: Annotated[int, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        """Reserve quota/Credit for 30 seconds. Execution remains disabled."""
        with connection(ctx) as client:
            emit(client.reserve_user_workload(identity, revision, key))

    @group.command("cancel")
    def cancel(
        ctx: typer.Context,
        identity: str,
        revision: Annotated[int, typer.Option()],
        reason: Annotated[str, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(client.cancel_user_workload(identity, revision, reason, key))

    @group.command("policy")
    def policy(ctx: typer.Context, project: str, pool: str):
        with connection(ctx) as client:
            emit(client.user_workload_policy(project, pool))

    @group.command("publish-policy")
    def publish(
        ctx: typer.Context,
        file: Path,
        revision: Annotated[int, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(client.publish_user_workload_policy(read_document(file), revision, key))
