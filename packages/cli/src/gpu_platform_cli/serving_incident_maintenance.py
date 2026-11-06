"""Official central maintenance workflow; no hardware operation in the CLI."""

from pathlib import Path

import typer
from gpu_platform_client.workload_plans import read_document

from gpu_platform_cli.serving_incident_pre_native import register_pre_native_cli


def register_maintenance_cli(serving, connection, emit):
    register_pre_native_cli(serving, connection, emit)

    @serving.command("incident-resolution")
    def resolution(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_incident_resolution(deployment_id))

    @serving.command("incident-resolve")
    def resolve(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Independent operator-borne disposition; never a measured settlement."""
        with connection(ctx) as client:
            emit(
                client.resolve_user_serving_incident(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-driver-probe")
    def driver_read(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_incident_driver(deployment_id))

    @serving.command("incident-driver-delegate-source")
    def driver_delegate_source(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Delegate own-node input reads, never send an administrator bearer to the node."""
        with connection(ctx) as client:
            emit(
                client.delegate_user_serving_incident_driver_source(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-driver-retain")
    def driver_retain(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.retain_user_serving_incident_driver(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-driver-review")
    def driver_review(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.review_user_serving_incident_driver(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-reboot")
    def reboot_status(ctx: typer.Context, deployment_id: str, node_uid: str):
        """History only: never exports an execution ticket."""
        with connection(ctx) as client:
            emit(client.user_serving_incident_reboot(deployment_id, node_uid))

    @serving.command("incident-reboot-revoke")
    def reboot_revoke(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.revoke_user_serving_incident_reboot(
                    deployment_id, read_document(evidence), revision, key
                )
            )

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
