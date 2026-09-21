"""Operator-managed reusable engine profiles."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import read_document


def register_engine_profile_cli(serving, connection, emit):
    @serving.command("engine-profiles")
    def listing(ctx: typer.Context, project_id: str, after_id: str | None = None, limit: int = 50):
        with connection(ctx) as client:
            emit(client.serving_engine_profiles(project_id, after_id=after_id, limit=limit))

    @serving.command("engine-profile")
    def get(ctx: typer.Context, project_id: str, profile_id: str):
        with connection(ctx) as client:
            emit(client.serving_engine_profile(project_id, profile_id))

    @serving.command("engine-profile-history")
    def history(
        ctx: typer.Context,
        project_id: str,
        profile_id: str,
        after_generation: int = 0,
        limit: int = 50,
    ):
        with connection(ctx) as client:
            emit(
                client.serving_engine_profile_history(
                    project_id, profile_id, after_generation=after_generation, limit=limit
                )
            )

    @serving.command("engine-profile-publish")
    def publish(
        ctx: typer.Context,
        project_id: str,
        profile_id: str,
        spec: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Publish {profile, reason}; publication does not invoke or bind a backend."""
        with connection(ctx) as client:
            emit(
                client.publish_serving_engine_profile(
                    project_id, profile_id, read_document(spec), revision, key
                )
            )

    @serving.command("engine-profile-revoke")
    def revoke(
        ctx: typer.Context,
        project_id: str,
        profile_id: str,
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.revoke_serving_engine_profile(project_id, profile_id, revision, key, reason)
            )
