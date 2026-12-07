"""Interactive OIDC login (`gpuctl login`) supporting Device Code (RFC 8628) and PKCE (S256)."""

from __future__ import annotations

import base64
import hashlib
import http.server
import json
import os
import secrets
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Annotated, Any

import httpx
import typer


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def generate_pkce_pair() -> tuple[str, str]:
    """Generate RFC 7636 S256 (code_verifier, code_challenge) pair."""
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def discover_oidc(issuer_url: str, *, client: httpx.Client | None = None) -> dict[str, Any]:
    """Fetch standard `/.well-known/openid-configuration` document."""
    base = issuer_url.rstrip("/")
    url = f"{base}/.well-known/openid-configuration"
    if client is not None:
        resp = client.get(url)
    else:
        resp = httpx.get(url, timeout=15.0)
    resp.raise_for_status()
    doc = resp.json()
    if not isinstance(doc, dict) or "token_endpoint" not in doc:
        raise ValueError("Invalid OIDC discovery document: missing token_endpoint")
    return doc


def write_private_token(path: Path, token: str) -> Path:
    """Atomically persist Bearer token with strict owner-only 0o600 permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.fchmod(fd, 0o600)
        os.write(fd, (token.strip() + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    os.chmod(path, 0o600)
    return path


def login_device_code(
    *,
    issuer_url: str,
    client_id: str,
    scope: str = "openid profile email",
    audience: str | None = None,
    poll_timeout_seconds: float = 300.0,
    client: httpx.Client | None = None,
    notify=None,
) -> dict[str, Any]:
    """Execute RFC 8628 OAuth 2.0 Device Authorization Grant."""
    own_client = client is None
    http_client = client or httpx.Client(timeout=15.0)
    try:
        doc = discover_oidc(issuer_url, client=http_client)
        device_endpoint = doc.get("device_authorization_endpoint")
        token_endpoint = doc["token_endpoint"]
        if not device_endpoint:
            raise ValueError("OIDC provider does not advertise device_authorization_endpoint")

        form: dict[str, str] = {"client_id": client_id, "scope": scope}
        if audience:
            form["audience"] = audience
        init_resp = http_client.post(device_endpoint, data=form)
        init_resp.raise_for_status()
        init = init_resp.json()

        device_code = init["device_code"]
        user_code = init.get("user_code", "")
        verify_uri = init.get("verification_uri_complete") or init.get("verification_uri", "")
        interval = float(init.get("interval", 5))
        expires_in = float(init.get("expires_in", poll_timeout_seconds))
        deadline = time.monotonic() + min(poll_timeout_seconds, expires_in)

        if notify is not None:
            notify(
                f"Open {verify_uri} and enter code {user_code}"
                if user_code
                else f"Open {verify_uri} to authorize"
            )

        while time.monotonic() < deadline:
            tok_resp = http_client.post(
                token_endpoint,
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    "device_code": device_code,
                    "client_id": client_id,
                },
            )
            payload = tok_resp.json()
            if tok_resp.status_code == 200 and payload.get("access_token"):
                return payload
            err = payload.get("error")
            if err == "authorization_pending":
                time.sleep(max(0.05, interval))
                continue
            if err == "slow_down":
                interval += 5.0
                time.sleep(max(0.05, interval))
                continue
            raise RuntimeError(f"OIDC device login failed: {err or tok_resp.status_code}")
        raise TimeoutError("OIDC device authorization timed out before user completed login")
    finally:
        if own_client:
            http_client.close()


def login_pkce(
    *,
    issuer_url: str,
    client_id: str,
    scope: str = "openid profile email",
    audience: str | None = None,
    open_browser: bool = True,
    callback_timeout_seconds: float = 180.0,
    client: httpx.Client | None = None,
    notify=None,
) -> dict[str, Any]:
    """Execute OAuth 2.0 Authorization Code + S256 PKCE via ephemeral loopback HTTP listener."""
    own_client = client is None
    http_client = client or httpx.Client(timeout=15.0)
    try:
        doc = discover_oidc(issuer_url, client=http_client)
        auth_endpoint = doc.get("authorization_endpoint")
        token_endpoint = doc["token_endpoint"]
        if not auth_endpoint:
            raise ValueError("OIDC provider does not advertise authorization_endpoint")

        verifier, challenge = generate_pkce_pair()
        expected_state = _b64url(secrets.token_bytes(16))
        captured: dict[str, str] = {}
        done = threading.Event()

        class _CallbackHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                parsed = urllib.parse.urlparse(self.path)
                params = urllib.parse.parse_qs(parsed.query)
                captured["code"] = (params.get("code") or [""])[0]
                captured["state"] = (params.get("state") or [""])[0]
                captured["error"] = (params.get("error") or [""])[0]
                body = b"<html><body><h3>GPU Platform login received. You may close this tab.</h3></body></html>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                done.set()

            def log_message(self, _format, *_args):
                return

        server = http.server.HTTPServer(("127.0.0.1", 0), _CallbackHandler)
        port = server.server_address[1]
        redirect_uri = f"http://127.0.0.1:{port}/callback"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            params: dict[str, str] = {
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "scope": scope,
                "state": expected_state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
            if audience:
                params["audience"] = audience
            auth_url = f"{auth_endpoint}?{urllib.parse.urlencode(params)}"
            if notify is not None:
                notify(auth_url)
            if open_browser:
                webbrowser.open(auth_url)
            if not done.wait(timeout=callback_timeout_seconds):
                raise TimeoutError("Timed out waiting for OIDC PKCE loopback callback")
        finally:
            server.shutdown()
            server.server_close()

        if captured.get("error"):
            raise RuntimeError(f"OIDC authorization error: {captured['error']}")
        if captured.get("state") != expected_state or not captured.get("code"):
            raise RuntimeError("OIDC PKCE state mismatch or missing authorization code")

        tok_resp = http_client.post(
            token_endpoint,
            data={
                "grant_type": "authorization_code",
                "client_id": client_id,
                "code": captured["code"],
                "redirect_uri": redirect_uri,
                "code_verifier": verifier,
            },
        )
        tok_resp.raise_for_status()
        payload = tok_resp.json()
        if not payload.get("access_token"):
            raise RuntimeError("OIDC token response did not contain access_token")
        return payload
    finally:
        if own_client:
            http_client.close()


def register_login_cli(root_app: typer.Typer, emit) -> None:
    @root_app.command("login")
    def login_command(
        ctx: typer.Context,
        issuer: Annotated[
            str, typer.Option(envvar="GPU_PLATFORM_OIDC_ISSUER", help="OIDC issuer base URL.")
        ],
        client_id: Annotated[
            str, typer.Option(envvar="GPU_PLATFORM_OIDC_CLIENT_ID", help="OIDC client_id.")
        ],
        flow: Annotated[
            str, typer.Option(help="Authentication flow: device (RFC 8628) or pkce.")
        ] = "device",
        scope: Annotated[str, typer.Option(help="Requested OIDC scopes.")] = "openid profile email",
        audience: Annotated[
            str | None, typer.Option(help="Optional OIDC audience parameter.")
        ] = None,
        token_file: Annotated[
            Path | None,
            typer.Option(
                help="Destination file for Bearer token (0600); defaults to --token-file."
            ),
        ] = None,
        no_browser: Annotated[
            bool, typer.Option("--no-browser", help="Do not auto-open browser in pkce flow.")
        ] = False,
    ):
        """Authenticate via OIDC (Device Code or PKCE) and save a 0600 Bearer token file."""
        if flow not in {"device", "pkce"}:
            raise typer.BadParameter("flow must be 'device' or 'pkce'")
        dest = token_file or ctx.obj["token_file"]
        try:
            if flow == "device":
                tokens = login_device_code(
                    issuer_url=issuer,
                    client_id=client_id,
                    scope=scope,
                    audience=audience,
                    notify=lambda msg: typer.echo(msg, err=True),
                )
            else:
                tokens = login_pkce(
                    issuer_url=issuer,
                    client_id=client_id,
                    scope=scope,
                    audience=audience,
                    open_browser=not no_browser,
                    notify=lambda url: typer.echo(f"Open in browser: {url}", err=True),
                )
        except Exception as err:
            typer.echo(
                json.dumps({"error": {"code": "LoginFailed", "message": str(err)}}), err=True
            )
            raise typer.Exit(3) from None

        saved = write_private_token(dest, tokens["access_token"])
        emit(
            {
                "status": "authenticated",
                "flow": flow,
                "issuer": issuer,
                "token_file": str(saved),
                "token_type": tokens.get("token_type", "Bearer"),
                "expires_in": tokens.get("expires_in"),
            }
        )
