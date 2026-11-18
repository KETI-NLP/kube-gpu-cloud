"""Build a node-pinned worker and root-only host systemd socket units."""

import argparse
import inspect
import os
import re
from pathlib import Path
from uuid import UUID

from scripts import runtime_installed_bootstrap as bootstrap
from scripts import runtime_native_child_envelope as envelope
from scripts import runtime_retained_installer_stream as retained
from scripts.runtime_original_installer_startup import INSTALLED_CODE_PINS

_HOST_MAIN = """
def socket_request():
    import socket
    import struct
    import time

    # Read the fixed header without buffering private bootstrap bytes.
    fd = sys.stdin.fileno()
    with socket.fromfd(fd, socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        require(peer.getsockopt(socket.SOL_SOCKET, socket.SO_DOMAIN) == socket.AF_UNIX)
        require(peer.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        credentials = peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        pid, uid, _ = struct.unpack("3i", credentials)
        require(pid > 0 and uid == 0)
    deadline = time.monotonic() + 10
    header = bytearray()
    for _ in range(74):
        remaining = deadline - time.monotonic()
        require(remaining > 0 and bool(select.select([fd], [], [], remaining)[0]))
        data = os.read(fd, 1)
        require(bool(data))
        if data == b"\\n":
            return header.decode("ascii").split(" ")
        header.extend(data)
    raise ValueError("Invalid host session header")


def main():
    from uuid import UUID

    require(not sys.flags.optimize and len(sys.argv) == 1)
    request = socket_request()
    require(len(request) == 2)
    attempt_id, boot_id = request
    attempt = UUID(attempt_id)
    require(str(attempt) == attempt_id and str(UUID(boot_id)) == boot_id)
    stage = "/run/gp-original-ssh-stage-" + attempt.hex
    retained_config = {
        "boot_id": boot_id,
        "prefix": INSTALLATION["prefix"],
        "manifest_sha256": INSTALLATION["manifest_sha256"],
        "stage": stage,
        "session": INSTALLATION["prefix"] + "/state/service-control-" + attempt.hex,
    }
    binding = {**INSTALLATION, "boot_id": boot_id, "attempt_id": attempt_id, "stage": stage}
    launcher = (
        LAUNCHER + "\\nrun_pinned_packet(" + repr(CODE_PINS) + ", host_binding="
        + repr(binding) + ")\\n"
    )
    return remote_main(retained_config, launcher)

if __name__ == "__main__":
    try:
        status = main()
    except (ValueError, OSError):
        raise SystemExit("InstalledHostSessionRejected") from None
    raise SystemExit(status)
"""

SOCKET_UNIT = """[Unit]
Description=GPU Platform private host runtime socket

[Socket]
ListenStream=/run/gpu-platform-runtime/session.sock
Accept=yes
SocketMode=0600
SocketUser=root
SocketGroup=root
DirectoryMode=0700
MaxConnections=1

[Install]
WantedBy=sockets.target
"""


def service_unit(prefix):
    return f"""[Unit]
Description=GPU Platform original host runtime session

[Service]
ExecStart={prefix}/python/bin/python -I -B -u {prefix}/bin/gpu-platform-host-session.py
StandardInput=socket
StandardOutput=inherit
StandardError=journal
UMask=0077
Restart=no
"""


def worker_source(prefix, manifest_sha256, cluster_uid, node_uid):
    """Build on the release host, with no installation or credential effects."""
    if not re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", prefix):
        raise ValueError("Expected a content-addressed runtime installation")
    if not re.fullmatch(r"[a-f0-9]{64}", manifest_sha256):
        raise ValueError("Invalid installation manifest hash")
    if any(str(UUID(value)) != value for value in (cluster_uid, node_uid)):
        raise ValueError("Noncanonical Kubernetes identity")
    installation = dict(
        prefix=prefix, manifest_sha256=manifest_sha256, cluster_uid=cluster_uid, node_uid=node_uid
    )
    launcher = inspect.getsource(envelope) + "\nprepare()\n" + inspect.getsource(bootstrap)
    return (
        inspect.getsource(retained)
        + "\nINSTALLATION = "
        + repr(installation)
        + "\nLAUNCHER = "
        + repr(launcher)
        + "\nCODE_PINS = "
        + repr(INSTALLED_CODE_PINS)
        + "\n"
        + _HOST_MAIN
    )


def session_artifacts(prefix, manifest_sha256, cluster_uid, node_uid):
    source = worker_source(prefix, manifest_sha256, cluster_uid, node_uid)
    compile(source, "gpu-platform-host-session.py", "exec")
    return {
        "gpu-platform-host-session.py": source,
        "gpu-platform-runtime.socket": SOCKET_UNIT,
        "gpu-platform-runtime@.service": service_unit(prefix),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--cluster-uid", required=True)
    parser.add_argument("--node-uid", required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    artifacts = session_artifacts(
        args.prefix, args.manifest_sha256, args.cluster_uid, args.node_uid
    )
    args.output_directory.mkdir(mode=0o700)
    for filename, content in artifacts.items():
        with (args.output_directory / filename).open("x", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())


if __name__ == "__main__":
    main()
