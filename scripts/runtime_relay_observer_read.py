"""Fixed host-side observer reads embedded in the installed relay worker."""

import json
import os
import signal
import ssl
import urllib.request
from pathlib import Path

from gpu_platform_agent.kubernetes_http import NoRedirect
from gpu_platform_agent.nri_s1_pilot_transport import _pinned_ca
from gpu_platform_agent.nri_s1_socket_lease import S1_OBSERVER_UID
from gpu_platform_agent.nri_s1_socket_lease_session import (
    PLAN_NAME,
    RECEIPT_NAME,
    _read_json,
    _validate_plan,
)
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_agent.pinned_https import PinnedHTTPSHandler, literal_address
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid
from gpu_platform_evidence.observation import registration


def relay_observer_read(
    request, target, prefix, manifest_sha256, transport, read_files, read_prefix
):
    def require(value):
        if not value:
            raise ValueError("OriginalRelayObserverReadRejected")

    fields = {
        "coordinator": set(),
        "files": {"ready_sha256", "plan_sha256"},
        "prefix": {"ready_sha256", "plan_sha256", "published", "token"},
    }
    operation = request.get("operation")
    require(
        operation in fields
        and set(request) == {"operation", "registered", "attempt_id"} | fields[operation]
    )
    registered = request["registered"]
    registration(registered)
    record = registered["registration"]
    for name in ("cluster_uid", "node_uid", "boot_id"):
        require(record["scope"][name] == target[name])
    source = record["source_id"]
    uuid(source)
    attempt = request["attempt_id"]
    uuid(attempt)
    directory = Path("/var/lib/gpu-platform/boundary-observer") / source
    require(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == target["boot_id"])
    if operation == "coordinator":
        try:
            plan = _read_json(directory / PLAN_NAME, expected_uid=0, label="observer plan")
            _validate_plan(plan, registered, directory=directory, attempt_id=attempt)
            receipt = _read_json(directory / RECEIPT_NAME, expected_uid=0, label="observer receipt")
        except FileNotFoundError:
            return None
        require(receipt["plan_sha256"] == digest(plan))
        return {**receipt, "receipt_sha256": digest(receipt)}

    wire = {
        "registered": registered,
        "attempt_id": attempt,
        "ready_sha256": request["ready_sha256"],
        "plan_sha256": request["plan_sha256"],
        "prefix": str(prefix),
        "manifest_sha256": manifest_sha256,
    }
    files = read_files(wire)
    if operation == "files":
        return files

    published = request["published"]
    token = request["token"]
    require(type(published) is bool)
    remote = None
    if published:
        require(type(token) is str and 0 < len(token) <= 16384)
        require(
            transport is not None and transport["server"].startswith("https://gpu-platform-api.")
        )
        context = ssl.create_default_context(
            cadata=_pinned_ca(transport["ca_file"], transport["ca_sha256"]).decode("ascii")
        )
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            PinnedHTTPSHandler(context, literal_address(transport["connect_address"])),
        )
        remote = ObservationRemote(transport["server"], token, opener=opener)
    else:
        require(token is None)
    ready = files["ready"]
    result = as_observer(
        lambda: read_prefix(
            directory / "outbox",
            registered,
            remote,
            ready["session_id"],
            ready["sequence"],
            ready["head"],
            published=published,
        )
    )
    require(read_files(wire) == files)
    return result


def as_observer(read):
    """Use the existing outbox owner checks without changing the relay's UID."""
    receive, send = os.pipe2(os.O_CLOEXEC)
    try:
        pid = os.fork()
    except BaseException:
        os.close(receive)
        os.close(send)
        raise
    if pid == 0:
        try:
            for name in os.listdir("/proc/self/fd"):
                fd = int(name)
                if fd != send:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
            signal.signal(signal.SIGALRM, signal.SIG_DFL)
            signal.alarm(25)
            os.setgroups([])
            os.setgid(S1_OBSERVER_UID)
            os.setuid(S1_OBSERVER_UID)
            with os.fdopen(send, "wb") as stream:
                stream.write(canonical(read()))
        except BaseException:
            os._exit(1)
        os._exit(0)
    os.close(send)
    try:
        with os.fdopen(receive, "rb") as stream:
            data = stream.read(32769)
    finally:
        _, status = os.waitpid(pid, 0)
    if status != 0 or not 0 < len(data) <= 32768:
        raise ValueError("OriginalRelayObserverPrefixRejected")
    return json.loads(data)
