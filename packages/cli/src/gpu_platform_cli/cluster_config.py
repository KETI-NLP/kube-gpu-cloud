"""Credential-free kubeconfig export and noninteractive client-go exec protocol."""

import base64
import json
import os
import stat
import sys
import tempfile
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

import typer

from gpu_platform_cli.credentials import CredentialManager

EXEC_VERSION = "client.authentication.k8s.io/v1"


def private_token(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_size > 4096
        ):
            raise ValueError("Private product credential file required")
        raw = os.read(fd, 4097)
        if len(raw) > 4096:
            raise ValueError("Credential too large")
        return raw.decode().strip()
    finally:
        os.close(fd)


def options(ctx, lease, attempt):
    UUID(lease)
    UUID(attempt)
    url = ctx.obj["url"]
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname != "127.0.0.1"
        or not parsed.port
        or url != f"https://127.0.0.1:{parsed.port}"
        or ctx.obj.get("ca_file") is None
    ):
        raise ValueError("Explicit development HTTPS origin and CA file required")
    if ctx.obj.get("credential_context") is not None:
        CredentialManager(ctx.obj["credential_context"]).access_token()
    else:
        private_token(ctx.obj["token_file"])
        ctx.obj["private_credential"] = True
    ca = base64.b64encode(ctx.obj["ca_file"].read_bytes()).decode("ascii")
    return {
        "server": f"{url}/kubernetes/{lease}/attempts/{attempt}",
        "certificate_authority_data": ca,
    }


def validate_exec(raw, expected):
    if len(raw) > 131072:
        raise ValueError("Exec info too large")
    info = json.loads(raw)
    if (
        not isinstance(info, dict)
        or info.get("kind") != "ExecCredential"
        or info.get("apiVersion") != EXEC_VERSION
        or not isinstance(info.get("spec"), dict)
    ):
        raise ValueError("Invalid exec protocol")
    spec = info["spec"]
    cluster = spec.get("cluster")
    if (
        spec.get("interactive") is not False
        or not isinstance(cluster, dict)
        or cluster.get("server") != expected["server"]
        or cluster.get("certificate-authority-data") != expected["certificate_authority_data"]
        or any(cluster.get(k) for k in ("insecure-skip-tls-verify", "tls-server-name", "proxy-url"))
    ):
        raise ValueError("Exec gateway binding mismatch")


def write_config(path, value, overwrite):
    # Same-directory atomic publication; existing symlinks are never followed.
    fd, temporary = tempfile.mkstemp(prefix=".gpuctl-kubeconfig-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            if path.is_symlink():
                raise ValueError("Refuse symlink output")
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def register_kubeconfig_cli(access, connection, emit):
    @access.command("kubeconfig")
    def export(
        ctx: typer.Context,
        lease_id: str,
        attempt_id: str,
        file: Annotated[Path, typer.Option()],
        overwrite: bool = False,
    ):
        try:
            expected = options(ctx, lease_id, attempt_id)
            output = file.absolute()
            local_inputs = {ctx.obj[k].resolve() for k in ("token_file", "ca_file")}
            if ctx.obj.get("credential_context") is not None:
                local_inputs.add(ctx.obj["credential_context"].resolve())
            if output.resolve() in local_inputs:
                raise ValueError("Output collides with credential or CA file")
            if output.exists() and not overwrite:
                raise ValueError("Use explicit --overwrite")
            with connection(ctx) as client:
                descriptor = client.cluster_gateway(lease_id, attempt_id)
            if any(descriptor[k] != v for k, v in expected.items()):
                raise ValueError("Gateway origin/CA mismatch")
            name = "gpu-platform-" + lease_id + "-" + attempt_id
            credential_args = (
                ["--credential-context", str(ctx.obj["credential_context"].absolute())]
                if ctx.obj.get("credential_context") is not None
                else ["--token-file", str(ctx.obj["token_file"].absolute())]
            )
            exec_args = [
                "-m",
                "gpu_platform_cli.main",
                "--url",
                ctx.obj["url"],
                *credential_args,
                "--ca-file",
                str(ctx.obj["ca_file"].absolute()),
                "cluster",
                "access",
                "exec-credential",
                lease_id,
                attempt_id,
            ]
            config = {
                "apiVersion": "v1",
                "kind": "Config",
                "clusters": [
                    {
                        "name": name,
                        "cluster": {
                            "server": descriptor["server"],
                            "certificate-authority-data": descriptor["certificate_authority_data"],
                        },
                    }
                ],
                "users": [
                    {
                        "name": name,
                        "user": {
                            "exec": {
                                "apiVersion": EXEC_VERSION,
                                "command": sys.executable,
                                "args": exec_args,
                                "interactiveMode": "Never",
                                "provideClusterInfo": True,
                            }
                        },
                    }
                ],
                "contexts": [
                    {
                        "name": name,
                        "context": {
                            "cluster": name,
                            "user": name,
                            "namespace": descriptor["namespace"],
                        },
                    }
                ],
                "current-context": name,
            }
            write_config(output, config, overwrite)
            emit(
                {
                    "file": str(output),
                    "server": descriptor["server"],
                    "namespace": descriptor["namespace"],
                    "credentials_embedded": False,
                }
            )
        except (OSError, ValueError, KeyError, TypeError):
            typer.echo("Invalid gateway configuration or output file; nothing issued.", err=True)
            raise typer.Exit(2) from None

    @access.command("exec-credential", hidden=True)
    def execute(ctx: typer.Context, lease_id: str, attempt_id: str):
        try:
            expected = options(ctx, lease_id, attempt_id)
            validate_exec(os.environ.get("KUBERNETES_EXEC_INFO", ""), expected)
            with connection(ctx) as client:
                issued = client.gateway_credential(lease_id, attempt_id, expected)
            # The only CLI token output is the client-go protocol stdout.
            emit(
                {
                    "apiVersion": EXEC_VERSION,
                    "kind": "ExecCredential",
                    "status": {
                        "expirationTimestamp": issued["expires_at"],
                        "token": issued["token"],
                    },
                }
            )
        except (OSError, ValueError, KeyError, TypeError):
            typer.echo(
                "Exec authentication failed: invalid gateway binding or local file.", err=True
            )
            raise typer.Exit(2) from None
