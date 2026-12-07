"""Approval, restricted reader sessions, and explicit kubeconfig management."""

import json
from pathlib import Path
from typing import Annotated

import typer

from gpu_platform_cli.cluster_bootstrap import register_cluster_bootstrap_cli
from gpu_platform_cli.cluster_config import register_kubeconfig_cli


def register_access_cli(app, connection, emit):
    cluster = typer.Typer(no_args_is_help=True)
    access = typer.Typer(no_args_is_help=True)
    app.add_typer(cluster, name="cluster")
    cluster.add_typer(access, name="access")
    register_kubeconfig_cli(access, connection, emit)
    register_cluster_bootstrap_cli(cluster, emit)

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

    @access.command("issuer-show")
    def issuer_show(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.access_issuer())

    @access.command("issuer-activate")
    def issuer_activate(
        ctx: typer.Context,
        revision: Annotated[int, typer.Option()],
        reason: Annotated[str, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(client.activate_access_issuer(revision, reason, key))

    @access.command("probe")
    def probe(ctx: typer.Context, lease_id: str):
        with connection(ctx) as client:
            emit(client.probe_access_lease(lease_id))

    @access.command("objects")
    def objects(ctx: typer.Context, lease_id: str, attempt_id: str):
        with connection(ctx) as client:
            emit(client.access_objects(lease_id, attempt_id))

    @access.command("provider-show")
    def provider_show(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.reader_provider())

    def register_provider(action):
        @access.command("provider-" + action)
        def provider_change(
            ctx: typer.Context,
            revision: Annotated[int, typer.Option()],
            reason: Annotated[str, typer.Option()],
            key: Annotated[str, typer.Option()],
        ):
            with connection(ctx) as client:
                emit(client.change_reader_provider(action, revision, reason, key))

    for action in ("verify", "activate", "revoke"):
        register_provider(action)

    @access.command("cluster-issuer-show")
    def cluster_issuer_show(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.cluster_issuer())

    @access.command("cluster-issuer-activate")
    def cluster_issuer_activate(
        ctx: typer.Context,
        revision: Annotated[int, typer.Option()],
        reason: Annotated[str, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(client.activate_cluster_issuer(revision, reason, key))

    @access.command("session-show")
    def session_show(ctx: typer.Context, lease_id: str):
        with connection(ctx) as client:
            emit(client.cluster_session(lease_id))

    @access.command("session-provision")
    def session_provision(
        ctx: typer.Context,
        lease_id: str,
        revision: Annotated[int, typer.Option()],
        lease_revision: Annotated[int, typer.Option()],
        reason: Annotated[str, typer.Option()],
        key: Annotated[str, typer.Option()],
    ):
        with connection(ctx) as client:
            emit(client.provision_cluster_session(lease_id, revision, lease_revision, reason, key))

    @access.command("read")
    def cluster_read(ctx: typer.Context, lease_id: str, attempt_id: str, resource: str):
        with connection(ctx) as client:
            emit(client.read_cluster_objects(lease_id, attempt_id, resource))

    @access.command("follow")
    def cluster_follow(
        ctx: typer.Context,
        lease_id: str,
        attempt_id: str,
        resource: str,
        seconds: Annotated[int, typer.Option(min=1, max=30)] = 30,
    ):
        ctx.obj["private_credential"] = True
        with connection(ctx) as client:
            for value in client.follow_cluster_objects(lease_id, attempt_id, resource, seconds):
                typer.echo(json.dumps(value, ensure_ascii=False, separators=(",", ":")))

    @access.command("logs")
    def logs(
        ctx: typer.Context,
        lease_id: str,
        attempt_id: str,
        pod_uid: str,
        follow: Annotated[bool, typer.Option()] = False,
        tail: Annotated[int, typer.Option(min=1, max=1000)] = 100,
        seconds: Annotated[int, typer.Option(min=1, max=30)] = 30,
    ):
        ctx.obj["private_credential"] = True
        with connection(ctx) as client:
            for value in client.pod_logs(lease_id, attempt_id, pod_uid, follow, tail, seconds):
                typer.echo(json.dumps(value, ensure_ascii=True, separators=(",", ":")))

    @access.command("log-provider-show")
    def log_provider_show(ctx: typer.Context):
        with connection(ctx) as client:
            emit(client.log_provider())

    def register_log_provider(action):
        @access.command("log-provider-" + action)
        def change_log_provider(
            ctx: typer.Context,
            revision: Annotated[int, typer.Option()],
            reason: Annotated[str, typer.Option()],
            key: Annotated[str, typer.Option()],
        ):
            with connection(ctx) as client:
                emit(client.change_log_provider(action, revision, reason, key))

    for action in ("verify", "activate", "revoke"):
        register_log_provider(action)
