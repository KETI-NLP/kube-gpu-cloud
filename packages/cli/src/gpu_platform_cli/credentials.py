"""Provider-independent CLI access-token lifecycle.

The external helper owns every provider credential, including refresh tokens.  This
module accepts only short-lived API access tokens and never sends provider
credentials to the platform API.
"""

import base64
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import typer

CONTEXT_VERSION = "gpu-platform-credential-context/v1"
HELPER_VERSION = "gpu-platform-credential-helper/v1"
CACHE_VERSION = "gpu-platform-credential-cache/v1"
MAX_CONFIG_BYTES = 16_384
MAX_HELPER_OUTPUT_BYTES = 65_536
MAX_TOKEN_BYTES = 4_089
SHA256 = re.compile(r"[0-9a-f]{64}")
CONTEXT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


class CredentialError(ValueError):
    """A safe-to-redact local credential lifecycle failure."""


def _unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise CredentialError("Duplicate JSON key")
        value[key] = item
    return value


def _json(raw: bytes):
    try:
        return json.loads(raw, object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        raise CredentialError("Invalid JSON") from None


def _private_file(path: Path, maximum: int, *, optional: bool = False) -> bytes | None:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        descriptor = os.open(path, flags)
    except FileNotFoundError:
        if optional:
            return None
        raise CredentialError("Private file is missing") from None
    except OSError:
        raise CredentialError("Private file cannot be opened") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise CredentialError("Owner-private regular file required")
        raw = os.read(descriptor, maximum + 1)
        if len(raw) > maximum:
            raise CredentialError("Private file is too large")
        return raw
    finally:
        os.close(descriptor)


def _private_directory(path: Path):
    try:
        info = path.stat(follow_symlinks=False)
    except OSError:
        raise CredentialError("Credential directory is unavailable") from None
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise CredentialError("Owner-private credential directory required")


def _https_issuer(value):
    if not isinstance(value, str) or len(value) > 2048 or any(c.isspace() for c in value):
        raise CredentialError("Invalid issuer")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise CredentialError("Invalid issuer") from None
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or port == 0
    ):
        raise CredentialError("Invalid issuer")
    return value


def _exact(value, required, optional=()):
    if not isinstance(value, dict) or set(value) - set(required) - set(optional):
        raise CredentialError("Unexpected credential fields")
    if set(required) - set(value):
        raise CredentialError("Missing credential fields")


@dataclass(frozen=True)
class CredentialContext:
    path: Path
    context_id: str
    issuer: str
    audience: str
    executable: Path
    arguments: tuple[str, ...]
    helper_sha256: str
    cache_file: Path
    refresh_before_seconds: int
    helper_timeout_seconds: int
    fingerprint: str

    @classmethod
    def load(cls, path: Path):
        path = path.absolute()
        raw = _private_file(path, MAX_CONFIG_BYTES)
        assert raw is not None
        value = _json(raw)
        required = {
            "contract",
            "context_id",
            "issuer",
            "audience",
            "helper",
            "cache_file",
        }
        _exact(value, required, {"refresh_before_seconds", "helper_timeout_seconds"})
        if value["contract"] != CONTEXT_VERSION:
            raise CredentialError("Unsupported credential context")
        context_id = value["context_id"]
        audience = value["audience"]
        if not isinstance(context_id, str) or CONTEXT_ID.fullmatch(context_id) is None:
            raise CredentialError("Invalid context id")
        if not isinstance(audience, str) or not 1 <= len(audience) <= 256:
            raise CredentialError("Invalid audience")
        helper = value["helper"]
        _exact(helper, {"executable", "arguments", "sha256"})
        if not isinstance(helper["executable"], str) or not isinstance(value["cache_file"], str):
            raise CredentialError("Invalid helper binding")
        executable = Path(helper["executable"])
        arguments = helper["arguments"]
        helper_sha256 = helper["sha256"]
        cache = Path(value["cache_file"])
        if (
            not executable.is_absolute()
            or not cache.is_absolute()
            or not isinstance(arguments, list)
            or len(arguments) > 32
            or any(
                not isinstance(item, str) or len(item) > 4096 or "\0" in item for item in arguments
            )
            or not isinstance(helper_sha256, str)
            or SHA256.fullmatch(helper_sha256) is None
        ):
            raise CredentialError("Invalid helper binding")
        refresh = value.get("refresh_before_seconds", 60)
        timeout = value.get("helper_timeout_seconds", 10)
        if (
            not isinstance(refresh, int)
            or isinstance(refresh, bool)
            or not 30 <= refresh <= 300
            or not isinstance(timeout, int)
            or isinstance(timeout, bool)
            or not 1 <= timeout <= 60
            or cache == path
        ):
            raise CredentialError("Invalid credential bounds")
        _private_directory(cache.parent)
        canonical = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        return cls(
            path,
            context_id,
            _https_issuer(value["issuer"]),
            audience,
            executable,
            tuple(arguments),
            helper_sha256,
            cache,
            refresh,
            timeout,
            hashlib.sha256(canonical).hexdigest(),
        )


def _helper_is_pinned(context: CredentialContext):
    try:
        descriptor = os.open(context.executable, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise CredentialError("Credential helper is unavailable") from None
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid not in {0, os.getuid()}
            or info.st_mode & 0o022
            or not info.st_mode & 0o100
            or info.st_size > 16 * 1024 * 1024
        ):
            raise CredentialError("Untrusted credential helper")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != context.helper_sha256:
        raise CredentialError("Credential helper hash changed")


def _b64json(segment: str):
    if len(segment) > MAX_TOKEN_BYTES:
        raise CredentialError("Access token is too large")
    try:
        raw = base64.b64decode(segment + "=" * (-len(segment) % 4), altchars=b"-_", validate=True)
    except (ValueError, TypeError, UnicodeEncodeError):
        raise CredentialError("Invalid access token") from None
    value = _json(raw)
    if not isinstance(value, dict):
        raise CredentialError("Invalid access token")
    return value


def _inspect_access_token(token, context: CredentialContext, now: int):
    if not isinstance(token, str) or not token or len(token) > MAX_TOKEN_BYTES:
        raise CredentialError("Invalid access token")
    parts = token.split(".")
    if len(parts) != 3 or not all(parts):
        raise CredentialError("Invalid access token")
    header, claims = _b64json(parts[0]), _b64json(parts[1])
    if (
        header.get("alg") != "RS256"
        or header.get("typ") not in {"at+jwt", "application/at+jwt"}
        or not isinstance(header.get("kid"), str)
        or not 1 <= len(header["kid"]) <= 128
        or header.get("crit")
    ):
        raise CredentialError("Invalid access token metadata")
    audience = claims.get("aud")
    audience_ok = audience == context.audience or (
        isinstance(audience, list)
        and len(audience) <= 8
        and context.audience in audience
        and all(isinstance(item, str) for item in audience)
    )
    issued, expires = claims.get("iat"), claims.get("exp")
    if (
        claims.get("iss") != context.issuer
        or not audience_ok
        or any(
            not isinstance(claims.get(key), str) or not 1 <= len(claims[key]) <= 512
            for key in ("sub", "jti", "client_id")
        )
        or type(issued) is not int
        or type(expires) is not int
        or ("nbf" in claims and type(claims["nbf"]) is not int)
        or issued > now + 30
        or issued < 0
        or expires <= issued
        or expires - issued > 3600
        or expires > 253_402_300_799
    ):
        raise CredentialError("Access token is outside the pinned API context")
    return expires


def _lock_path(context: CredentialContext):
    return context.cache_file.with_name(context.cache_file.name + ".lock")


@contextmanager
def _locked(context: CredentialContext):
    path = _lock_path(context)
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    except OSError:
        raise CredentialError("Credential lock is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
        ):
            raise CredentialError("Invalid credential lock")
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


def _cache(context: CredentialContext):
    raw = _private_file(context.cache_file, MAX_TOKEN_BYTES * 2, optional=True)
    if raw is None:
        return None
    value = _json(raw)
    required = {
        "contract",
        "context_id",
        "context_fingerprint",
        "issuer",
        "audience",
        "access_token",
        "expires_at",
        "generation",
        "session_id",
    }
    _exact(value, required)
    if (
        value["contract"] != CACHE_VERSION
        or value["context_id"] != context.context_id
        or value["context_fingerprint"] != context.fingerprint
        or value["issuer"] != context.issuer
        or value["audience"] != context.audience
        or not isinstance(value["expires_at"], int)
        or isinstance(value["expires_at"], bool)
        or not isinstance(value["generation"], int)
        or isinstance(value["generation"], bool)
        or value["generation"] < 1
        or not isinstance(value["session_id"], str)
        or len(value["session_id"]) > 1024
    ):
        raise CredentialError("Credential cache does not match its context")
    return value


def _write_cache(context: CredentialContext, value):
    if context.cache_file.is_symlink():
        raise CredentialError("Refuse credential cache symlink")
    descriptor, temporary = tempfile.mkstemp(
        prefix=".gpuctl-credential-", dir=context.cache_file.parent
    )
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())
            stream.write(b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, context.cache_file)
        directory = os.open(context.cache_file.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _remove_cache(context: CredentialContext):
    if context.cache_file.is_symlink():
        raise CredentialError("Refuse credential cache symlink")
    context.cache_file.unlink(missing_ok=True)
    directory = os.open(context.cache_file.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _invoke(context: CredentialContext, operation: str, session_id: str | None = None):
    _helper_is_pinned(context)
    request = {
        "contract": HELPER_VERSION,
        "operation": operation,
        "context_id": context.context_id,
        "issuer": context.issuer,
        "audience": context.audience,
        "session_id": session_id,
    }
    try:
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            result = subprocess.run(
                [str(context.executable), *context.arguments],
                input=json.dumps(request, separators=(",", ":")).encode(),
                stdout=stdout,
                stderr=stderr,
                timeout=context.helper_timeout_seconds,
                check=False,
                env={"LANG": "C.UTF-8"},
            )
            size = stdout.tell()
            error_size = stderr.tell()
            if result.returncode != 0 or size > MAX_HELPER_OUTPUT_BYTES or error_size > 65_536:
                raise CredentialError("Credential helper failed")
            stdout.seek(0)
            response = _json(stdout.read(MAX_HELPER_OUTPUT_BYTES + 1))
    except (OSError, subprocess.SubprocessError):
        raise CredentialError("Credential helper failed") from None
    if operation == "logout":
        _exact(response, {"contract", "logged_out"})
        if response["contract"] != HELPER_VERSION or response["logged_out"] is not True:
            raise CredentialError("Credential helper rejected logout")
        return response
    _exact(response, {"contract", "access_token", "session_id"})
    if (
        response["contract"] != HELPER_VERSION
        or not isinstance(response["session_id"], str)
        or not response["session_id"]
        or len(response["session_id"]) > 1024
    ):
        raise CredentialError("Invalid credential helper response")
    return response


def _public(value, now):
    expires = value["expires_at"]
    return {
        "context_id": value["context_id"],
        "issuer": value["issuer"],
        "audience": value["audience"],
        "expires_at": datetime.fromtimestamp(expires, UTC).isoformat().replace("+00:00", "Z"),
        "expires_in_seconds": max(0, expires - now),
        "generation": value["generation"],
    }


class CredentialManager:
    def __init__(self, path: Path, *, clock=time.time):
        self.context = CredentialContext.load(path)
        self.clock = clock

    def _renew(self, operation, previous=None):
        now = int(self.clock())
        response = _invoke(
            self.context,
            operation,
            previous["session_id"] if previous is not None else None,
        )
        expires = _inspect_access_token(response["access_token"], self.context, now)
        if expires - now <= self.context.refresh_before_seconds:
            raise CredentialError("Helper returned an immediately stale access token")
        value = {
            "contract": CACHE_VERSION,
            "context_id": self.context.context_id,
            "context_fingerprint": self.context.fingerprint,
            "issuer": self.context.issuer,
            "audience": self.context.audience,
            "access_token": response["access_token"],
            "expires_at": expires,
            "generation": 1 if previous is None else previous["generation"] + 1,
            "session_id": response["session_id"],
        }
        _write_cache(self.context, value)
        return value

    def login(self):
        with _locked(self.context):
            current = _cache(self.context)
            value = self._renew("acquire", current)
            return _public(value, int(self.clock()))

    def access_token(self):
        with _locked(self.context):
            now = int(self.clock())
            value = _cache(self.context)
            if value is None:
                raise CredentialError("Login required")
            expires = _inspect_access_token(value["access_token"], self.context, now)
            if expires != value["expires_at"]:
                raise CredentialError("Credential cache expiry mismatch")
            if expires - now <= self.context.refresh_before_seconds:
                value = self._renew("refresh", value)
            return value["access_token"]

    def status(self):
        with _locked(self.context):
            now = int(self.clock())
            value = _cache(self.context)
            if value is None:
                return {"context_id": self.context.context_id, "logged_in": False}
            expires = _inspect_access_token(value["access_token"], self.context, now)
            if expires != value["expires_at"]:
                raise CredentialError("Credential cache expiry mismatch")
            return {
                **_public(value, now),
                "logged_in": True,
                "refresh_required": expires - now <= self.context.refresh_before_seconds,
            }

    def logout(self):
        with _locked(self.context):
            value = _cache(self.context)
            failure = None
            if value is not None:
                try:
                    _invoke(self.context, "logout", value["session_id"])
                except CredentialError as error:
                    failure = error
            _remove_cache(self.context)
            if failure is not None:
                raise CredentialError("Local logout completed; helper logout failed") from None
            return {"context_id": self.context.context_id, "logged_in": False}


def manager(ctx: typer.Context):
    path = ctx.obj.get("credential_context")
    if path is None:
        raise CredentialError("--credential-context is required")
    return CredentialManager(path)


def register_auth_cli(app, emit):
    auth = typer.Typer(no_args_is_help=True)
    app.add_typer(auth, name="auth")

    def run(ctx, method):
        try:
            emit(getattr(manager(ctx), method)())
        except (CredentialError, OSError):
            typer.echo("Credential operation failed; no credential value was printed.", err=True)
            raise typer.Exit(2) from None

    @auth.command("login")
    def login(ctx: typer.Context):
        run(ctx, "login")

    @auth.command("status")
    def status(ctx: typer.Context):
        run(ctx, "status")

    @auth.command("logout")
    def logout(ctx: typer.Context):
        run(ctx, "logout")
