"""Official central maintenance workflow; no hardware operation in the CLI."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import read_document


def register_maintenance_cli(serving, connection, emit):
    @serving.command("incident-maintenance")
    def read(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_incident_maintenance(deployment_id))

    @serving.command("incident-maintenance-prepare")
    def prepare(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Pin signed pre-maintenance checkpoints and the reviewed impact digest."""
        with connection(ctx) as client:
            emit(
                client.prepare_user_serving_incident_maintenance(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-maintenance-observe")
    def observe(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Retain complete original-prefix journals after a kernel transition."""
        with connection(ctx) as client:
            emit(
                client.observe_user_serving_incident_maintenance(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-maintenance-review")
    def review(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Independent current review of transitions, not GPU reacceptance."""
        with connection(ctx) as client:
            emit(
                client.review_user_serving_incident_maintenance(
                    deployment_id, read_document(evidence), revision, key
                )
            )
