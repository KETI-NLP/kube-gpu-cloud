"""Official bounded source/probe workflow, no local hardware effect in CLI."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import read_document


def register_pre_native_cli(serving, connection, emit):
    @serving.command("incident-pre-native-probe")
    def read(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_incident_pre_native(deployment_id))

    @serving.command("incident-pre-native-delegate-source")
    def delegate(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.delegate_user_serving_incident_pre_native_source(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-pre-native-retain")
    def retain(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.retain_user_serving_incident_pre_native(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-pre-native-review")
    def review(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.review_user_serving_incident_pre_native(
                    deployment_id, read_document(evidence), revision, key
                )
            )
