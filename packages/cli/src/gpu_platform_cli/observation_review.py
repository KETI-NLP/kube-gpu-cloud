import json
from pathlib import Path

import typer
from gpu_platform_client.observations import ObservationClient


def register_observation_review_cli(group, sessions, sources, connection, emit):
    archives = typer.Typer(help="Verified archive and guarded removal of hot DB bytes.")
    group.add_typer(archives, name="archive")

    @archives.command("plan")
    def archive_plan(ctx: typer.Context, session_id: str, sequence: int):
        with connection(ctx) as c:
            emit(ObservationClient(c).archive_plan(session_id, sequence))

    @archives.command("show")
    def archive_show(ctx: typer.Context, session_id: str, sequence: int):
        with connection(ctx) as c:
            emit(ObservationClient(c).archive_status(session_id, sequence))

    @archives.command("change")
    def archive_change(
        ctx: typer.Context,
        session_id: str,
        sequence: int,
        action: str,
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
        policy_revision: int | None = typer.Option(None),
    ):
        with connection(ctx) as c:
            emit(
                ObservationClient(c).archive_change(
                    session_id, sequence, action, reason, key, policy_revision
                )
            )

    bindings = typer.Typer(help="Approved runtime observation context.")
    group.add_typer(bindings, name="binding")

    @sessions.command("decision")
    def decision(ctx: typer.Context, session_id: str):
        with connection(ctx) as c:
            emit(ObservationClient(c).decision(session_id))

    @sessions.command("export")
    def export(ctx: typer.Context, session_id: str, sequence: int):
        with connection(ctx) as c:
            emit(ObservationClient(c).raw(session_id, sequence))

    @sources.command("retention-plan")
    def plan(ctx: typer.Context, source_id: str):
        with connection(ctx) as c:
            emit(ObservationClient(c).retention_plan(source_id))

    @sources.command("policy")
    def policy(
        ctx: typer.Context,
        source_id: str,
        file: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as c:
            emit(
                ObservationClient(c).policy(source_id, json.loads(file.read_text()), revision, key)
            )

    @sources.command("retain")
    def retain(
        ctx: typer.Context,
        source_id: str,
        file: Path,
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as c:
            emit(ObservationClient(c).retain(source_id, json.loads(file.read_text()), reason, key))

    @sources.command("retained")
    def retained(ctx: typer.Context, source_id: str, evidence_id: str):
        with connection(ctx) as c:
            emit(ObservationClient(c).retained(source_id, evidence_id))

    @bindings.command("create")
    def create(ctx: typer.Context, source_id: str, file: Path, key: str = typer.Option(...)):
        with connection(ctx) as c:
            emit(ObservationClient(c).bind(source_id, json.loads(file.read_text()), key))

    @bindings.command("revoke")
    def revoke(
        ctx: typer.Context,
        source_id: str,
        binding_id: str,
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as c:
            emit(ObservationClient(c).revoke_binding(source_id, binding_id, reason, key))

    @bindings.command("list")
    def page(
        ctx: typer.Context,
        session_id: str,
        after: str = "00000000-0000-0000-0000-000000000000",
        limit: int = 50,
    ):
        with connection(ctx) as c:
            emit(ObservationClient(c).bindings(session_id, after=after, limit=limit))

    @bindings.command("events")
    def events(
        ctx: typer.Context, source_id: str, binding_id: str, after: int = 0, limit: int = 50
    ):
        with connection(ctx) as c:
            emit(ObservationClient(c).events(source_id, binding_id, after=after, limit=limit))
