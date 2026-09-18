import json
from pathlib import Path

import typer
from gpu_platform_client.observations import ObservationClient

from gpu_platform_cli.observation_review import register_observation_review_cli


def register_observation_cli(app, connection, emit):
    group = typer.Typer(help="Observation retention; never authorizes GPU execution or billing.")
    sessions = typer.Typer()
    sources = typer.Typer()
    group.add_typer(sessions, name="session")
    group.add_typer(sources, name="source")
    app.add_typer(group, name="observation")
    register_observation_review_cli(group, sessions, sources, connection, emit)

    @sessions.command("show")
    def show(ctx: typer.Context, session_id: str):
        with connection(ctx) as client:
            emit(ObservationClient(client).get_session(session_id))

    @sessions.command("receipt")
    def receipt(ctx: typer.Context, session_id: str, sequence: int):
        with connection(ctx) as client:
            emit(ObservationClient(client).get_receipt(session_id, sequence))

    @sources.command("register")
    def register(
        ctx: typer.Context,
        file: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(ObservationClient(client).register(json.loads(file.read_text()), revision, key))

    @sources.command("revoke")
    def revoke(
        ctx: typer.Context,
        source_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(ObservationClient(client).revoke(source_id, revision, reason, key))
