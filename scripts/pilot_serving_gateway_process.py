"""Single-container pilot bootstrap/supervisor; no cluster or DB mutation.

The normal server/worker owns all API, journal and accounting behavior. This
process only copies a sealed role projection and refreshes its projected token.
It never adopts an old runtime directory or restarts an uncertain child.
"""

import argparse
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

CONTRACT = "gpu-platform-pilot-gateway-startup/v1"
ROLES = ("api", "user-serving-worker")
COMMON = frozenset(
    {
        "config.json",
        "release.json",
        "db-ca.pem",
        "cluster-ca.pem",
        "oidc-ca.pem",
        "api.crt",
        "api-ca.pem",
        "serving-catalog.json",
        "engine-ca.pem",
    }
)


def require(value):
    if not value:
        raise ValueError("GatewayStartupProjectionRejected")


def files(role):
    require(role in ROLES)
    return COMMON | {role + ".dsn"} | ({"api.key", "cursor.secret"} if role == "api" else set())


def projected(root, name, maximum=1048576):
    """Kubelet-owned symlink generation is allowed only inside this RO projection."""
    root = Path(root).resolve(strict=True)
    path = (root / name).resolve(strict=True)
    require(path.is_relative_to(root) and path != root)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(descriptor)
        require(
            stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
            and not info.st_mode & 0o022
            and 0 < info.st_size <= maximum
        )
        raw = os.read(descriptor, maximum + 1)
        require(len(raw) == info.st_size)
        return raw
    finally:
        os.close(descriptor)


def write_new(path, raw):
    descriptor = os.open(
        path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600
    )
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def materialize(role, source, runtime, *, pod_uid, pod_name, namespace):
    manifest = json.loads(projected(source, "gateway-startup.json"))
    require(
        set(manifest) == {"contract", "role", "pod_uid", "pod_name", "namespace", "files"}
        and manifest["contract"] == CONTRACT
        and manifest["role"] == role
        and manifest["pod_uid"] == pod_uid
        and manifest["pod_name"] == pod_name
        and manifest["namespace"] == namespace
        and set(manifest["files"]) == files(role)
    )
    values = {name: projected(source, name) for name in files(role)}
    require(
        all(
            hashlib.sha256(raw).hexdigest() == manifest["files"][name]
            for name, raw in values.items()
        )
    )
    config = json.loads(values["config.json"])
    require(
        config.get("profile") == "pilot"
        and type(config.get("schema_version")) is int
        and config["schema_version"] == 67
        and config.get("auth_mode") == "oidc-access-token"
        and config.get("runtime_mode") == "registered-agents-only"
    )
    binding = config["serving_control_gateway"]["binding"]
    require(binding["namespace"]["name"] == namespace)
    if role == "api":
        require(binding["pod"]["uid"] == pod_uid and binding["pod"]["name"] == pod_name)
    runtime = Path(runtime)
    # A restart must use the explicit new-Pod/UID workflow, not cached files.
    runtime.mkdir(mode=0o700, exist_ok=False)
    for name, raw in values.items():
        write_new(runtime / name, raw)
    directory = os.open(runtime, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return manifest


def refresh(projected_root, runtime):
    runtime = Path(runtime)
    ca = projected(projected_root, "ca.crt", 65536)
    require(ca == (runtime / "cluster-ca.pem").read_bytes())
    raw = projected(projected_root, "token", 16384)
    token = raw.decode("ascii").strip()
    require(token and not any(c.isspace() for c in token))
    target = runtime / "route.token"
    if target.exists() or target.is_symlink():
        info = target.lstat()
        require(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_nlink == 1
        )
    temporary = runtime / (".route-token-" + str(os.getpid()))
    write_new(temporary, token.encode())
    os.replace(temporary, target)
    directory = os.open(runtime, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def supervise(role, source, runtime, projected_root, *, stop, wait_seconds=240, refresh_seconds=30):
    require(role in ROLES and 1 <= wait_seconds <= 300 and 1 <= refresh_seconds <= 300)
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            pending = not (Path(source) / "gateway-startup.json").stat().st_size
        except FileNotFoundError:
            pending = True
        if not pending:
            break
        if stop.wait(0.2):
            return 143
        require(time.monotonic() < deadline)
    materialize(
        role,
        source,
        runtime,
        pod_uid=os.environ["POD_UID"],
        pod_name=os.environ["POD_NAME"],
        namespace=os.environ["POD_NAMESPACE"],
    )
    refresh(projected_root, runtime)
    child = subprocess.Popen(
        ["gpu-platform-server", role, "--config", str(Path(runtime) / "config.json")]
    )
    next_refresh = time.monotonic() + refresh_seconds
    try:
        while child.poll() is None:
            if stop.wait(0.2):
                return 143
            if time.monotonic() >= next_refresh:
                refresh(projected_root, runtime)
                next_refresh = time.monotonic() + refresh_seconds
        return child.returncode
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    try:
        require(os.geteuid() == 10001)
        result = supervise(args.role, "/input", "/runtime/private", "/projected", stop=stop)
    except Exception as error:
        print(type(error).__name__ + ": gateway startup failed", file=sys.stderr)
        result = 1
    raise SystemExit(result)


if __name__ == "__main__":
    main()
