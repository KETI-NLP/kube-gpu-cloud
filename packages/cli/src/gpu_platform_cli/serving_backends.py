"""Registry management and private-file-only delegated invocation credential issuance."""

import os
from pathlib import Path
from typing import Annotated

import typer


def register_backend_cli(serving, connection, emit):
    @serving.command("backend")
    def get(ctx: typer.Context, deployment_id: str):
        with connection(ctx) as client:
            emit(client.serving_backend(deployment_id))

    @serving.command("backend-register")
    def register(
        ctx: typer.Context,
        deployment_id: str,
        profile_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.register_serving_backend(deployment_id, profile_id, revision, reason, key))

    @serving.command("backend-revoke")
    def revoke(
        ctx: typer.Context,
        deployment_id: str,
        revision: int = typer.Option(...),
        reason: str = typer.Option(...),
        key: str = typer.Option(...),
    ):
        with connection(ctx) as client:
            emit(client.revoke_serving_backend(deployment_id, revision, reason, key))

    @serving.command("invocation-token")
    def issue(ctx: typer.Context, deployment_id: str, output: Annotated[Path, typer.Option()]):
        """Rotate this caller's token; save once to a new mode0600 file, never stdout."""
        ctx.obj["private_credential"] = True
        # Reserve the destination before rotating. Never follow a link or overwrite a file.
        created = None

        def cleanup():
            if created is not None:
                try:
                    current = output.lstat()
                    if (current.st_dev, current.st_ino) == created:
                        output.unlink()
                except OSError:
                    pass

        try:
            fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            info = os.fstat(fd)
            created = (info.st_dev, info.st_ino)
            with os.fdopen(fd, "w") as stream:
                with connection(ctx) as client:
                    value = client.issue_invocation_credential(deployment_id)
                secret = value.pop("token")
                stream.write(secret + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            emit({**value, "token_file": str(output)})
        except (typer.Exit, KeyboardInterrupt, SystemExit):
            cleanup()
            raise
        except Exception:
            cleanup()
            typer.echo(
                "Credential file could not be saved; issue a new token to rotate any lost one.",
                err=True,
            )
            raise typer.Exit(2) from None

    @serving.command("invocation-token-revoke")
    def revoke_token(ctx: typer.Context, deployment_id: str, credential_id: str):
        with connection(ctx) as client:
            emit(client.revoke_invocation_credential(deployment_id, credential_id))
