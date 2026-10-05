"""Actual local filesystem receipt; installation policy is explicit fixture.

No Connect, shim PID adoption, allocation/fence, GPU or central settlement.
"""

import json
import os
import socket
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pytest
import test_scoped_runtime_guard as guard_f
from gpu_platform_agent.runtime_daemon_endpoint import (
    OriginalDaemonEndpointReceipt,
    OriginalEndpointError,
)

target = guard_f.target


def policy(target, bundle):
    namespaces = tuple(
        (s.st_dev, s.st_ino)
        for s in (os.stat("/proc/self/ns/" + n) for n in ("mnt", "pid", "user"))
    )
    return OriginalDaemonEndpointReceipt(
        "k8s.io",
        target,
        str(bundle),
        boot_id=target.boot_id,
        executable_sha256="a" * 64,
        namespaces=namespaces,
    )


@contextmanager
def installed(target):
    with tempfile.TemporaryDirectory(prefix="gp-endpoint-", dir="/tmp") as directory:
        bundle = Path(directory) / target.container_id
        bundle.mkdir(mode=0o700)
        path = directory + "/shim"
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(path)
            os.chmod(path, 0o600)
            listener.listen(4)
            body = {"version": 3, "protocol": "ttrpc", "address": "unix://" + path}
            raw = json.dumps(body).encode()
            bootstrap = bundle / "bootstrap.json"
            bootstrap.write_bytes(raw)
            bootstrap.chmod(0o644)
            frame = {
                "namespace": "k8s.io",
                "container_id": target.container_id,
                "bundle": str(bundle),
                "address": body["address"],
                "version": 3,
            }
            yield policy(target, bundle), frame, bootstrap, path


def test_installation_policy_does_not_require_future_bundle_or_create_any_file(target, tmp_path):
    bundle = tmp_path / target.container_id
    port = policy(target, bundle)
    port.current()
    assert not bundle.exists() and not port.attempted and port.endpoint is None
    with pytest.raises(OriginalEndpointError):
        port()
    assert not port.attempted


def test_original_receipt_is_once_only_and_keeps_independent_boot_ELF_namespaces(target):
    with installed(target) as (port, frame, bootstrap, _):
        before = bootstrap.read_bytes(), bootstrap.stat().st_ino
        endpoint = port.accept(frame)
        assert endpoint is port() and endpoint.boot_id == target.boot_id
        assert endpoint.executable_sha256 == "a" * 64 and endpoint.namespaces == port.namespaces
        assert (bootstrap.read_bytes(), bootstrap.stat().st_ino) == before
        with pytest.raises(OriginalEndpointError):
            port.accept(frame)
        assert port() is endpoint


@pytest.mark.parametrize(
    "bad",
    [
        "namespace",
        "cid",
        "bundle",
        "address",
        "version",
        "bool-version",
        "grpc",
        "relative",
        "extra",
        "missing",
        "list",
    ],
)
def test_foreign_or_malformed_receipt_consumes_attempt_not_native_authority(target, bad):
    with installed(target) as (port, frame, _, _):
        original = dict(frame)
        if bad == "namespace":
            frame["namespace"] = "foreign"
        elif bad == "cid":
            frame["container_id"] = "b" * 64
        elif bad == "bundle":
            frame["bundle"] = "/foreign/" + target.container_id
        elif bad == "address":
            frame["address"] = "unix:///another"
        elif bad == "version":
            frame["version"] = 2
        elif bad == "bool-version":
            frame["version"] = True
        elif bad == "grpc":
            frame["address"] = "grpc://peer"
        elif bad == "relative":
            frame["address"] = "unix://relative"
        elif bad == "extra":
            frame["allocation_current"] = True
        elif bad == "missing":
            del frame["version"]
        else:
            frame = []
        with pytest.raises(OriginalEndpointError):
            port.accept(frame)
        assert port.attempted
        with pytest.raises(OriginalEndpointError):
            port.accept(original)
        with pytest.raises(OriginalEndpointError):
            port()


@pytest.mark.parametrize(
    "bad",
    [
        "replace-bootstrap",
        "rewrite-bootstrap",
        "socket-mode",
        "socket-rebind",
        "policy",
        "fork",
        "reset-attempt",
    ],
)
def test_original_receipt_current_cannot_rebase_after_publication(target, bad):
    with installed(target) as (port, frame, bootstrap, path):
        port.accept(frame)
        if bad == "replace-bootstrap":
            other = bootstrap.with_name("replacement")
            other.write_bytes(bootstrap.read_bytes())
            other.chmod(0o644)
            other.replace(bootstrap)
        elif bad == "rewrite-bootstrap":
            bootstrap.write_bytes(bootstrap.read_bytes())
        elif bad == "socket-mode":
            os.chmod(path, 0o644)
        elif bad == "socket-rebind":
            os.unlink(path)
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as replacement:
                replacement.bind(path)
                os.chmod(path, 0o600)
                with pytest.raises(OriginalEndpointError):
                    port.current()
            return
        elif bad == "policy":
            port.target = replace(target, pod_uid="00000000-0000-0000-0000-000000000001")
        elif bad == "fork":
            port.pid += 1
        else:
            port.attempted = False
        with pytest.raises(OriginalEndpointError):
            port.current()


@pytest.mark.parametrize(
    "bad",
    [
        "symlink",
        "fifo",
        "writable",
        "hardlink",
        "duplicate-json",
        "large",
        "empty",
        "wrong-protocol",
    ],
)
def test_original_bootstrap_is_bounded_regular_nonshared_and_exact(target, bad):
    with installed(target) as (port, frame, bootstrap, _):
        if bad == "symlink":
            retained = bootstrap.with_name("retained")
            bootstrap.rename(retained)
            bootstrap.symlink_to(retained)
        elif bad == "fifo":
            bootstrap.unlink()
            os.mkfifo(bootstrap, 0o600)
        elif bad == "writable":
            bootstrap.chmod(0o666)
        elif bad == "hardlink":
            os.link(bootstrap, bootstrap.with_name("other"))
        elif bad == "duplicate-json":
            bootstrap.write_bytes(b'{"version":3,"version":3}')
        elif bad == "large":
            bootstrap.write_bytes(b"x" * 4097)
        elif bad == "empty":
            bootstrap.write_bytes(b"")
        else:
            body = json.loads(bootstrap.read_bytes())
            body["protocol"] = "grpc"
            bootstrap.write_text(json.dumps(body))
        with pytest.raises(OriginalEndpointError):
            port.accept(frame)
        assert port.attempted and port.endpoint is None


def test_original_member_lease_serializes_receipt_competitors_without_new_authority(target):
    # The MEMBER owns the actual lock order; this explicit fixture models the
    # same serialized port calls, not allocation/fence or cross-process custody.
    import threading

    with installed(target) as (port, frame, _, _):
        lease = threading.RLock()

        def accept(_):
            with lease:
                try:
                    port.accept(frame)
                    return True
                except OriginalEndpointError:
                    return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            assert sum(pool.map(accept, range(32))) == 1
        port.current()
