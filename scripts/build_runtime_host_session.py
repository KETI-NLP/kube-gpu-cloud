"""Build a node-pinned worker and root-only host systemd socket units."""

import argparse
import base64
import inspect
import json
import os
import re
import zlib
from pathlib import Path
from uuid import UUID

from gpu_platform_agent import runtime_kubelet_images, runtime_prepared_images

from scripts import runtime_installed_bootstrap as bootstrap
from scripts import runtime_native_child_envelope as envelope
from scripts import runtime_retained_installer_stream as retained
from scripts import runtime_reviewed_host_preparation as reviewed
from scripts.runtime_original_installer_startup import BOOT_CODE, INSTALLED_CODE_PINS
from scripts.runtime_original_native_frame import RetainedRuntimeHandles, original_runtime_handles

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
    for _ in range(82):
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
"""

_NORMAL_REQUEST = """
    preparing = request[:1] == ["prepare"]
    if preparing:
        request = request[1:]
    require(len(request) == 2)
    attempt_id, boot_id = request
    attempt = UUID(attempt_id)
    require(str(attempt) == attempt_id and str(UUID(boot_id)) == boot_id)
    key = ("preparation-" if preparing else "") + attempt.hex
    stage = "/run/gp-original-ssh-stage-" + key
    retained_config = {
        "boot_id": boot_id,
        "prefix": INSTALLATION["prefix"],
        "manifest_sha256": INSTALLATION["manifest_sha256"],
        "stage": stage,
        "session": INSTALLATION["prefix"] + "/state/service-control-" + key,
    }
    binding = {**INSTALLATION, "boot_id": boot_id, "attempt_id": attempt_id, "stage": stage}
    launcher = (
        LAUNCHER + "\\nrun_pinned_packet(" + repr(CODE_PINS) + ", host_binding="
        + repr(binding) + ", installed_journal=INSTALLED_JOURNAL)\\n"
    )
    if preparing:
        launcher = PREPARATION_LAUNCHER + "\\nrun_reviewed(" + repr(binding) + ")\\n"
        return remote_main(retained_config, launcher, preparation_body_limit=PREPARATION_BODY_LIMIT)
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


def installed_images(value):
    images = runtime_prepared_images.image_inputs(value)
    for role, row in images.items():
        ref = re.fullmatch(r"[^@\s]+@sha256:([a-f0-9]{64})", row["reference"])
        if ref is None:
            raise ValueError("Expected a digest-pinned image")
        arch = row["architecture"]
        leaf = (
            "original-pause.tar" if role == "sandbox" else f"approved-user-{arch}-{ref[1][:12]}.tar"
        )
        path = Path(row["archive"])
        if (
            path.name != leaf
            or not re.fullmatch(
                r"/var/lib/gpu-platform/runtime-pilot-[0-9a-f]{32}/images", str(path.parent)
            )
            or arch != images["application"]["architecture"]
        ):
            raise ValueError("Invalid installed image selection")
    return images


def image_child_modules():
    """Carry the same two release modules into both isolated interpreters."""
    header = "import base64,sys,types,zlib\nimport gpu_platform_agent\n"
    for module in (runtime_prepared_images, runtime_kubelet_images):
        name = module.__name__
        compressed = base64.b64encode(zlib.compress(inspect.getsource(module).encode(), 9))
        header += (
            f"_m = types.ModuleType({name!r})\n"
            f"sys.modules[{name!r}] = _m\n"
            f"setattr(gpu_platform_agent, {name.split('.')[-1]!r}, _m)\n"
            f"exec(compile(zlib.decompress(base64.b64decode({compressed!r})), "
            f"{name!r}, 'exec'), _m.__dict__)\n"
        )
    # Preserve the child's no-new-privileges prologue before its product imports.
    marker = "from gpu_platform_agent.runtime_kubelet_images import serve_child"
    stub = runtime_kubelet_images._BOOTSTRAP
    if stub.count(marker) != 1:
        raise ValueError("Unknown image child entry point")
    return header + "_m._BOOTSTRAP = " + repr(stub.replace(marker, header + marker)) + "\n"


def worker_source(
    prefix, manifest_sha256, cluster_uid, node_uid, *, incident_probe=None, reviewed_images=None
):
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
    launcher += "\nINSTALLED_JOURNAL = " + repr(BOOT_CODE["bootstrap_journal"]) + "\n"
    preparation = (
        inspect.getsource(envelope)
        + "\nprepare()\n"
        + image_child_modules()
        + inspect.getsource(reviewed)
    )
    preparation += (
        "\nimport socket, struct\nfrom contextlib import ExitStack, contextmanager\n"
        "from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity\n"
        "from dataclasses import asdict\n"
        "from gpu_platform_agent.runtime_kubelet_frontend import primary_pin, primary_socket_pins\n"
        + inspect.getsource(RetainedRuntimeHandles)
        + "\n"
        + inspect.getsource(original_runtime_handles)
        + "\n_journal_module = {'__name__': 'installed_first_bootstrap_journal'}\n"
        + "exec("
        + repr(BOOT_CODE["bootstrap_journal"])
        + ", _journal_module)\n"
        + "\nREVIEWED_IMAGES = "
        + repr(installed_images(reviewed_images) if reviewed_images is not None else None)
        + "\nimport sys\ndef run_reviewed(host):\n"
        "    host = dict(host, reviewed_images=REVIEWED_IMAGES)\n"
        "    return serve_stream(host, original_runtime_handles, sys.stdin.buffer, sys.stdout.buffer, journal_type=_journal_module['FirstBootstrapJournal'])\n"
    )
    probe_definitions = ""
    probe_dispatch = ""
    if incident_probe is not None:
        from scripts.runtime_host_incident_probe import packaged_probe

        probe_definitions, probe_dispatch = packaged_probe(incident_probe, installation)
    return (
        inspect.getsource(retained)
        + "\nINSTALLATION = "
        + repr(installation)
        + "\nLAUNCHER = "
        + repr(launcher)
        + "\nPREPARATION_BODY_LIMIT = "
        + repr(reviewed.MAX_TEMPLATE_MESSAGE)
        + "\nPREPARATION_LAUNCHER = "
        + repr(preparation)
        + "\nCODE_PINS = "
        + repr(INSTALLED_CODE_PINS)
        + "\n"
        + probe_definitions
        + _HOST_MAIN.rstrip("\n")
        + probe_dispatch
        + _NORMAL_REQUEST
    )


def session_artifacts(prefix, manifest_sha256, cluster_uid, node_uid, *, reviewed_images=None):
    source = worker_source(
        prefix, manifest_sha256, cluster_uid, node_uid, reviewed_images=reviewed_images
    )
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
    parser.add_argument(
        "--reviewed-images", type=Path, help="Installed archive selections for this node"
    )
    args = parser.parse_args()
    artifacts = session_artifacts(
        args.prefix,
        args.manifest_sha256,
        args.cluster_uid,
        args.node_uid,
        reviewed_images=json.loads(args.reviewed_images.read_bytes())
        if args.reviewed_images
        else None,
    )
    args.output_directory.mkdir(mode=0o700)
    for filename, content in artifacts.items():
        with (args.output_directory / filename).open("x", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())


if __name__ == "__main__":
    main()
