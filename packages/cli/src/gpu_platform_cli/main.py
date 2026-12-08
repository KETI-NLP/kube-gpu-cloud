import hashlib
import json
import ssl
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import httpx
import typer
from gpu_platform_client.client import ApiError, Client
from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context

from gpu_platform_cli.access_leases import register_access_cli
from gpu_platform_cli.auth_login import register_login_cli
from gpu_platform_cli.cluster_config import private_token
from gpu_platform_cli.credentials import CredentialManager, register_auth_cli
from gpu_platform_cli.credits import register_credit_cli
from gpu_platform_cli.ext_commands import register_extension_cli
from gpu_platform_cli.formatting import format_table
from gpu_platform_cli.observations import register_observation_cli
from gpu_platform_cli.recovery import register_recovery_cli
from gpu_platform_cli.serving import register_serving_cli
from gpu_platform_cli.user_workloads import register_user_workloads
from gpu_platform_cli.workload_plans import register_workload_plans

app = typer.Typer(no_args_is_help=True)
workload = typer.Typer(no_args_is_help=True)
operation = typer.Typer(no_args_is_help=True)
app.add_typer(workload, name="workload")
app.add_typer(operation, name="operation")
quota = typer.Typer(no_args_is_help=True)
app.add_typer(quota, name="quota")
investigation = typer.Typer(no_args_is_help=True)
app.add_typer(investigation, name="investigation")


@app.callback()
def options(
    ctx: typer.Context,
    url: Annotated[str, typer.Option(envvar="GPU_PLATFORM_URL")] = "http://127.0.0.1:8000",
    token_file: Annotated[Path, typer.Option(envvar="GPU_PLATFORM_TOKEN_FILE")] = Path(
        ".local/alice.token"
    ),
    output: Annotated[str, typer.Option()] = "json",
    ca_file: Annotated[Path | None, typer.Option()] = None,
    ca_sha256: Annotated[str | None, typer.Option(help="SHA256 of the explicit CA file.")] = None,
    connect_address: Annotated[
        str | None, typer.Option(help="Literal loopback TCP destination; preserves URL Host/SNI.")
    ] = None,
    credential_context: Annotated[
        Path | None, typer.Option(envvar="GPU_PLATFORM_CREDENTIAL_CONTEXT")
    ] = None,
    api_key: Annotated[
        str | None,
        typer.Option(envvar="GPU_PLATFORM_API_KEY", help="Optional scoped API key (gp_sk_...)."),
    ] = None,
):
    if output not in {"json", "table"}:
        raise typer.BadParameter("Only json or table output is supported")
    _OUTPUT_FORMAT[0] = output
    ctx.obj = {
        "url": url,
        "token_file": token_file,
        "output": output,
        "ca_file": ca_file,
        "ca_sha256": ca_sha256,
        "connect_address": connect_address,
        "credential_context": credential_context,
        "api_key": api_key,
    }


@contextmanager
def connection(ctx):
    try:
        ca_file = ctx.obj.get("ca_file")
        ca_sha256 = ctx.obj.get("ca_sha256")
        connect_address = ctx.obj.get("connect_address")
        if (
            (ca_sha256 is not None and ca_file is None)
            or (connect_address is not None and (ca_file is None or ca_sha256 is None))
            or (ca_sha256 is not None and httpx.URL(ctx.obj["url"]).scheme != "https")
        ):
            raise ValueError("PinnedTLSCARequired")
        verify = (
            pinned_context(ca_file, ca_sha256)
            if ca_sha256 is not None
            else ssl.create_default_context(cafile=str(ca_file))
            if ca_file is not None
            else True
        )
        transport = (
            LoopbackTLSTransport(ctx.obj["url"], connect_address, verify)
            if connect_address is not None
            else None
        )
        try:
            if ctx.obj.get("api_key"):
                token = str(ctx.obj["api_key"]).strip()
            elif ctx.obj.get("credential_context") is not None:
                token = CredentialManager(ctx.obj["credential_context"]).access_token()
            else:
                token = (
                    private_token(ctx.obj["token_file"])
                    if ctx.obj.get("private_credential") or connect_address is not None
                    else ctx.obj["token_file"].read_text().strip()
                )
            with Client(ctx.obj["url"], token, verify=verify, transport=transport) as client:
                yield client
        finally:
            if transport is not None:
                transport.close()
    except ApiError as error:
        typer.echo(json.dumps({"error": {"code": error.code, "message": error.message}}), err=True)
        code = (
            3
            if error.status in {401, 403, 404}
            else 4
            if error.status in {409, 412, 428}
            else 2
            if error.status in {400, 413, 422}
            else 5
        )
        raise typer.Exit(code) from None
    except TimeoutError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(6) from None
    except httpx.HTTPError:
        typer.echo(
            "Server/network request failed; reuse your idempotency key after checking status.",
            err=True,
        )
        raise typer.Exit(5) from None
    except (OSError, ValueError):
        typer.echo("Invalid input or unreadable local file.", err=True)
        raise typer.Exit(2) from None


_OUTPUT_FORMAT = ["json"]


def emit(value):
    if _OUTPUT_FORMAT[0] == "table":
        typer.echo(format_table(value))
        return
    typer.echo(json.dumps(value, ensure_ascii=False, indent=2))


@app.command()
def whoami(ctx: typer.Context):
    with connection(ctx) as client:
        emit(client.me())


@investigation.command("list")
def investigation_list(
    ctx: typer.Context, project: str, limit: int = 50, after_id: str | None = None
):
    with connection(ctx) as client:
        emit(client.investigations(project, limit, after_id))


@investigation.command("show")
def investigation_show(ctx: typer.Context, workload_id: str):
    with connection(ctx) as client:
        emit(client.investigation(workload_id))


@investigation.command("open")
def investigation_open(
    ctx: typer.Context,
    workload_id: str,
    reason: Annotated[str, typer.Option()],
    key: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(client.open_investigation(workload_id, reason, key))


@investigation.command("events")
def investigation_events(
    ctx: typer.Context, workload_id: str, limit: int = 50, after_revision: int = 0
):
    with connection(ctx) as client:
        emit(client.investigation_events(workload_id, limit, after_revision))


@investigation.command("review")
def investigation_review(
    ctx: typer.Context,
    workload_id: str,
    kind: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    evidence_ref: str | None = None,
    evidence_sha256: str | None = None,
):
    with connection(ctx) as client:
        emit(
            client.review_investigation(
                workload_id,
                {
                    "kind": kind,
                    "reason": reason,
                    "evidence_ref": evidence_ref,
                    "evidence_sha256": evidence_sha256,
                },
                revision,
                key,
            )
        )


@app.command()
def capabilities(ctx: typer.Context):
    with connection(ctx) as client:
        emit(client.capabilities())


@app.command()
def projects(ctx: typer.Context):
    with connection(ctx) as client:
        emit(client.projects())


@workload.command("submit")
def submit(ctx: typer.Context, file: Path, key: Annotated[str, typer.Option()]):
    with connection(ctx) as client:
        emit(client.submit(json.loads(file.read_text()), key))


@workload.command("status")
def status(ctx: typer.Context, workload_id: str):
    with connection(ctx) as client:
        emit(client.workload(workload_id))


@workload.command("list")
def listing(ctx: typer.Context, project: str, limit: int = 50, cursor: str | None = None):
    with connection(ctx) as client:
        emit(client.workloads(project, limit, cursor))


@workload.command("cancel")
def cancel(
    ctx: typer.Context,
    workload_id: str,
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: str = "user request",
):
    with connection(ctx) as client:
        emit(client.cancel(workload_id, revision, reason, key))


@operation.command("show")
def show_operation(ctx: typer.Context, operation_id: str):
    with connection(ctx) as client:
        emit(client.operation(operation_id))


@operation.command("wait")
def wait_operation(ctx: typer.Context, operation_id: str, timeout: float = 30):
    with connection(ctx) as client:
        result = client.wait(operation_id, timeout)
        emit(result)
        if result["state"] != "Succeeded":
            raise typer.Exit(4)


@app.command()
def usage(ctx: typer.Context, project: str):
    with connection(ctx) as client:
        emit(client.usage(project))


@quota.command("show")
def show_quota(ctx: typer.Context, project: str, pool: str | None = None):
    with connection(ctx) as client:
        emit(client.quotas(project, pool))


@quota.command("set")
def set_quota(
    ctx: typer.Context,
    bucket_id: str,
    project: Annotated[str, typer.Option()],
    gpu: Annotated[int, typer.Option()],
    cpu: Annotated[int, typer.Option()],
    memory: Annotated[int, typer.Option()],
    max_elapsed_ms: Annotated[int, typer.Option()],
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(
            client.update_quota(
                bucket_id,
                revision,
                {
                    "project_id": project,
                    "gpu_cap": gpu,
                    "cpu_cap": cpu,
                    "memory_cap": memory,
                    "max_elapsed_ms": max_elapsed_ms,
                    "reason": reason,
                },
                key,
            )
        )


principal_app = typer.Typer(no_args_is_help=True)
membership_app = typer.Typer(no_args_is_help=True)
audit_app = typer.Typer(no_args_is_help=True)
app.add_typer(principal_app, name="principal")
app.add_typer(membership_app, name="membership")
app.add_typer(audit_app, name="audit")


@principal_app.command("list")
def principal_list(ctx: typer.Context, limit: int = 50, after_id: str | None = None):
    with connection(ctx) as client:
        emit(client.principals(limit, after_id))


@principal_app.command("show")
def principal_show(ctx: typer.Context, principal_id: str):
    with connection(ctx) as client:
        emit(client.principal(principal_id))


@principal_app.command("create")
def principal_create(
    ctx: typer.Context,
    subject: Annotated[str, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
):
    """Register without a credential, external identity or automatic grants."""
    with connection(ctx) as client:
        emit(client.create_principal(dict(subject=subject, reason=reason), key))


@principal_app.command("set")
def principal_set(
    ctx: typer.Context,
    principal_id: str,
    disabled: Annotated[bool, typer.Option("--disabled/--enabled")],
    policy_admin: Annotated[bool, typer.Option("--policy-admin/--no-policy-admin")],
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(
            client.update_principal(
                principal_id,
                revision,
                {
                    "disabled": disabled,
                    "policy_admin": policy_admin,
                    "reason": reason,
                },
                key,
            )
        )


@membership_app.command("list")
def membership_list(ctx: typer.Context, project: str, limit: int = 50, after_id: str | None = None):
    with connection(ctx) as client:
        emit(client.memberships(project, limit, after_id))


@membership_app.command("set")
def membership_set(
    ctx: typer.Context,
    project: str,
    principal_id: str,
    active: Annotated[bool, typer.Option("--active/--inactive")],
    role: Annotated[str, typer.Option()],
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(
            client.update_membership(
                project,
                principal_id,
                revision,
                {
                    "active": active,
                    "role": role,
                    "reason": reason,
                },
                key,
            )
        )


@audit_app.command("list")
def audit_list(
    ctx: typer.Context,
    project: str | None = None,
    target: str | None = None,
    limit: int = 50,
    cursor: str | None = None,
):
    with connection(ctx) as client:
        emit(client.audit(project, target, limit, cursor))


@workload.command("events")
def workload_events(
    ctx: typer.Context, workload_id: str, limit: int = 50, cursor: str | None = None
):
    with connection(ctx) as client:
        emit(client.events(workload_id, limit, cursor))


@workload.command("diagnostics")
def workload_diagnostics(ctx: typer.Context, workload_id: str):
    with connection(ctx) as client:
        emit(client.diagnostics(workload_id))


@workload.command("progress")
def workload_progress(ctx: typer.Context, workload_id: str):
    with connection(ctx) as client:
        emit(client.progress(workload_id))


@workload.command("reports")
def workload_reports(
    ctx: typer.Context, workload_id: str, rank: int = 0, after_seq: int = 0, limit: int = 50
):
    with connection(ctx) as client:
        emit(client.reports(workload_id, rank, after_seq, limit))


@workload.command("lineage")
def workload_lineage(ctx: typer.Context, workload_id: str):
    with connection(ctx) as client:
        emit(client.lineage(workload_id))


@workload.command("checkpoints")
def workload_checkpoints(ctx: typer.Context, workload_id: str):
    with connection(ctx) as client:
        emit(client.checkpoints(workload_id))


@workload.command("resume")
def workload_resume(
    ctx: typer.Context,
    workload_id: str,
    checkpoint_id: str,
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: str = "resume complete checkpoint",
):
    with connection(ctx) as client:
        emit(client.resume(workload_id, checkpoint_id, revision, key, reason))


agent_app = typer.Typer(no_args_is_help=True)
app.add_typer(agent_app, name="agent")


@agent_app.command("register")
def agent_register(
    ctx: typer.Context,
    directory: Path,
    project: Annotated[str, typer.Option()],
    cluster_uid: Annotated[str, typer.Option()],
    namespace: Annotated[str, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
    routing: Annotated[
        Path | None, typer.Option(help="Operator CPU or training route JSON file")
    ] = None,
):
    with connection(ctx) as client:
        identity = json.loads((directory / "identity.json").read_text())
        token_path = directory / "agent.token"
        if token_path.stat().st_mode & 0o077:
            raise ValueError("agent credential must be owner-only")
        values = {
            "id": identity["agent_id"],
            "source_id": identity["source_id"],
            "project_id": project,
            "cluster_uid": cluster_uid,
            "namespace": namespace,
            "token_digest": hashlib.sha256(token_path.read_text().strip().encode()).hexdigest(),
            "reason": reason,
            "runtime": identity.get("runtime", "local-simulated"),
        }
        if routing is not None:
            from gpu_platform_contracts.training_routes import parse_route

            values["routing"] = parse_route(json.loads(routing.read_text())).model_dump(mode="json")
        if identity.get("volcano_checkpoint_profile"):
            values["volcano_checkpoint_profile"] = identity["volcano_checkpoint_profile"]
        if identity.get("fault_probe_profile"):
            values["fault_probe_profile"] = identity["fault_probe_profile"]
        if identity.get("rendezvous_profile"):
            values["rendezvous_profile"] = identity["rendezvous_profile"]
        if identity.get("checkpoint_profile"):
            values["checkpoint_profile"] = identity["checkpoint_profile"]
        if identity.get("report_profile"):
            values["report_profile"] = identity["report_profile"]
        emit(client.register_agent(values, key))


@agent_app.command("show")
def agent_show(ctx: typer.Context, agent_id: str):
    with connection(ctx) as client:
        emit(client.agent(agent_id))


@agent_app.command("set")
def agent_set(
    ctx: typer.Context,
    agent_id: str,
    disabled: Annotated[bool, typer.Option("--disabled/--enabled")],
    revision: Annotated[int, typer.Option()],
    key: Annotated[str, typer.Option()],
    reason: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(client.update_agent(agent_id, disabled, revision, reason, key))


register_credit_cli(app, connection, emit)
register_recovery_cli(app, connection, emit)
register_access_cli(app, connection, emit)


@agent_app.command("report-producer")
def register_report_producer(ctx: typer.Context, agent_id: str, config: Path):
    """Register an attempt-scoped report token digest with an agent credential."""
    with connection(ctx) as client:
        emit(client.register_report_producer(agent_id, json.loads(config.read_text())))


@agent_app.command("report-producer-show")
def show_report_producer(ctx: typer.Context, agent_id: str, producer_id: str):
    with connection(ctx) as client:
        emit(client.report_producer(agent_id, producer_id))


@agent_app.command("report-producer-retire")
def retire_report_producer(ctx: typer.Context, agent_id: str, producer_id: str, request: Path):
    """Retire using an immutable, reviewed collector evidence request."""
    with connection(ctx) as client:
        emit(client.retire_report_producer(agent_id, producer_id, json.loads(request.read_text())))


@agent_app.command("inventory-link")
def inventory_link(
    ctx: typer.Context,
    agent_id: str,
    attempt_id: str,
    source_id: str = typer.Option(...),
    namespace_uid: str = typer.Option(...),
    scan_digest: str = typer.Option(...),
    revision: int = typer.Option(...),
    reason: str = typer.Option(...),
    key: str = typer.Option(...),
):
    with connection(ctx) as client:
        emit(
            client.link_inventory_attempt(
                agent_id,
                {
                    "attempt_id": attempt_id,
                    "source_id": source_id,
                    "namespace_uid": namespace_uid,
                    "scan_digest": scan_digest,
                    "reason": reason,
                },
                revision,
                key,
            )
        )


@agent_app.command("inventory-links")
def inventory_links(ctx: typer.Context, agent_id: str, after_position: int = 0, limit: int = 50):
    with connection(ctx) as client:
        emit(client.inventory_attempt_links(agent_id, after_position, limit))


@agent_app.command("inventory-link-show")
def inventory_link_show(ctx: typer.Context, agent_id: str, link_id: str):
    with connection(ctx) as client:
        emit(client.inventory_attempt_link(agent_id, link_id))


@workload.command("inventory-links")
def workload_inventory_links(
    ctx: typer.Context, workload_id: str, after_position: int = 0, limit: int = 50
):
    with connection(ctx) as client:
        emit(client.workload_inventory_links(workload_id, after_position, limit))


@agent_app.command("inventory-list")
def inventory_list(
    ctx: typer.Context, project_id: str, after_id: str | None = None, limit: int = 50
):
    with connection(ctx) as client:
        emit(client.inventory_scopes(project_id, after_id, limit))


@agent_app.command("inventory-bind")
def inventory_bind(
    ctx: typer.Context,
    agent_id: str,
    namespace_uid: str,
    reason: Annotated[str, typer.Option()],
    key: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(client.bind_inventory(agent_id, namespace_uid, reason, key))


@agent_app.command("inventory-show")
def inventory_show(ctx: typer.Context, agent_id: str):
    with connection(ctx) as client:
        emit(client.inventory_scope(agent_id))


@agent_app.command("inventory-review")
def inventory_review(
    ctx: typer.Context,
    agent_id: str,
    scan_digest: str,
    revision: Annotated[int, typer.Option()],
    reason: Annotated[str, typer.Option()],
    key: Annotated[str, typer.Option()],
):
    with connection(ctx) as client:
        emit(client.review_inventory(agent_id, scan_digest, revision, reason, key))


@agent_app.command("inventory-events")
def inventory_events(ctx: typer.Context, agent_id: str, after_revision: int = 0, limit: int = 50):
    with connection(ctx) as client:
        emit(client.inventory_events(agent_id, after_revision, limit))


register_serving_cli(app, connection, emit)
register_observation_cli(app, connection, emit)
register_workload_plans(workload, emit)

register_user_workloads(app, connection, emit)
register_auth_cli(app, emit)
register_login_cli(app, emit)
register_extension_cli(app, connection, emit)

if __name__ == "__main__":
    app()
