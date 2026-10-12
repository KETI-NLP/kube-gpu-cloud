"""Operator-owned placement approvals, never cluster credentials."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import read_document


def register_placement_cli(serving, connection, emit):
    @serving.command("placements")
    def listing(
        ctx: typer.Context, deployment_id: str, after_id: str | None = None, limit: int = 50
    ):
        with connection(ctx) as client:
            emit(client.user_serving_placements(deployment_id, after_id=after_id, limit=limit))

    @serving.command("placement")
    def get(ctx: typer.Context, deployment_id: str, profile_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_placement(deployment_id, profile_id))

    @serving.command("placement-history")
    def history(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        after_generation: int = 0,
        limit: int = 50,
    ):
        with connection(ctx) as client:
            emit(
                client.user_serving_placement_history(
                    deployment_id, profile_id, after_generation=after_generation, limit=limit
                )
            )

    @serving.command("placement-check")
    def check(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        revision: int = typer.Option(...),
        generation: int = typer.Option(...),
    ):
        """GET current dependencies before reserve; no execution/admission receipt."""
        with connection(ctx) as client:
            emit(
                client.check_user_serving_placement(deployment_id, profile_id, revision, generation)
            )

    @serving.command("placement-publish")
    def publish(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        spec: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Publish {profile, reason}; --revision is registry generation (initially 0).

        profile.revision targets Reserved: current Draft revision + 1, or current
        Reserved revision. placement-check --revision is current deployment revision.
        """
        with connection(ctx) as client:
            emit(
                client.publish_user_serving_placement(
                    deployment_id, profile_id, read_document(spec), revision, key
                )
            )

    @serving.command("placement-revoke")
    def revoke(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.revoke_user_serving_placement(
                    deployment_id, profile_id, revision, key, reason
                )
            )
