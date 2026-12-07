"""Operator evidence workflows; private signing keys remain with the independent observers."""

import json
from pathlib import Path
from typing import Annotated

import typer

from gpu_platform_cli.cluster_config import private_token
from gpu_platform_cli.dra_settlement import attest_dra_settlement
from gpu_platform_cli.usage_publisher import publish_once


def publish_usage(client, deployment_id, group_id, lws_uid, source_id, signer_file):
    return publish_once(
        client, deployment_id, group_id, lws_uid, source_id, lambda: private_token(signer_file)
    )


def register_metering_cli(serving, connection, emit):
    @serving.command("usage-publish")
    def publish(
        ctx: typer.Context,
        deployment_id: str,
        group_id: str,
        lws_uid: str,
        source_id: str,
        signer_file: Annotated[Path, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(publish_usage(client, deployment_id, group_id, lws_uid, source_id, signer_file))

    @serving.command("metering")
    def metering(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.serving_metering(deployment_id))

    @serving.command("meter-source-register")
    def register(
        ctx: typer.Context, deployment_id: str, source: Path, key: str = typer.Option(...)
    ):
        with connection(ctx) as client:
            emit(client.serving_meter_source(deployment_id, json.loads(source.read_text()), key))

    @serving.command("meter-source-revoke")
    def revoke(
        ctx: typer.Context,
        deployment_id: str,
        source_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.revoke_serving_meter_source(deployment_id, source_id, revision, reason, key)
            )

    @serving.command("usage-upload")
    def upload(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.upload_serving_usage(
                    deployment_id, json.loads(evidence.read_text()), revision, key
                )
            )

    @serving.command("settlement-open")
    def request(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.request_serving_settlement(deployment_id, revision, reason, key))

    @serving.command("settlement-get")
    def get(ctx: typer.Context, deployment_id: str, request_id: str):
        with connection(ctx) as client:
            emit(client.serving_settlement(deployment_id, request_id))

    @serving.command("settlement-list")
    def page(ctx: typer.Context, deployment_id: str, limit: int = 50, after_id: str | None = None):
        with connection(ctx) as client:
            emit(client.serving_settlements(deployment_id, limit, after_id))

    @serving.command("settlement-evidence")
    def attest(
        ctx: typer.Context,
        deployment_id: str,
        request_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.attest_serving_settlement(
                    deployment_id, request_id, json.loads(evidence.read_text()), revision, key
                )
            )

    @serving.command("settlement-attest-dra")
    def attest_dra(
        ctx: typer.Context,
        deployment_id: str,
        request_id: str,
        source_id: str,
        receipts_file: Annotated[Path, typer.Option()],
        closed_snapshot_file: Annotated[Path, typer.Option()],
        signer_file: Annotated[Path, typer.Option()],
        source_revision: int = typer.Option(...),
        reason: str = typer.Option("Attest verified two-rank DRA GPU return proofs"),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                attest_dra_settlement(
                    client,
                    deployment_id,
                    request_id,
                    source_id,
                    source_revision,
                    json.loads(receipts_file.read_text()),
                    json.loads(closed_snapshot_file.read_text()),
                    lambda: private_token(signer_file),
                    reason=reason,
                    key=key,
                )
            )

    @serving.command("settlement-decide")
    def decide(
        ctx: typer.Context,
        deployment_id: str,
        request_id: str,
        decision: str = typer.Option(...),
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.decide_serving_settlement(
                    deployment_id, request_id, decision, revision, reason, key
                )
            )
