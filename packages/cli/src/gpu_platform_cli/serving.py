"""Inference plans, persistent drafts, and read-only quota/Credit preflight."""

import json
from pathlib import Path

import typer

from gpu_platform_cli.serving_backends import register_backend_cli
from gpu_platform_cli.serving_engine_profiles import register_engine_profile_cli
from gpu_platform_cli.serving_incident_maintenance import register_maintenance_cli
from gpu_platform_cli.serving_metering import register_metering_cli
from gpu_platform_cli.serving_placements import register_placement_cli
from gpu_platform_cli.serving_scopes import register_scope_cli


def register_serving_cli(app, connection, emit):
    serving = typer.Typer(no_args_is_help=True)
    app.add_typer(serving, name="serving")
    register_metering_cli(serving, connection, emit)
    register_backend_cli(serving, connection, emit)
    register_placement_cli(serving, connection, emit)
    register_engine_profile_cli(serving, connection, emit)
    register_scope_cli(serving, connection, emit)
    register_maintenance_cli(serving, connection, emit)

    @serving.command("observation-link-create")
    def observation_link_create(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Pin one retained runtime projection to an admitted user-LWS rank."""
        from gpu_platform_client.workload_plans import read_document

        with connection(ctx) as client:
            emit(
                client.create_serving_observation_link(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("observation-link-list")
    def observation_link_list(
        ctx: typer.Context,
        deployment_id: str,
        after: str | None = None,
        limit: int = 50,
    ):
        with connection(ctx) as client:
            emit(client.serving_observation_links(deployment_id, after=after, limit=limit))

    @serving.command("observation-link-evidence")
    def observation_link_evidence(ctx: typer.Context, deployment_id: str, link_id: str):
        """Export the sanitised signed projection and its central receipt."""
        with connection(ctx) as client:
            emit(client.serving_observation_evidence(deployment_id, link_id))

    @serving.command("observation-assessment")
    def observation_assessment(ctx: typer.Context, deployment_id: str):
        """Show why retained runtime observations are not settlement authority."""
        with connection(ctx) as client:
            emit(client.serving_observation_assessment(deployment_id))

    @serving.command("observation-link-revoke")
    def observation_link_revoke(
        ctx: typer.Context,
        deployment_id: str,
        link_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(
                client.revoke_serving_observation_link(
                    deployment_id, link_id, revision, reason, key
                )
            )

    @serving.command("drain")
    def drain(
        ctx: typer.Context,
        deployment_id: str,
        grace_seconds: int = typer.Option(...),
        reason: str = typer.Option(...),
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Block new calls and wait at most 30 seconds for already issued requests."""
        with connection(ctx) as client:
            emit(client.drain_user_serving(deployment_id, grace_seconds, reason, revision, key))

    @serving.command("drain-status")
    def drain_status(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_drain(deployment_id))

    @serving.command("complete")
    def complete(ctx: typer.Context, deployment_id: str, spec: Path, key: str = typer.Option(...)):
        """Submit a bounded completion; reusing the same key never sends inference twice."""
        with connection(ctx) as client:
            emit(client.complete_serving(deployment_id, json.loads(spec.read_text()), key))

    @serving.command("invocation")
    def invocation(ctx: typer.Context, deployment_id: str, invocation_id: str):
        with connection(ctx) as client:
            emit(client.serving_invocation(deployment_id, invocation_id))

    @serving.command("invocation-disposition")
    def invocation_disposition(ctx: typer.Context, deployment_id: str, invocation_id: str):
        with connection(ctx) as client:
            emit(client.serving_invocation_disposition(deployment_id, invocation_id))

    @serving.command("invocation-recovery")
    def invocation_recovery(ctx: typer.Context, deployment_id: str, invocation_id: str):
        with connection(ctx) as client:
            emit(client.serving_invocation_recovery(deployment_id, invocation_id))

    @serving.command("recover-invocation")
    def recover_invocation(
        ctx: typer.Context,
        deployment_id: str,
        invocation_id: str,
        evidence: Path,
        key: str = typer.Option(...),
    ):
        """Accept independent signed request termination evidence; does not cancel an engine."""
        try:
            with evidence.open("rb") as stream:
                raw = stream.read(16385)
            if len(raw) > 16384:
                raise ValueError("too large")
            value = json.loads(raw)
        except (OSError, ValueError):
            raise typer.BadParameter(
                "A valid termination evidence file up to 16 KiB is required"
            ) from None
        with connection(ctx) as client:
            emit(client.recover_serving_invocation(deployment_id, invocation_id, value, key))

    @serving.command("withdraw-invocation")
    def withdraw_invocation(ctx: typer.Context, deployment_id: str, invocation_id: str):
        """Withdraw output delivery; engine cancellation and resource release remain unproven."""
        with connection(ctx) as client:
            emit(client.withdraw_serving_invocation(deployment_id, invocation_id))

    @serving.command("erase-invocation-output")
    def erase_invocation_output(ctx: typer.Context, deployment_id: str, invocation_id: str):
        """Withdraw and erase the retained DB output, preserving the request and send history."""
        with connection(ctx) as client:
            emit(client.erase_serving_invocation_output(deployment_id, invocation_id))

    @serving.command("validate")
    def validate(ctx: typer.Context, spec: Path):
        with connection(ctx) as client:
            emit(client.validate_serving_plan(json.loads(spec.read_text())))

    @serving.command("create-draft")
    def create(ctx: typer.Context, spec: Path, key: str = typer.Option(...)):
        """Save intent without reserving resources or starting an engine."""
        with connection(ctx) as client:
            emit(client.create_serving_draft(json.loads(spec.read_text()), key))

    @serving.command("create-user-draft")
    def create_user(ctx: typer.Context, spec: Path, key: str = typer.Option(...)):
        """Save a user image/argv LWS intent without starting the engine."""
        from gpu_platform_client.workload_plans import read_document

        with connection(ctx) as client:
            emit(client.create_user_serving_draft(read_document(spec), key))

    @serving.command("user-spec")
    def user_spec(ctx: typer.Context, deployment_id: str):
        """Read private user argv/environment as owner or project manager."""
        with connection(ctx) as client:
            emit(client.user_serving_spec(deployment_id))

    @serving.command("reserve-user")
    def reserve_user(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Hold quota/Credit for 30 seconds; this does not start an LWS engine."""
        with connection(ctx) as client:
            emit(client.reserve_user_serving(deployment_id, revision, key))

    @serving.command("prepare-user")
    def prepare_user(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Operator: resolve an approved placement and prepare without dispatching."""
        with connection(ctx) as client:
            emit(client.prepare_user_serving(deployment_id, profile_id, revision, key))

    @serving.command("user-route")
    def user_route(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_route(deployment_id))

    @serving.command("user-route-register")
    def register_user_route(
        ctx: typer.Context,
        deployment_id: str,
        spec: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        from gpu_platform_client.workload_plans import read_document

        with connection(ctx) as client:
            emit(
                client.register_user_serving_route(
                    deployment_id, read_document(spec), revision, key
                )
            )

    @serving.command("user-route-revoke")
    def revoke_user_route(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.revoke_user_serving_route(deployment_id, revision, key))

    @serving.command("start-user")
    def start_user(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.start_user_serving(deployment_id, revision, key))

    @serving.command("incident")
    def incident(ctx: typer.Context, deployment_id: str):
        """Read the current lost-evidence recovery plan and retained request."""
        with connection(ctx) as client:
            emit(client.user_serving_incident(deployment_id))

    @serving.command("incident-request")
    def request_incident(
        ctx: typer.Context,
        deployment_id: str,
        plan_sha256: str = typer.Option(...),
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Retain incident intent; actual fencing and central review are still required."""
        from gpu_platform_contracts.serving_incidents import POLICY

        with connection(ctx) as client:
            emit(
                client.request_user_serving_incident(
                    deployment_id,
                    dict(plan_sha256=plan_sha256, policy=POLICY, reason=reason),
                    revision,
                    key,
                )
            )

    @serving.command("incident-custody")
    def incident_custody(ctx: typer.Context, deployment_id: str):
        """Read historical custody references, never a current fence or release permit."""
        with connection(ctx) as client:
            emit(client.user_serving_incident_custody(deployment_id))

    @serving.command("incident-custody-retain")
    def retain_incident_custody(
        ctx: typer.Context,
        deployment_id: str,
        evidence: Path,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Retain exact forensic references; raw artifacts and host verification stay separate."""
        from gpu_platform_client.workload_plans import read_document

        with connection(ctx) as client:
            emit(
                client.retain_user_serving_incident_custody(
                    deployment_id, read_document(evidence), revision, key
                )
            )

    @serving.command("incident-replan")
    def replan_incident(
        ctx: typer.Context,
        deployment_id: str,
        incident_id: str = typer.Option(...),
        previous_request_sha256: str = typer.Option(...),
        plan_sha256: str = typer.Option(...),
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Append an explicit changed-target revision to the same incident."""
        from gpu_platform_contracts.serving_incidents import POLICY

        with connection(ctx) as client:
            emit(
                client.replan_user_serving_incident(
                    deployment_id,
                    dict(
                        incident_id=incident_id,
                        previous_request_sha256=previous_request_sha256,
                        plan_sha256=plan_sha256,
                        policy=POLICY,
                        reason=reason,
                    ),
                    revision,
                    key,
                )
            )

    @serving.command("recover-object")
    def recover_object(
        ctx: typer.Context,
        deployment_id: str,
        command_id: str = typer.Option(...),
        lease_epoch: int = typer.Option(...),
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        """Recover only an original cancelled Unknown object's UID for cleanup, not refund."""
        with connection(ctx) as client:
            emit(
                client.recover_user_serving_object(
                    deployment_id,
                    dict(command_id=command_id, lease_epoch=lease_epoch, reason=reason),
                    revision,
                    key,
                )
            )

    @serving.command("user-backend")
    def user_backend(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_backend(deployment_id))

    @serving.command("user-backend-register")
    def register_user_backend(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.register_user_serving_backend(deployment_id, profile_id, revision, key))

    @serving.command("user-backend-revoke")
    def revoke_user_backend(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.revoke_user_serving_backend(deployment_id, revision, key))

    @serving.command("invoke-user")
    def invoke_user(
        ctx: typer.Context, deployment_id: str, payload: Path, key: str = typer.Option(...)
    ):
        from gpu_platform_client.workload_plans import read_document

        with connection(ctx) as client:
            emit(client.invoke_user_serving(deployment_id, read_document(payload), key))

    @serving.command("user-invocation")
    def user_invocation(ctx: typer.Context, deployment_id: str, invocation_id: str):
        with connection(ctx) as client:
            emit(client.user_serving_invocation(deployment_id, invocation_id))

    @serving.command("get")
    def get(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.serving_deployment(deployment_id))

    @serving.command("list")
    def page(ctx: typer.Context, project: str, limit: int = 50, after_position: int = 0):
        with connection(ctx) as client:
            emit(client.serving_deployments(project, limit, after_position))

    @serving.command("preflight")
    def preflight(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.preflight_serving(deployment_id))

    @serving.command("group")
    def group(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.serving_group(deployment_id))

    @serving.command("group-events")
    def group_events(
        ctx: typer.Context, deployment_id: str, limit: int = 50, after_position: int = 0
    ):
        with connection(ctx) as client:
            emit(client.serving_group_events(deployment_id, limit, after_position))

    @serving.command("stop")
    def stop(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.stop_serving(deployment_id, revision, reason, key))
