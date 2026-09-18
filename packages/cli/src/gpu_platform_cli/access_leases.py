"""Access approval metadata commands; credential issuance is deliberately absent."""

import json
from pathlib import Path
from typing import Annotated

import typer


def register_access_cli(app, connection, emit):
    cluster = typer.Typer(no_args_is_help=True)
    access = typer.Typer(no_args_is_help=True)
    app.add_typer(cluster, name="cluster")
    cluster.add_typer(access, name="access")

    @access.command("request")
    def request(ctx: typer.Context, file: Path, key: Annotated[str, typer.Option()]):
        with connection(ctx) as client:
            emit(client.request_access_lease(json.loads(file.read_text()), key))

    @access.command("show")
    def show(ctx: typer.Context, lease_id: str):
        with connection(ctx) as client:
            emit(client.access_lease(lease_id))

    @access.command("list")
    def page(ctx: typer.Context, project: str, after_position: int = 0, limit: int = 50):
        with connection(ctx) as client:
            emit(client.access_leases(project, after_position, limit))

    @access.command("events")
    def events(ctx: typer.Context, lease_id: str, after_revision: int = 0, limit: int = 50):
        with connection(ctx) as client:
            emit(client.access_lease_events(lease_id, after_revision, limit))

    def register_decision(action):
        @access.command(action)
        def change(
            ctx: typer.Context,
            lease_id: str,
            revision: Annotated[int, typer.Option()],
            reason: Annotated[str, typer.Option()],
            key: Annotated[str, typer.Option()],
        ):
            with connection(ctx) as client:
                emit(
                    client.change_access_lease(lease_id, action, {"reason": reason}, revision, key)
                )

    for action in ("approve", "deny", "revoke"):
        register_decision(action)

    @access.command("renew")
    def renew(
        ctx: typer.Context,
        lease_id: str,
        revision: Annotated[int, typer.Option()],
        ttl_seconds: Annotated[int, typer.Option()],
        reason: Annotated[str, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(
                client.change_access_lease(
                    lease_id, "renew", {"reason": reason, "ttl_seconds": ttl_seconds}, revision, key
                )
            )
