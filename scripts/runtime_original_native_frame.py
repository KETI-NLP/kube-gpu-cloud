"""Original native startup frame, embedded in the approved installer ONLY.

The existing original custody, native TLS/current authorization and native
first driver own effects. No previous owner/FD adoption, restart, accounting,
fixture authority or automatic release. Importing this module has no effects.
"""

import base64
import ctypes
import fcntl
import hashlib
import json
import os
import socket
import ssl
import stat
import struct
import sys
import time
import tomllib
from collections.abc import Callable
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, NoReturn, cast
from uuid import UUID, uuid4

from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_daemon_process import (
    NATIVE_IMAGES,
    execution_capabilities,
    image_store_inventory,
    image_store_request,
    validate_execution_envelope,
)
from gpu_platform_agent.runtime_failure_diagnostic import (
    FAILURE_PROFILE as FAILURE_PROFILE,
)
from gpu_platform_agent.runtime_failure_diagnostic import (
    failure_diagnostic as runtime_failure_diagnostic,
)
from gpu_platform_agent.runtime_failure_diagnostic import (
    validate_failure_diagnostic as validate_failure_diagnostic,
)
from gpu_platform_agent.runtime_first_bootstrap_journal import FirstBootstrapJournal
from gpu_platform_agent.runtime_gpu_current import GPU_ADMISSION_CAPS
from gpu_platform_agent.runtime_gpu_host_bootstrap import PROFILE as BOOTSTRAP
from gpu_platform_agent.runtime_gpu_host_bootstrap import declaration
from gpu_platform_agent.runtime_gpu_host_environment import PROFILE as ENVIRONMENT
from gpu_platform_agent.runtime_gpu_host_environment import enter
from gpu_platform_agent.runtime_gpu_host_environment import inputs as environment_inputs
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, identity
from gpu_platform_agent.runtime_gpu_host_runtime import BOOTSTRAP_STARTUP_PROFILE, _startup_inputs
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_fd_custody import (
    OriginalFrontendStartupRejected,
    metadata_summary,
)
from gpu_platform_agent.runtime_kubelet_frontend import envelope, primary_pin, primary_socket_pins
from gpu_platform_agent.runtime_member_compile import (
    prepare_resource_template,
    prepare_template,
)
from gpu_platform_agent.runtime_sandbox_current import capabilities
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy, PrivateSystemdManager
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope


def failure_diagnostic(error):
    if type(error) is OriginalFrontendStartupRejected:
        return error.diagnostic
    return runtime_failure_diagnostic(error)


OBSERVATION_TLS = "gpu-platform-original-installer-observation-tls/v1"
OPERATING_TLS = "gpu-platform-original-installer-operating-tls/v1"
# Exact private names used by the two explicit control binders. No caller
# prefix, arbitrary PEM path, external destination or new credential issuer.
STAGE_CONTROL_FILES = frozenset(
    mode + "-" + field + ".pem"
    for mode in ("observation", "operating")
    for field in (
        "ca",
        "server_certificate",
        "server_key",
        "controller_certificate",
        "controller_key",
    )
)
STAGE_FILES = (
    frozenset(
        {
            "bootstrap-ca.pem",
            "bootstrap.token",
            "operator.token",
            "kube-ca.pem",
            "kube.token",
            "host-environment.json",
            "prepared-template.json",
        }
    )
    | STAGE_CONTROL_FILES
)
OBSERVATION_OPERATIONS = frozenset(
    {"observation-reference", "rm-history-finish-exited", "observation-flush"}
)


def observation_tls_inputs(value, *, operating=False):
    """Pure private bootstrap material, not certificate issuance or source authority."""
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding
    from gpu_platform_evidence.node_observation import sha, shape

    value = json.loads(canonical(value))
    shape(
        value,
        "profile ca_hex server_certificate_hex server_key_hex controller_certificate_hex controller_key_hex server_sha256 peer_sha256 hostname workers",
    )
    stage_check(type(operating) is bool)
    stage_check(value["profile"] == (OPERATING_TLS if operating else OBSERVATION_TLS))
    stage_check(type(value["workers"]) is int and 1 <= value["workers"] <= 32)
    host = value["hostname"]
    stage_check(type(host) is str and 0 < len(host) <= 253)
    stage_check(not any(c.isspace() or c in "/\\\0" for c in host))
    for name in (
        "ca",
        "server_certificate",
        "server_key",
        "controller_certificate",
        "controller_key",
    ):
        raw = value[name + "_hex"]
        stage_check(type(raw) is str and 0 < len(raw) <= 131072)
        stage_check(bytes.fromhex(raw).hex() == raw)
    for role, pin in (("server", "server_sha256"), ("controller", "peer_sha256")):
        sha(value[pin])
        cert = x509.load_pem_x509_certificate(bytes.fromhex(value[role + "_certificate_hex"]))
        stage_check(hashlib.sha256(cert.public_bytes(Encoding.DER)).hexdigest() == value[pin])
    return value


def observation_request(value):
    from gpu_platform_agent.runtime_control_transport import REQUEST_LIMIT, request_valid

    value = json.loads(canonical(value))
    request_valid(value)
    stage_check(
        value["operation"] in OBSERVATION_OPERATIONS and len(canonical(value)) <= REQUEST_LIMIT
    )
    return value


def observation_tls_preflight(server, client, tls, *, current):
    """Exercise the SAME TLS policy in memory before a listener/native effect.

    Loading a chain only checks the local key. Both peers must complete their
    normal OpenSSL trust/purpose/time/hostname checks, including TLS1.3's late
    client-certificate verification. This is compatibility, never a grant.
    """
    from gpu_platform_agent.runtime_control_transport import context_valid

    stage_check(current() is None)
    context_valid(server, server=True)
    context_valid(client, server=False)
    server_in, server_out, client_in, client_out = (ssl.MemoryBIO() for _ in range(4))
    peers = (
        server.wrap_bio(server_in, server_out, server_side=True),
        client.wrap_bio(client_in, client_out, server_hostname=tls["hostname"]),
    )
    done = [False, False]
    while not all(done):
        transferred = 0
        for index, (outgoing, incoming) in enumerate(
            ((server_out, client_in), (client_out, server_in))
        ):
            stage_check(current() is None)
            if not done[index]:
                try:
                    peers[index].do_handshake()
                    done[index] = True
                except ssl.SSLWantReadError:
                    pass
            raw = outgoing.read()
            if raw:
                incoming.write(raw)
                transferred += len(raw)
        # No network/worker exists to make progress later; never wait or retry
        # a stalled pair into listener creation, native execution or admission.
        stage_check(all(done) or transferred > 0)
    for peer, pin in zip(peers, (tls["peer_sha256"], tls["server_sha256"]), strict=True):
        stage_check(peer.version() == "TLSv1.3")
        stage_check(hashlib.sha256(peer.getpeercert(binary_form=True)).hexdigest() == pin)
    stage_check(current() is None)


def bind_original_observation(execution, tls, *, stage, write, stack, custody, current):
    """Same private frame: opt-in loopback only, exact TLS, existing client/owner.

    No default grant/provider, external address, certificate/source issuance or
    accounting. The original stack retains partial files/FDs before any effect.
    """
    return _bind_original_control(
        execution,
        tls,
        stage=stage,
        write=write,
        stack=stack,
        custody=custody,
        current=current,
        operating=False,
    )


def bind_original_operating(execution, tls, *, stage, write, stack, custody, current):
    """Explicit v4 original control, not physical/GSP observation or fallback."""
    return _bind_original_control(
        execution,
        tls,
        stage=stage,
        write=write,
        stack=stack,
        custody=custody,
        current=current,
        operating=True,
    )


def _bind_original_control(execution, tls, *, stage, write, stack, custody, current, operating):
    from gpu_platform_agent.runtime_control_transport import RuntimeControlClient
    from gpu_platform_agent.runtime_gsp_origin import opt_in
    from gpu_platform_agent.runtime_observation_lifetime import (
        PROFILE,
        _context,
        retain_installation,
    )
    from gpu_platform_agent.runtime_operating_control import PROFILE as OPERATING_CONTROL
    from gpu_platform_agent.runtime_operating_control import execution_policy
    from gpu_platform_agent.runtime_rm_history_capture import CLIENT_STORAGE_PROFILE
    from gpu_platform_agent.scoped_runc import path_parts

    value = json.loads(canonical(execution))
    field = "operating_control" if operating else "observation_control"
    stage_check(field not in value)
    if tls is None:
        return value, None, None
    tls = observation_tls_inputs(tls, operating=operating)
    if operating:
        execution_policy(value)
    else:
        stage_check("operating_control" not in value)
        stage_check(opt_in(value) and "gsp_observer" in value)
        stage_check(value.get("rm_history_observation") == CLIENT_STORAGE_PROFILE)
    path_parts(str(stage))
    stage_check(type(stack) is ExitStack and callable(write) and callable(current))
    stage_check(current() is None)
    files = {}
    for name in (
        "ca",
        "server_certificate",
        "server_key",
        "controller_certificate",
        "controller_key",
    ):
        leaf = ("operating-" if operating else "observation-") + name + ".pem"
        raw = bytes.fromhex(tls[name + "_hex"])
        write(leaf, raw)  # Existing tmpfs dirfd/O_EXCL/fsync/current writer.
        files[name] = dict(path=str(Path(stage) / leaf), sha256=hashlib.sha256(raw).hexdigest())
        stage_check(current() is None)
    client_files = dict(
        ca=files["ca"], certificate=files["controller_certificate"], key=files["controller_key"]
    )
    for declared in client_files.values():
        stage_check(
            hashlib.sha256(custody.retain(declared["path"], 65536)).hexdigest()
            == declared["sha256"]
        )
    client_context = _context(client_files, server=False)
    server_context = _context(
        dict(ca=files["ca"], certificate=files["server_certificate"], key=files["server_key"])
    )
    observation_tls_preflight(server_context, client_context, tls, current=current)
    listener = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
    stage_check(current() is None)
    listener.bind(("127.0.0.1", 0))  # Never a caller-selected external interface/port.
    listener.listen(8)
    listener.setblocking(False)
    info = os.fstat(listener.fileno())
    value[field] = dict(
        profile=OPERATING_CONTROL if operating else PROFILE,
        listener=dict(
            fd=listener.fileno(),
            device=info.st_dev,
            inode=info.st_ino,
            address=list(listener.getsockname()),
        ),
        ca=files["ca"],
        certificate=files["server_certificate"],
        key=files["server_key"],
        peer_sha256=tls["peer_sha256"],
        workers=tls["workers"],
    )
    retained = retain_installation(stack, value, custody)
    client = RuntimeControlClient(
        listener.getsockname(), tls["hostname"], tls["server_sha256"], client_context
    )
    stage_check(current() is None)
    return value, client, retained


def dispatch_original_observation(client, request, current):
    from gpu_platform_agent.runtime_control_transport import RuntimeControlClient, result_valid

    request = observation_request(request)
    stage_check(type(client) is RuntimeControlClient and callable(current) and current() is None)
    result = client.dispatch(request)
    stage_check(current() is None)  # Failure cannot undo committed Raw/ACK or grant release.
    result_valid(result, request)
    return dict(request_sha256=digest(request), result=result)


def dispatch_original_operating(client, request, current):
    from gpu_platform_agent.runtime_control_transport import RuntimeControlClient, result_valid
    from gpu_platform_agent.runtime_operating_control import request as validate

    request = validate(request)
    stage_check(type(client) is RuntimeControlClient and callable(current) and current() is None)
    result = client.dispatch(request)
    stage_check(current() is None)  # Lost reply cannot undo native/raw/claim effects.
    result_valid(result, request)
    return dict(request_sha256=digest(request), result=result)


def first_image_inputs(value):
    """Independent pre-reserve image selection, never CRI residue or a grant.

    The approved CRI residue intentionally excludes the application image until
    actual member binding. The caller explicitly supplies that image here;
    the SAME original child's full OCI verification and later central/member
    comparison still own acceptance. No fallback, file IO or minted identity.
    """
    from gpu_platform_agent.runtime_kubelet_images import image_inputs
    from gpu_platform_evidence.node_observation import sha, shape

    value = json.loads(canonical(value))
    selected = value["application_image"]
    shape(selected, "archive reference architecture")
    nodes = [n for n in value["user_runtime"]["nodes"] if n["uid"] == value["target"]["node_uid"]]
    stage_check(len(nodes) == 1)
    architecture = nodes[0]["architecture"]
    stage_check(selected["architecture"] == architecture)
    assets = value["source_inputs"]
    stage_check(selected["archive"] == assets["user_archive"]["destination"])
    result = image_inputs(
        dict(
            sandbox=dict(
                archive=assets["pause"]["archive"],
                reference=assets["pause"]["reference"],
                architecture=architecture,
            ),
            application=selected,
        )
    )
    for row in result.values():
        reference = row["reference"]
        stage_check(reference.count("@sha256:") == 1)
        name, digest = reference.split("@sha256:")
        stage_check(bool(name) and "@" not in name and not any(c.isspace() for c in reference))
        sha(digest)
    return result


def node_preparation_binding(value, *, measurements=None):
    """Bind a reviewed start and the independent node image measurements to this S1."""
    from gpu_platform_evidence.node_observation import sha, shape

    shape(value, "request_sha256 images_sha256")
    for field in ("request_sha256", "images_sha256"):
        sha(value[field])
    if measurements is not None:
        stage_check(digest(measurements) == value["images_sha256"])
    return dict(value)


def first_runtime_config(value):
    """Use the SAME explicit store derivation as the original daemon.

    Independent template paths/config and Pod mount policy are checked, never
    retargeted or inferred. The daemon/startup relationship must already hold
    BEFORE bootstrap writes or reservation, not first at actual-member bind.
    Only config bytes are derived; no file IO, cache/native approval or grant.
    """
    from gpu_platform_agent.runtime_daemon_process import image_store_config, image_store_request
    from gpu_platform_agent.runtime_pod_mounts import declaration as pod_mounts
    from gpu_platform_agent.scoped_runc import path_parts

    prefix = value["prefix"]
    path_parts(prefix)
    template = value["template"]
    execution = template["execution"]
    rpc = execution["rpc"]
    stage_check(template["prefix"] == prefix)
    stage_check(rpc["path"] == prefix + "/state/containerd.sock")
    stage_check(execution["network"]["directory"] == prefix + "/state/netns")
    encoded = value["static"]["runtime_config_base64"]
    stage_check(type(encoded) is str and len(encoded) <= 2 * 1048576)
    raw = base64.b64decode(encoded, validate=True)
    stage_check(0 < len(raw) <= 1048576 and base64.b64encode(raw).decode() == encoded)
    config = tomllib.loads(raw.decode())
    stage_check(config["root"] == prefix + "/root")
    stage_check(config["state"] == prefix + "/state")
    stage_check(config["grpc"]["address"] == rpc["path"])
    selected = None
    if "image_store" in value:
        selected = image_store_request(value["image_store"])
        raw = image_store_config(raw, value["prefix"], selected["root"])
    if "native_pod_mounts" in rpc:
        policy = pod_mounts(rpc["native_pod_mounts"])
        stage_check(tomllib.loads(raw.decode())["root"] == policy["daemon_root"])
        if selected is not None:
            stage_check(policy["daemon_root_pin"] == selected["root_pin"])
    stage_check(template["runtime_config_base64"] == base64.b64encode(raw).decode())
    return raw


def original_route_directory(host, attempt_id):
    """Keep the original body and published leaf on the SAME approved mount.

    Equal st_dev does not make hard links across bind mounts possible. This
    private directory contains no .conf leaves and does not select a new host
    mount, grant, route, source or runtime owner. Old histories are not moved.
    """
    from gpu_platform_agent.scoped_runc import path_parts

    stage_check(type(attempt_id) is str and str(UUID(attempt_id)) == attempt_id)
    host = Path(host)
    path_parts(str(host))
    return host / (".gpu-platform-route-" + attempt_id)


def activate_original(driver):
    """A declared command failure uses the existing FAILED reply, not success.

    Never return captured stdout on failure. The enclosing original frame
    retains all custody and sends its usual bounded failure response. This
    does not retry activation or prove that its partial effects were absent.
    """
    import io
    from contextlib import redirect_stdout

    output = io.StringIO()
    with redirect_stdout(output):
        rc = driver.activate()
    stage_check(type(rc) is int and rc == 0)
    transition = json.loads(output.getvalue())
    stage_check(type(transition) is dict)
    return dict(exit_code=0, transition=transition)


def rebuild_original_kubelet_template(document, facts):
    """Reauthor generated fields without erasing independent mount policy.

    Validate the complete original template FIRST, detach it, and replace only
    the three mounts authored by user_kubelet_fields. Keep every other approved
    mount byte-exact (including the leader's readonly, unbound TLS_ROOT slot).
    Validate the complete result again; never infer a missing TLS declaration,
    host path, Secret/Pod identity, permission or native positive from facts.
    """
    from gpu_platform_evidence.runtime_cri_policy import user_kubelet_fields

    value = prepare_template(document)
    fields = user_kubelet_fields(facts)
    stage_check(facts["namespace"] == value["execution"]["kubernetes"]["namespace"])
    generated = {mount["container_path"] for mount in fields["mounts"]}
    retained = [
        mount
        for mount in value["create_config"]["mounts"]
        if mount["container_path"] not in generated
    ]
    value["sandbox_config"]["linux"]["security_context"] = fields["sandbox_security"]
    value["create_config"]["linux"]["security_context"] = fields["create_security"]
    value["sandbox_config"]["dns_config"] = fields["dns_config"]
    value["create_config"]["mounts"] = fields["mounts"] + retained
    return prepare_template(value)


def bind_original_assets(execution, selected):
    """Bind explicit independent asset selection, not template-prefix guesses.

    Pure detached composition only. Original archive/key loaders and all
    current/custody/member checks still own byte validation and effects. An
    external read-only archive need not live in the new runtime prefix.
    """
    from gpu_platform_agent.runtime_sandbox_user import SandboxUserPolicy
    from gpu_platform_agent.scoped_runc import path_parts
    from gpu_platform_evidence.node_observation import sha

    value = json.loads(canonical(execution))
    selected = json.loads(canonical(selected))
    keys = {kind: selected["keys"]["keys"][kind]["path"] for kind in ("sandbox", "gpu")}
    pause = selected["pause"]
    archive = selected["user_archive"]["destination"]
    for path in (*keys.values(), pause["archive"], archive):
        path_parts(path)
    if keys["sandbox"] == keys["gpu"]:
        raise ValueError("OriginalNativeAssetBindingRejected")
    reference = pause["reference"]
    if type(reference) is not str or "@sha256:" not in reference:
        raise ValueError("OriginalNativeAssetBindingRejected")
    sha(reference.rsplit("@sha256:", 1)[1])
    user = {
        name: pause[name]
        for name in ("image_user", "run_as_user", "run_as_group", "supplemental_groups")
    }
    if type(user["supplemental_groups"]) is not list:
        raise ValueError("OriginalNativeAssetBindingRejected")
    SandboxUserPolicy.validate_fields(
        user["image_user"],
        user["run_as_user"],
        user["run_as_group"],
        tuple(user["supplemental_groups"]),
    )
    for kind in ("sandbox", "gpu"):
        value[kind]["key_file"] = keys[kind]
    value["sandbox"].update(archive=pause["archive"], reference=reference, user=user)
    value["gpu"]["archive"] = archive
    return value


def bind_original_release_sources(execution, sources):
    """Detached mode-specific composition, never source issuance or authority.

    Observation v2 has no release producers. Explicit v3 still requires the
    original driver and all three independently declared sources; failure never
    switches modes. Explicit v4 uses only the supplied original operating
    source/session; no new session, key or producer is minted here. Full
    template/current/native checks remain subsequent.
    """
    from gpu_platform_agent.runtime_gpu_host_execution import (
        INFRASTRUCTURE_PROFILE,
        OPERATING_PROFILE,
        RELEASE_PROFILE,
    )
    from gpu_platform_agent.runtime_gpu_release_sources import CLASSES
    from gpu_platform_agent.runtime_gpu_release_sources import inputs as release_inputs
    from gpu_platform_evidence.runtime_gpu_driver import declaration as driver_declaration

    value = json.loads(canonical(execution))
    if value["bound_profile"] == OPERATING_PROFILE:
        from gpu_platform_agent.runtime_gpu_operating_sources import PROFILE as OPERATING_SOURCE
        from gpu_platform_agent.runtime_gpu_operating_sources import inputs as operating_inputs

        if any(
            k in value
            for k in (
                "driver",
                "release_sources",
                "target_driver_observation",
                "gsp_origin_observation",
                "rm_history_observation",
                "gsp_observer",
                "observation_control",
            )
        ):
            raise ValueError("OriginalNativeSourceBindingRejected")
        operating_inputs(value["operating_release"])
        supplied = json.loads(canonical(sources["operational_release"]))
        if set(supplied) != {"session_id", "source"}:
            raise ValueError("OriginalNativeSourceBindingRejected")
        value["operating_release"] = operating_inputs(dict(profile=OPERATING_SOURCE, **supplied))
        return value
    if value["bound_profile"] == INFRASTRUCTURE_PROFILE:
        if "driver" in value or "release_sources" in value:
            raise ValueError("OriginalNativeSourceBindingRejected")
        return value
    if value["bound_profile"] != RELEASE_PROFILE:
        raise ValueError("OriginalNativeSourceBindingRejected")
    driver_declaration(value["driver"])
    declared = release_inputs(value["release_sources"])
    value["release_sources"] = release_inputs(
        dict(profile=declared["profile"])
        | {
            kind: dict(session_id=str(uuid4()), source=sources[kind]["source"])
            for kind, _, _ in CLASSES
        }
    )
    return value


def stage_check(value):
    if not value:
        raise ValueError("OriginalCredentialStageRejected")


def first_bootstrap_transport_inputs(value):
    """Check the original TLS destination before private writes or host effects.

    SNI/server and CA remain the independent target; connect_address is a
    separately pinned IP literal, never a hostname resolved by this helper.
    Reuse the real transport's pure policy, without credentials or network IO.
    """
    from gpu_platform_agent.runtime_gpu_host_bootstrap import transport_inputs
    from gpu_platform_agent.scoped_runc import path_parts

    value = json.loads(canonical(value))
    path_parts(value["stage"])
    stage_check(type(value["bootstrap_connect_address"]) is str)
    return transport_inputs(
        dict(
            ca_file=value["stage"] + "/bootstrap-ca.pem",
            token_file=value["stage"] + "/bootstrap.token",
            connect_address=value["bootstrap_connect_address"],
        ),
        dict(target=value["target"]),
    )


def stage_filesystem(fd):
    """Kernel fstatfs on the SAME held directory; request medium is not proof."""
    raw = ctypes.create_string_buffer(256)
    stage_check(ctypes.CDLL(None, use_errno=True).fstatfs(ctypes.c_int(fd), ctypes.byref(raw)) == 0)
    return ctypes.c_ulong.from_buffer(raw).value


def stage_identity(fd):
    info = os.fstat(fd)
    stage_check(stat.S_ISDIR(info.st_mode) and info.st_uid == info.st_gid == 0)
    stage_check(info.st_mode == 0o40700)
    stage_check(stage_filesystem(fd) == 0x01021994)  # Linux TMPFS_MAGIC, not disk/overlay.
    return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode


def stage_current(path, fd, expected):
    stage_check(stage_identity(fd) == expected)
    with opened(str(path), directory=True) as current:
        stage_check(stage_identity(current) == expected)


@contextmanager
def credential_stage(path):
    with opened(str(path), directory=True) as fd:
        expected = stage_identity(fd)
        stage_current(path, fd, expected)
        yield fd, expected


def stage_write(path, fd, expected, leaf, data):
    """Exclusive original-FD relative write; replacement can never redirect bytes to disk."""
    stage_check(type(leaf) is str and leaf in STAGE_FILES)
    maximum = 65536 if leaf in STAGE_CONTROL_FILES else 2 * 1024**2
    stage_check(type(data) is bytes and 0 < len(data) <= maximum)
    stage_current(path, fd, expected)
    file = os.open(
        leaf, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd
    )
    try:
        view = memoryview(data)
        while view:
            n = os.write(file, view)
            stage_check(n > 0)
            view = view[n:]
        os.fsync(file)
        info = os.fstat(file)
        stage_check(
            info.st_uid == info.st_gid == 0 and info.st_nlink == 1 and info.st_mode == 0o100600
        )
        stage_current(path, fd, expected)
        os.fsync(fd)
        return dict(
            pin=dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode),
            sha256=hashlib.sha256(data).hexdigest(),
        )
    finally:
        os.close(file)


def read_packet(stream, maximum):
    raw = stream.readline(maximum + 1)
    if not raw:
        return None
    if type(raw) is not bytes or len(raw) > maximum or not raw.endswith(b"\n"):
        raise ValueError("OriginalNativePacketRejected")
    value = decode_json(raw, "original native frame input")
    if type(value) is not dict:
        raise ValueError("OriginalNativePacketRejected")
    return value


def _retain_after_input_loss(driver, retained) -> NoReturn:
    """Fail-stop the SAME frontend once, then retain unresolved original custody.

    Called only after the original command stream reaches EOF. A timeout or
    denied command is not EOF. The existing manager owns the original pidfd
    and its no-repeat stop flag; this is not native/GPU completion, route
    restoration, central cancellation, source recovery or accounting authority.
    Even a successful stop leaves the owning frame retained for explicit
    recovery. A failed/uncertain stop must never unwind that frame.
    """
    from gpu_platform_agent.runtime_kubelet_command import _retain_uncertain_originals

    try:
        if driver.manager is not None:
            driver.stop_frontend()
    except BaseException:
        pass  # No retry, kill, new lookup or credential-bearing error output.
    cast(Callable[..., NoReturn], _retain_uncertain_originals)(retained)


def infrastructure_native_access(value):
    """Exact pre-reservation infrastructure GETs, never FD/owner/fence authority.

    The original native infrastructure still validates process/cgroup custody
    and complete Pod/container/DaemonSet bindings at use. This only prevents a
    missing cross-namespace read permission or replaced UID from failing AFTER
    central admission. No name discovery, privilege grant or cached Ready.
    """
    from gpu_platform_evidence.runtime_gpu_infrastructure import declaration

    value = declaration(json.loads(canonical(value)))
    targets: dict[str, dict[str, Any]] = {}
    for member in value["participants"]:
        if member["role"] == "nvidia-persistenced":
            continue  # Original PID1/unit proof, not a Kubernetes object.
        binding = member["binding"]
        namespace = binding["namespace"]
        for group, resource, name, ns, path, uid in (
            (
                "",
                "namespaces",
                namespace,
                "",
                "/api/v1/namespaces/" + namespace,
                binding["namespace_uid"],
            ),
            (
                "",
                "pods",
                binding["pod_name"],
                namespace,
                f"/api/v1/namespaces/{namespace}/pods/{binding['pod_name']}",
                binding["pod_uid"],
            ),
            (
                "apps",
                "daemonsets",
                binding["daemonset_name"],
                namespace,
                f"/apis/apps/v1/namespaces/{namespace}/daemonsets/{binding['daemonset_name']}",
                binding["daemonset_uid"],
            ),
        ):
            attrs = dict(group=group, resource=resource, name=name, verb="get")
            if ns:
                attrs["namespace"] = ns
            candidate = dict(attributes=attrs, uid=uid)
            stage_check(path not in targets or targets[path] == candidate)
            targets[path] = candidate
    checks = [
        dict(attributes=targets[path]["attributes"], allowed=True) for path in sorted(targets)
    ]
    gets = [dict(path=path, uid=targets[path]["uid"]) for path in sorted(targets)]
    namespaces = sorted(
        {
            m["binding"]["namespace"]
            for m in value["participants"]
            if m["role"] != "nvidia-persistenced"
        }
    )
    for namespace in namespaces:
        for group, resource, verb in (
            ("", "pods", "get"),
            ("", "pods", "list"),
            ("", "pods", "watch"),
            ("", "pods/exec", "create"),
            ("", "secrets", "get"),
            ("apps", "daemonsets", "get"),
            ("apps", "daemonsets", "list"),
        ):
            checks.append(
                dict(
                    attributes=dict(group=group, resource=resource, namespace=namespace, verb=verb),
                    allowed=False,
                )
            )
    return checks, gets


class InfrastructureProcessPreparation:
    """Retain original read-only handles BEFORE reserve, never GPU custody.

    The later native owner still constructs its own OriginalGPUInfrastructure
    and independently checks every binding. These handles cannot exempt an FD,
    bind an owner, install a boundary, release a claim or survive reconstruction.
    """

    def __init__(self, value, scope, manager):
        from gpu_platform_agent.runtime_gpu_infrastructure import (
            InfrastructureKernelProcessHandle,
            process_identity,
        )
        from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
        from gpu_platform_agent.systemd_private_manager import thread_namespaces
        from gpu_platform_evidence.runtime_gpu_infrastructure import declaration

        self.pid, self.closed = os.getpid(), False
        self.handles: Any = []
        try:
            stage_check(type(scope) is NodeScope and type(manager) is PrivateSystemdManager)
            self.raw = canonical(declaration(json.loads(canonical(value))))
            stage_check(len(self.raw) <= 65536)  # Same bound as the later native owner.
            stage_check(json.loads(self.raw)["scope"] == asdict(scope))
            stage_check(manager.host and not manager.recovery and manager.plan.scope == scope)
            stage_check(manager.policy.original.pid == 1)
            stage_check(manager.policy.original.boot_id == scope.boot_id)
            self.scope, self.manager, self.namespaces = scope, manager, thread_namespaces()
            self.manager_pin = manager, manager.channel, manager.peer, manager.bus
            stage_check(manager.policy.original.namespaces[1:] == self.namespaces[1:])
            manager._current()
            for member in json.loads(self.raw)["participants"]:
                original = process_identity(member["process"])
                stage_check(original.pid != self.pid)
                process = InfrastructureKernelProcessHandle(original)
                self.handles.append((member["role"], process, None))
                group = CgroupHandle(original.cgroup, CgroupIdentity(**member["cgroup"]))
                self.handles[-1] = member["role"], process, group
            self.handles = tuple(self.handles)
            self.pin = (
                self.pid,
                self.scope,
                self.raw,
                self.manager_pin,
                self.namespaces,
                self.handles,
            )
            self.current()
        except BaseException:
            self.close()  # Only our read-only duplicates, never a service/owner stop.
            raise

    def _local(self):
        from gpu_platform_agent.runtime_gpu_infrastructure import process_identity
        from gpu_platform_agent.runtime_sandbox_kernel import CgroupIdentity
        from gpu_platform_agent.systemd_private_manager import thread_namespaces

        stage_check(type(self) is InfrastructureProcessPreparation)
        stage_check(self.pid == os.getpid() and not self.closed)
        stage_check(
            self.pin
            == (self.pid, self.scope, self.raw, self.manager_pin, self.namespaces, self.handles)
        )
        manager = self.manager
        stage_check(self.manager_pin == (manager, manager.channel, manager.peer, manager.bus))
        stage_check(thread_namespaces() == self.namespaces)
        manager._current()
        for member, (role, process, group) in zip(
            json.loads(self.raw)["participants"], self.handles, strict=True
        ):
            stage_check(role == member["role"])
            stage_check(process.inspect() == process_identity(member["process"]))
            stage_check(group.inspect() == CgroupIdentity(**member["cgroup"]))

    def current(self):
        self._local()
        for member in json.loads(self.raw)["participants"]:
            if member["role"] == "nvidia-persistenced":
                unit = self.manager.gpu_infrastructure_unit()
                self._local()  # Same held handles after original PID1 stream I/O.
                binding, process = member["binding"], member["process"]
                stage_check(
                    unit
                    == dict(
                        Id=binding["unit"],
                        InvocationID=binding["invocation"],
                        ActiveState="active",
                        SubState="running",
                        MainPID=process["pid"],
                        ControlGroup=process["cgroup"],
                    )
                )
        self._local()

    def close(self):
        stage_check(self.pid == os.getpid())
        if self.closed:
            return
        self.closed = True
        failure: BaseException | None = None
        for _, process, group in self.handles:
            for held in (group, process):
                if held is not None:
                    try:
                        held.close()
                    except BaseException as error:
                        if failure is None:
                            failure = error
        if failure is not None:
            raise failure  # No retry; all our read-only handles were attempted.


def review_native_access(upstream, subject, checks, gets):
    """Fresh deny-only reviews on the SAME TLS port, never cached Ready rights."""

    def require(value):
        if not value:
            raise ValueError("OriginalNativeAccessRejected")

    def identity_review():
        value = upstream.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            dict(apiVersion="authentication.k8s.io/v1", kind="SelfSubjectReview"),
        )
        require(
            value.get("apiVersion") == "authentication.k8s.io/v1"
            and value.get("kind") == "SelfSubjectReview"
            and value["status"]["userInfo"]["username"] == subject
        )

    identity_review()
    for check in checks:
        attributes = json.loads(canonical(check["attributes"]))
        expected = canonical(attributes)
        want = check["allowed"]
        require(type(want) is bool)
        value = upstream.request(
            "POST",
            "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
            dict(
                apiVersion="authorization.k8s.io/v1",
                kind="SelfSubjectAccessReview",
                spec=dict(resourceAttributes=attributes),
            ),
        )
        require(canonical(attributes) == expected)
        require(
            value.get("apiVersion") == "authorization.k8s.io/v1"
            and value.get("kind") == "SelfSubjectAccessReview"
        )
        echo = dict(value["spec"]["resourceAttributes"])
        echo.setdefault("group", "")  # Kubernetes omits the empty core group.
        require(canonical(echo) == expected)
        status = value["status"]
        require(status["allowed"] is want and not status.get("evaluationError"))
        require("denied" not in status or type(status["denied"]) is bool)
        require(not (want and status.get("denied")))
    for expected in gets:
        value = upstream.request("GET", expected["path"])
        require(
            value["metadata"]["uid"] == expected["uid"]
            and value["metadata"]["name"] == expected["path"].rsplit("/", 1)[1]
            and not value["metadata"].get("deletionTimestamp")
        )
    identity_review()


def main():
    if sys.flags.optimize:
        raise ValueError("OriginalNativeOptimizedInterpreterRejected")
    v = read_packet(sys.stdin.buffer, 2 * 1024**2)
    assert v is not None
    with credential_stage(v["stage"]) as (fd, expected):
        _main(v, fd, expected)


def selected_primary_socket(value):
    """Keep the original on-disk socket identity separate from the connected FD."""
    from gpu_platform_agent.scoped_runc import path_parts

    if "primary_path_pin" not in value:
        return None
    path = value["primary_endpoint"]
    path_parts(path)
    pin = value["primary_path_pin"]
    stage_check(type(pin) is dict and set(pin) == {"device", "inode", "owner", "group", "mode"})
    stage_check(all(type(n) is int and n >= 0 for n in pin.values()))
    stage_check(pin["inode"] > 0 and pin["owner"] == pin["group"] == 0)
    stage_check(pin["mode"] in (stat.S_IFSOCK | 0o600, stat.S_IFSOCK | 0o660))
    return {"path": path, "pin": dict(pin)}


class RetainedRuntimeHandles:
    """The original kubelet and connected CRI peer for one host invocation."""

    def __init__(self, kubelet, primary, origin, endpoint, socket_pins):
        self.kubelet, self.primary, self.origin = kubelet, primary, origin
        self.endpoint, self.socket_pins = endpoint, socket_pins

    def identities(self):
        stage_check(self.kubelet.inspect() == self.kubelet.original)
        stage_check(primary_pin(self.primary) == self.origin)
        stage_check(primary_socket_pins(self.endpoint) == self.socket_pins)
        return {
            "kubelet": asdict(self.kubelet.original),
            "primary": asdict(self.primary[1].original),
        }


@contextmanager
def original_runtime_handles(original_kubelet, endpoint, boot_id, selection):
    """Hold the selected kubelet and its primary CRI peer for the caller's lifetime."""
    stage_check(original_kubelet.boot_id == boot_id)
    stage_check(original_kubelet.uid == original_kubelet.gid == 0)
    stage_check(original_kubelet.pid not in (1, os.getpid()))
    with ExitStack() as stack:
        kubelet = stack.enter_context(KernelProcessHandle(original_kubelet))
        kubelet.inspect()
        socket_pins = primary_socket_pins(endpoint)
        if selection is not None:
            stage_check({"path": endpoint, "pin": asdict(socket_pins[1])} == selection)
        channel = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        channel.settimeout(5)
        channel.connect(endpoint)
        pid, uid, gid = struct.unpack(
            "3i", channel.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        )
        stage_check(uid == gid == 0 and pid not in (1, os.getpid(), original_kubelet.pid))
        fd = channel.getsockopt(socket.SOL_SOCKET, 77)  # SO_PEERPIDFD
        try:
            peer = stack.enter_context(
                KernelProcessHandle(ShimIdentity.inspect_kernel(pid), kernel_fd=fd)
            )
        finally:
            os.close(fd)
        channel.setblocking(False)
        primary = (channel, peer)
        origin = primary_pin(primary)
        stage_check(peer.original.boot_id == boot_id)
        stage_check(primary_socket_pins(endpoint) == socket_pins)
        kubelet.inspect()
        yield RetainedRuntimeHandles(kubelet, primary, origin, endpoint, socket_pins)


def bootstrap_kubelet_current(kubelet, driver, activation_observed):
    if not activation_observed:
        kubelet.inspect()
        return
    stage_check(driver is not None and driver.activation_attempted)
    driver._activation_owner()


class FreshKubeletPending(ValueError):
    pass


def inspect_fresh_kubelet(path, sha256, boot_id, original):
    candidates = []
    for name in os.listdir("/proc"):
        if not name.isdecimal():
            continue
        try:
            executable = os.readlink(f"/proc/{name}/exe")
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if Path(executable).name == "kubelet":
            candidates.append((int(name), executable))
    if not candidates:
        raise FreshKubeletPending("WaitingForReplacementKubelet")
    stage_check(len(candidates) == 1 and candidates[0][1] == path)
    candidate = ShimIdentity.inspect_kernel(candidates[0][0])
    stage_check(
        candidate.boot_id == boot_id == original.boot_id
        and candidate.uid == candidate.gid == 0
        and candidate.namespaces == original.namespaces
        and candidate.executable_sha256 == sha256
        and candidate != original
    )
    with KernelProcessHandle(candidate) as held:
        stage_check(held.inspect() == candidate)
    return asdict(candidate)


def _main(v, stage_fd, stage_pin, *, journal_type=FirstBootstrapJournal):
    assert hashlib.sha256(v["first_driver_code"].encode()).hexdigest() == v["first_driver_sha256"]
    assert hashlib.sha256(v["driver_probe_code"].encode()).hexdigest() == v["driver_probe_sha256"]
    prepared_image_inputs = first_image_inputs(v)  # Preserve the original first-image rejection.
    if "node_preparation" in v:
        node_preparation_binding(v["node_preparation"])
    prepared_runtime_config = first_runtime_config(v)
    first_bootstrap_transport_inputs(v)  # Still before private writes or host effects.
    infrastructure_checks, infrastructure_gets = infrastructure_native_access(
        v["static"]["infrastructure"]
    )
    stage_check(
        v["static"]["infrastructure"]["scope"]
        == {k: v["target"][k] for k in ("cluster_uid", "node_uid", "boot_id")}
    )
    prefix = Path(v["prefix"])
    stage = Path(v["stage"])
    assert sys.prefix == str(prefix / "python") and os.getuid() == os.getgid() == 0

    def pin(path):
        i = Path(path).lstat()
        return dict(device=i.st_dev, inode=i.st_ino, owner=i.st_uid, mode=i.st_mode)

    assert (
        hashlib.sha256((prefix / "manifest.json").read_bytes()).hexdigest() == v["manifest_sha256"]
        and pin(stage)["owner"] == 0
        and pin(stage)["mode"] == 0o40700
    )
    for path, want in v["source_inputs"]["layout"]["directory_pins"].items():
        assert pin(path) == want
    manager = dict(
        manager_sha256=v["files"]["manager"]["sha256"],
        library=v["manager_library"],
        library_sha256=v["manager_library_sha256"],
    )
    manifest = json.loads((prefix / "manifest.json").read_bytes())
    daemon = dict(
        binary=str(prefix / "bin/containerd"),
        binary_sha256=manifest["files"]["bin/containerd"]["sha256"],
        config=str(prefix / "runtime.toml"),
        config_sha256=manifest["files"]["runtime.toml"]["sha256"],
        prefix=str(prefix),
        prefix_pin=pin(prefix),
        timeout=10,
        execution_profile=NATIVE_IMAGES,
    )
    if "image_store" in v:
        # Explicit independent installer location, not a template rebase or
        # a serialized cache/image/native permission. Existing S1 records it.
        daemon["image_store"] = image_store_request(v["image_store"])
        assert (
            daemon["image_store"]["helper_sha256"]
            == manifest["files"]["bin/containerd-shim-gpu-platform-v1"]["sha256"]
        )
        # The previous daemon can leave runtime metadata in this cache. Apply
        # the same read-only gate as daemon startup before reporting S1, while
        # the original kubelet still owns the node.
        store = daemon["image_store"]
        with opened(store["root"], directory=True) as fd:
            DirectoryPin(**store["root_pin"]).matches(fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            image_store_inventory(store, str(prefix), fd)

    removed_pins = {}

    def write(leaf, data):
        removed_pins[leaf] = stage_write(stage, stage_fd, stage_pin, leaf, data)

    write("bootstrap-ca.pem", bytes.fromhex(v.pop("bootstrap_ca_hex")))
    write("bootstrap.token", v.pop("bootstrap_token").encode())
    decl = declaration(
        dict(
            profile=BOOTSTRAP,
            target=v["target"],
            expected_subject=v["expected_subject"],
            manager=manager,
            daemon=daemon,
            link_pin=v["source_inputs"]["link_pin"],
        )
    )
    startup = dict(
        profile=BOOTSTRAP_STARTUP_PROFILE,
        journal=dict(
            directory=str(prefix / "state/journal/host" / v["attempt_id"]),
            attempt_id=v["attempt_id"],
            host_bootstrap=decl,
        ),
        manager=manager,
        daemon=daemon,
        link_pin=v["source_inputs"]["link_pin"],
        bootstrap_credentials=dict(
            ca_file=str(stage / "bootstrap-ca.pem"),
            token_file=str(stage / "bootstrap.token"),
            connect_address=v["bootstrap_connect_address"],
        ),
        execution=None,
    )
    startup, _ = _startup_inputs(startup)
    document = dict(
        profile=ENVIRONMENT,
        startup=startup,
        cgroup_view=dict(
            boot_id=v["original_manager"]["boot_id"],
            manager_sha256=manager["manager_sha256"],
            namespace=v["original_cgroup_namespace"],
        ),
    )
    write("host-environment.json", canonical(document))
    host_document = json.loads(canonical(document))
    initial = os.stat("/proc/thread-self/ns/cgroup")
    closed = False
    with ExitStack() as stack:
        custody = _Custody(stack)
        for leaf in ("host-environment.json", "bootstrap-ca.pem", "bootstrap.token"):
            custody.retain(str(stage / leaf), 2 * 1024**2)
        startup, _, policy = environment_inputs(document)
        view = enter(startup, policy, admission=True)
        stack.callback(view.__exit__, None, None, None)
        actor = ShimIdentity.inspect_kernel(os.getpid())
        custody.approve(actor)
        validate_execution_envelope(NATIVE_IMAGES)
        required = GPU_ADMISSION_CAPS | execution_capabilities(NATIVE_IMAGES)
        assert all(mask & required == required for mask in capabilities())
        caps = envelope(os.getpid())
        assert (
            caps[b"CapEff"] == caps[b"CapPrm"] == caps[b"CapBnd"] == required
            and caps[b"CapInh"] == caps[b"CapAmb"] == 0
            and caps[b"NoNewPrivs"] == 1
        )
        primary_selection = selected_primary_socket(v)
        handles = stack.enter_context(
            original_runtime_handles(
                identity(v["original_kubelet"]),
                v["primary_endpoint"],
                actor.boot_id,
                primary_selection,
            )
        )
        kubelet, primary, origin = handles.kubelet, handles.primary, handles.origin
        channel, peer = primary
        plan = GPUHostPlan(
            NodeScope(v["target"]["cluster_uid"], v["target"]["node_uid"], v["target"]["boot_id"]),
            v["attempt_id"],
            digest(decl),
            actor,
            identity(v["original_manager"]),
        )
        manager_port = PrivateSystemdManager(
            plan, PrivateManagerPolicy(original=plan.init, **manager)
        )
        stack.callback(manager_port.close)
        native = v["native"]
        runtime = v["user_runtime"]
        write("kube-ca.pem", bytes.fromhex(v.pop("native_ca_hex")))
        custody.retain(str(stage / "kube-ca.pem"), 2 * 1024**2)
        write("kube.token", v.pop("native_token").encode())
        custody.retain(str(stage / "kube.token"), 2 * 1024**2)
        kube = dict(
            server=native["server"],
            connect_address=native["connect_address"],
            ca_file=str(stage / "kube-ca.pem"),
            ca_sha256=native["ca_sha256"],
            token_file=str(stage / "kube.token"),
            cluster_uid=v["target"]["cluster_uid"],
            namespace=runtime["namespace"]["name"],
            namespace_uid=runtime["namespace"]["uid"],
        )
        upstream = KubernetesHTTPS(kube)
        checks = []
        for group, resource, name, namespace, verb, want in [
            ("", "namespaces", "kube-system", "", "get", True),
            ("", "namespaces", kube["namespace"], "", "get", True),
            *[("", "nodes", n["name"], "", "get", True) for n in runtime["nodes"]],
            (
                "node.k8s.io",
                "runtimeclasses",
                runtime["runtime_class"]["object"]["name"],
                "",
                "get",
                True,
            ),
            ("", "pods", "", kube["namespace"], "get", True),
            ("apps", "statefulsets", "", kube["namespace"], "get", True),
            ("leaderworkerset.x-k8s.io", "leaderworkersets", "", kube["namespace"], "get", True),
            ("", "secrets", "", kube["namespace"], "get", False),
            ("", "pods", "", v["target"]["system_namespace"], "create", False),
            ("", "pods", "", kube["namespace"], "create", False),
            ("", "nodes", "not-approved-node", "", "get", False),
            ("", "namespaces", "", "", "list", False),
            ("node.k8s.io", "runtimeclasses", "not-approved-runtime", "", "get", False),
            ("node.k8s.io", "runtimeclasses", "", "", "list", False),
            ("apps", "statefulsets", "", "different-namespace", "get", False),
            ("apps", "statefulsets", "", kube["namespace"], "list", False),
            ("apps", "statefulsets", "", kube["namespace"], "watch", False),
            ("apps", "statefulsets", "", kube["namespace"], "create", False),
            ("apps", "statefulsets", "", kube["namespace"], "update", False),
            ("apps", "statefulsets", "", kube["namespace"], "patch", False),
            ("apps", "statefulsets", "", kube["namespace"], "delete", False),
        ]:
            attrs = dict(group=group, resource=resource, verb=verb)
            if name:
                attrs["name"] = name
            if namespace:
                attrs["namespace"] = namespace
            checks.append(dict(attributes=attrs, allowed=want))
        gets = []
        for path, want in [
            ("/api/v1/namespaces/kube-system", v["target"]["cluster_uid"]),
            ("/api/v1/namespaces/" + kube["namespace"], kube["namespace_uid"]),
            *[(("/api/v1/nodes/" + n["name"]), n["uid"]) for n in runtime["nodes"]],
            (
                "/apis/node.k8s.io/v1/runtimeclasses/" + runtime["runtime_class"]["object"]["name"],
                runtime["runtime_class"]["object"]["uid"],
            ),
        ]:
            gets.append(dict(path=path, uid=want))
        checks.extend(infrastructure_checks)
        gets.extend(infrastructure_gets)
        review_native_access(upstream, v["executor_subject"], checks, gets)
        infrastructure_preparation = InfrastructureProcessPreparation(
            v["static"]["infrastructure"], plan.scope, manager_port
        )
        stack.callback(infrastructure_preparation.close)
        driver = None
        activation_observed = False

        def current():
            custody.current()
            view.current()
            bootstrap_kubelet_current(kubelet, driver, activation_observed)
            assert primary_pin(primary) == origin
            manager_port._current()
            infrastructure_preparation.current()
            assert (
                manager_port.channel is manager_port.original_channel
                and manager_port.peer is manager_port.original_peer
                and manager_port.bus is manager_port.original_bus
            )
            assert (
                upstream.request(
                    "POST",
                    "/apis/authentication.k8s.io/v1/selfsubjectreviews",
                    dict(apiVersion="authentication.k8s.io/v1", kind="SelfSubjectReview"),
                )["status"]["userInfo"]["username"]
                == v["executor_subject"]
            )
            custody.current()

        document = v["template"]
        old = Path(document["prefix"])
        document = json.loads(
            canonical(document)
            .decode()
            .replace(str(old), str(prefix))
            .replace(v["template_stage"], str(stage))
        )
        document["runtime_config_base64"] = base64.b64encode(prepared_runtime_config).decode()
        execution = document["execution"]
        x = v["source_inputs"]
        execution["source"] = x["source_inputs"]["allocation"]["source"]
        write("operator.token", v.pop("operator_token").encode())
        custody.retain(str(stage / "operator.token"), 2 * 1024**2)
        execution["permission"] = execution["source"]["transport"] | dict(
            token_file=str(stage / "operator.token")
        )
        execution["kubernetes"] = kube
        execution["caller"] = v["caller"] | dict(
            shim_namespaces=[list(n) for n in actor.namespaces]
        )
        execution["infrastructure"] = v["static"]["infrastructure"]
        execution["gpu"]["mapping"] = v["static"]["GPU_mapping"]
        execution["allocation_plan"]["allocation_id"] = str(uuid4())
        execution = bind_original_assets(execution, x)
        execution = bind_original_release_sources(execution, x["source_inputs"])
        stage_check(not ({"observation_tls", "operating_tls"} <= v.keys()))
        operating_enabled = "operating_tls" in v
        execution, observation_client, observation = bind_original_observation(
            execution,
            v.pop("observation_tls", None),
            stage=stage,
            write=write,
            stack=stack,
            custody=custody,
            current=current,
        )
        if operating_enabled:
            execution, observation_client, observation = bind_original_operating(
                execution,
                v.pop("operating_tls"),
                stage=stage,
                write=write,
                stack=stack,
                custody=custody,
                current=current,
            )
        document["execution"] = execution
        native_root = prefix / "state/native-runc"
        with opened(str(native_root), directory=True) as existing:
            i = os.fstat(existing)
            assert (
                stat.S_ISDIR(i.st_mode)
                and i.st_uid == i.st_gid == 0
                and stat.S_IMODE(i.st_mode) == 0o700
                and not os.listdir(existing)
            )
            # Empty directory pin is independently re-read now, not former owner custody.
            DirectoryPin(**v["independent_native_root_pin"]).matches(existing)
        execution["native"]["root"] = str(native_root)
        execution["native"]["root_pin"] = pin(native_root)

        def layout(kind):
            d = prefix / "state" / kind
            paths = dict(
                directory=str(d / "ports"),
                source_root=str(d / "sources"),
                launch_root=str(d / "launches"),
                bundle_root=str(d / "bundles"),
            )
            return paths | {n + "_pin": x["layout"]["directory_pins"][p] for n, p in paths.items()}

        for kind in ["sandbox", "gpu"]:
            execution[kind]["layout"] = layout(kind)
            execution[kind]["journal_directory"] = str(prefix / "state/journal" / kind)
        execution["network"]["directory_pin"] = x["layout"]["directory_pins"][
            execution["network"]["directory"]
        ]
        execution["rpc"]["parent_pin"] = x["layout"]["directory_pins"][str(prefix / "state")]
        for name in ["sandbox_config", "create_config"]:
            document[name]["linux"]["resources"] = {}
        document = prepare_resource_template(document, v["resources"]["independent_facts"])
        facts = v["kubelet_facts"] | dict(
            run_as_user=runtime["run_as_user"],
            run_as_group=runtime["run_as_group"],
            namespace=runtime["namespace"]["name"],
        )
        document = rebuild_original_kubelet_template(document, facts)
        assert (
            prepare_template(document) == document
            and "member_selector" not in document["execution"]
            and "pod_name" not in document["execution"]["rpc"]
        )
        write("prepared-template.json", canonical(document))
        originals = dict(
            actor=asdict(actor),
            init=asdict(plan.init),
            **handles.identities(),
            startup=startup,
            prepared_template=document,
            prepared_template_sha256=digest(document),
            native_root=dict(path=str(native_root), pin=pin(native_root)),
            executor_subject=v["executor_subject"],
            native_kubernetes=kube,
            SSAR=checks,
            GETs=gets,
            stage=str(stage),
        )

        if primary_selection is not None:
            originals["primary_socket"] = primary_selection

        probe_code = v.pop("driver_probe_code")
        probe_namespace: dict[str, Any] = {
            "__name__": "trusted_first_driver_probe",
            "__committed_probe_code__": probe_code,
        }
        exec(compile(probe_code, "<committed-driver-probe>", "exec"), probe_namespace)
        originals["driver_api_preflight"] = probe_namespace["probe_template"](
            document,
            {k: v["target"][k] for k in ("cluster_uid", "node_uid", "boot_id")},
            current,
        )
        bootstrap_journal = journal_type.for_preparation(
            startup["journal"],
            digest(startup),
            DirectoryPin(
                **v["source_inputs"]["layout"]["directory_pins"][str(prefix / "state/journal/host")]
            ),
            current,
            node_preparation=v.get("node_preparation"),
            current_runtime=handles.identities,
        )
        stack.callback(bootstrap_journal.close)
        originals["bootstrap_journal"] = bootstrap_journal.receipt()

        """Trusted same-original installer operations, not an authority protocol.
     
     Embedded INSIDE the original569 startup frame before it leaves the ExitStack.
     All actual effects delegate to committed573 and installed570 primitives. No
     credential/FD adoption, retries, release/accounting or new process discovery.
     """
        import copy

        from gpu_platform_agent.runtime_gpu_host_bootstrap import OriginalGPUNodeBootstrap
        from gpu_platform_agent.runtime_kubelet_command import (
            WHOLE_BOUND_PROFILE,
            _retain_uncertain_originals,
        )
        from gpu_platform_agent.runtime_kubelet_route import HOST, prepare
        from gpu_platform_agent.runtime_member_compile import complete_template

        # Names below are the SAME original native startup frame's objects, not metadata
        # loaded from a previous PID/session. This file is embedded, never standalone.
        driver_namespace: dict[str, Any] = {"__name__": "trusted_first_installer573"}
        exec(
            compile(v.pop("first_driver_code"), "<committed-first-driver573>", "exec"),
            driver_namespace,
        )
        Driver = driver_namespace["OriginalFirstKubelet"]
        listener = str(prefix / "state" / ("k-" + UUID(v["attempt_id"]).hex[:16] + ".sock"))
        route_directory = original_route_directory(HOST, v["attempt_id"])
        normal = OriginalGPUNodeBootstrap(decl, startup["bootstrap_credentials"])
        normal.current()
        current()
        prepare(
            route_directory,
            HOST,
            v["route_expected"],
            "unix://" + listener,
            **dict(
                cluster_uid=v["target"]["cluster_uid"],
                node_uid=v["target"]["node_uid"],
                boot_id=v["target"]["boot_id"],
            ),
        )
        normal.current()
        current()
        from gpu_platform_agent.runtime_kubelet_manager import OriginalInstallerInputLifetime

        input_lifetime = stack.enter_context(
            OriginalInstallerInputLifetime(sys.stdin.buffer.fileno())
        )  # Same borrowed pipe/socket, no packet read, before bind/activation/frontend.
        bind_attempted = False
        restored = False
        originals["route_directory"] = str(route_directory)
        originals["listener_path"] = listener
        originals["original_route_prepared_before_reserve"] = True
        from gpu_platform_agent.runtime_native_fd_keeper import keeper_paths

        publication_path = str(prefix / "state" / ("p-" + UUID(v["attempt_id"]).hex[:16] + ".sock"))
        originals["planned_native_keeper_receipt_path"] = keeper_paths(publication_path)[1]
        from gpu_platform_agent.runtime_kubelet_images import PreparedKubeletChild

        assert (
            prepared_image_inputs["sandbox"]["archive"] == execution["sandbox"]["archive"]
            and prepared_image_inputs["sandbox"]["reference"] == execution["sandbox"]["reference"]
            and prepared_image_inputs["application"]["archive"] == execution["gpu"]["archive"]
        )
        image_child = PreparedKubeletChild(prepared_image_inputs)
        stack.callback(image_child.close)  # Retain BEFORE spawn/image IO/ready loss.
        input_lifetime.bind_preparation(image_child)
        image_child.prepare(report_images=True)
        originals["prepared_images"] = json.loads(image_child.original_measurements())
        if "node_preparation" in v:
            originals["node_preparation"] = node_preparation_binding(
                v["node_preparation"], measurements=originals["prepared_images"]
            )
        normal.current()  # Full image IO may outlast the original bootstrap check.
        current()
        input_lifetime.current()
        originals["original_child_images_prepared_before_reserve"] = True

        def answer(operation, **result):
            # Even a successful normal Ready/closed frame is not GPU return/settlement.
            print(
                json.dumps(
                    dict(
                        event="OriginalFirstInstaller",
                        operation=operation,
                        **result,
                        authority=False,
                    )
                ),
                flush=True,
            )

        sys.stdout.buffer.write(bootstrap_journal.first_ready(originals))
        sys.stdout.buffer.flush()
        try:
            while True:
                command = None
                try:
                    command = read_packet(sys.stdin.buffer, 32768)
                    if command is None:
                        break
                    op = command["operation"]
                    assert set(command) == (
                        {"operation", "member"}
                        if op == "bind"
                        else {"operation", "request"}
                        if op in {"observation", "operating", "observer-read"}
                        else {"operation", "identity"}
                        if op in {"start", "restore", "restore-ready"}
                        else {"operation", "capability", "flush"}
                        | (
                            {"committed_prefix_only"}
                            if "committed_prefix_only" in command
                            else set()
                        )
                        if op == "recover-raw"
                        else {"operation"}
                    )
                    if op == "read-s1":
                        assert (
                            not bind_attempted and driver is None and not image_child.run_attempted
                        )
                        normal.current()
                        input_lifetime.current()
                        image_child.check_images()
                        sys.stdout.buffer.write(bootstrap_journal.read_first_ready())
                        sys.stdout.buffer.flush()
                    elif op == "poll":
                        infrastructure_preparation.current()
                        if not image_child.run_attempted:
                            image_child.check_images()
                        if driver is None or not driver.activation_attempted:
                            normal.current()
                        review_native_access(upstream, v["executor_subject"], checks, gets)
                        custody.current()
                        view.current()
                        manager_port._current()
                        assert primary_pin(primary) == origin
                        if driver is None or not driver.activation_attempted:
                            kubelet.inspect()
                        bootstrap_journal.current(
                            require_empty=not bool(driver and driver.activation_attempted)
                        )
                        if driver is None or not driver.activation_attempted:
                            normal.current()
                        answer(
                            op,
                            activation_attempted=bool(driver and driver.activation_attempted),
                            frontend_attempted=bool(driver and driver.start_attempted),
                        )
                    elif op == "bind":
                        infrastructure_preparation.current()
                        assert driver is None and not bind_attempted
                        bind_attempted = True
                        execution = complete_template(document, command["member"])
                        host = copy.deepcopy(host_document)
                        host["startup"]["execution"] = execution
                        raw = dict(
                            profile=WHOLE_BOUND_PROFILE,
                            startup=host,
                            actor=asdict(actor),
                            kubelet=dict(identity=asdict(kubelet.original)),
                            listener=dict(path=listener, parent_pin=pin(prefix / "state")),
                            frontend=dict(
                                binary=v["files"]["frontend"]["path"],
                                binary_sha256=v["files"]["frontend"]["sha256"],
                                timeout=10,
                            ),
                            primary=dict(
                                fd=channel.fileno(),
                                peer_fd=peer.fd,
                                identity=asdict(peer.original),
                                descriptor_pin=dict(
                                    device=os.fstat(channel.fileno()).st_dev,
                                    inode=os.fstat(channel.fileno()).st_ino,
                                    mode=os.fstat(channel.fileno()).st_mode,
                                ),
                            ),
                        )
                        driver = Driver(
                            raw,
                            custody,
                            kubelet=kubelet,
                            primary=primary,
                            route_directory=route_directory,
                            activation_file=str(
                                prefix / "state" / ("a-" + UUID(v["attempt_id"]).hex[:16] + ".json")
                            ),
                            publication_path=publication_path,
                            child_inputs_file=str(
                                prefix / "state" / ("c-" + UUID(v["attempt_id"]).hex[:16] + ".json")
                            ),
                            original_s1=bootstrap_journal.reader,
                            input_lifetime=input_lifetime,
                            image_child=image_child,
                        )
                        answer(op, actual_member_current_resolved=True, host_effect_attempted=False)
                    elif op == "activate":
                        assert driver is not None
                        bootstrap_journal.current(require_empty=True)
                        answer(op, **activate_original(driver))
                    elif op == "observe-activation":
                        assert driver is not None
                        deadline = time.monotonic() + 5
                        transition = driver.observe_activation()
                        while (
                            not transition["original_process_exited"]
                            and time.monotonic() < deadline
                        ):
                            time.sleep(0.1)
                            transition = driver.observe_activation()
                        if transition["original_process_exited"] is True:
                            activation_observed = True
                        answer(op, transition=transition)
                    elif op == "observer-read":
                        custody.current()
                        manager_port._current()
                        assert primary_pin(primary) == origin
                        module = {
                            "__name__": "installed_observer_reader",
                            "__package__": "embedded",
                        }
                        code = v["observer_reader_code"]
                        assert (
                            hashlib.sha256(code.encode()).hexdigest() == v["observer_reader_sha256"]
                        )
                        exec(compile(code, "<installed-observer-reader>", "exec"), module)
                        source = execution.get("operating_release", {}).get("source", {})
                        result = module["relay_observer_read"](
                            command["request"],
                            v["target"],
                            prefix,
                            v["manifest_sha256"],
                            source.get("transport"),
                            module["read_original_files"],
                            module["inspect_prefix"],
                        )
                        custody.current()
                        manager_port._current()
                        assert primary_pin(primary) == origin
                        answer(op, result=result)
                    elif op == "fresh-kubelet":
                        stage_check(driver is not None and activation_observed)
                        custody.current()
                        manager_port._current()
                        original = v["files"]["original_kubelet_binary"]
                        deadline = time.monotonic() + 8
                        while True:
                            try:
                                fresh = inspect_fresh_kubelet(
                                    original["path"],
                                    original["sha256"],
                                    v["target"]["boot_id"],
                                    kubelet.original,
                                )
                                break
                            except FreshKubeletPending:
                                if time.monotonic() >= deadline:
                                    raise
                                custody.current()
                                manager_port._current()
                                time.sleep(0.1)
                        answer(op, identity=fresh)
                    elif op == "start":
                        assert driver is not None
                        held = stack.enter_context(
                            KernelProcessHandle(identity(command["identity"]))
                        )
                        answer(
                            op,
                            original_FD_metadata=metadata_summary(driver.start(held)),
                            native_ready=False,
                        )
                    elif op == "observe-frontend":
                        assert driver is not None
                        answer(op, original_child_exited=driver.observe_frontend())
                    elif op == "observation":
                        assert driver is not None and driver.start_attempted
                        assert observation_client is not None and observation is not None

                        def observation_current(original_driver=driver):
                            # Owned live frame, not the old kubelet/NewAdmission
                            # bootstrap after checked route activation.
                            review_native_access(upstream, v["executor_subject"], checks, gets)
                            custody.current()
                            view.current()
                            manager_port._current()
                            assert primary_pin(primary) == origin
                            assert (
                                original_driver.manager is not None
                                and not original_driver.manager.observe()
                            )
                            original_driver.manager.current()
                            observation.current()

                        answer(
                            op,
                            **dispatch_original_observation(
                                observation_client, command["request"], observation_current
                            ),
                        )
                    elif op == "operating":
                        assert operating_enabled and driver is not None and driver.start_attempted
                        assert observation_client is not None and observation is not None

                        def operating_current(original_driver=driver):
                            review_native_access(upstream, v["executor_subject"], checks, gets)
                            custody.current()
                            view.current()
                            manager_port._current()
                            assert primary_pin(primary) == origin
                            assert original_driver.manager is not None
                            assert not original_driver.manager.observe()
                            original_driver.manager.current()
                            observation.current()

                        answer(
                            op,
                            **dispatch_original_operating(
                                observation_client, command["request"], operating_current
                            ),
                        )
                    elif op == "stop":
                        assert driver is not None
                        exited = driver.stop_frontend()
                        if not exited:
                            exited = driver.observe_frontend(milliseconds=5000)
                        stage_check(exited)
                        answer(op, original_child_exited=True)
                    elif op == "cleanup-original":
                        assert driver is not None
                        answer(op, cleanup=driver.cleanup_original())
                    elif op == "recover-raw":
                        from gpu_platform_agent.runtime_allocation_raw import recovery_options

                        assert driver is not None
                        answer(
                            op,
                            recovery=driver.recover_original_raw(
                                **recovery_options(
                                    capability=command["capability"],
                                    flush=command["flush"],
                                    committed_prefix_only=command.get(
                                        "committed_prefix_only", False
                                    ),
                                )
                            ),
                        )
                    elif op == "restore":
                        assert driver is not None
                        held = stack.enter_context(
                            KernelProcessHandle(identity(command["identity"]))
                        )
                        answer(op, transition=driver.restore(held))
                    elif op == "restore-route":
                        assert driver is not None and activation_observed
                        answer(op, route=driver.retire_stopped_route())
                    elif op == "retire-route":
                        assert driver is not None and activation_observed
                        answer(op, route=driver.retire_unstarted_route())
                    elif op == "restore-ready":
                        assert driver is not None
                        held = stack.enter_context(
                            KernelProcessHandle(identity(command["identity"]))
                        )
                        result = driver.restored_ready(normal, held)
                        restored = True
                        answer(op, transition=result)
                    elif op == "close":
                        if driver is not None:
                            driver.close()
                        closed = True
                        answer(
                            op,
                            original_frame_closed=True,
                            restored_ready_checked=restored,
                            no_runtime_attempt=not (driver and driver.activation_attempted),
                        )
                        break
                    else:
                        raise ValueError("UnknownOriginalInstallerOperation")
                except BaseException as error:
                    # Denied/lost operation does not discard this exact frame, reset an
                    # attempt, release anything, or authorize a new installer/UID.
                    try:
                        answer(
                            command.get("operation", "invalid")
                            if isinstance(command, dict)
                            else "invalid",
                            failed=True,
                            same_originals_retained=True,
                            failure_diagnostic=failure_diagnostic(error),
                        )
                    except BaseException:
                        pass
            if not closed and driver is not None and driver.activation_attempted:
                _retain_after_input_loss(driver, (driver, manager_port, view, custody, stack))
            if not closed:
                raise RuntimeError("OriginalInstallerInputLostBeforeClose")
        except BaseException:
            if driver is not None and driver.activation_attempted:
                _retain_uncertain_originals((driver, manager_port, view, custody, stack))
            raise

    restored_namespace = os.stat("/proc/thread-self/ns/cgroup")
    assert (restored_namespace.st_dev, restored_namespace.st_ino) == (
        initial.st_dev,
        initial.st_ino,
    )
    for leaf, want in removed_pins.items():
        stage_current(stage, stage_fd, stage_pin)
        path = stage / leaf
        assert (
            pin(path) == want["pin"]
            and hashlib.sha256(path.read_bytes()).hexdigest() == want["sha256"]
        )
        os.unlink(leaf, dir_fd=stage_fd)
    print(
        json.dumps(
            dict(
                event="NativeExecutionCredentialsClosed",
                original_FDs_closed=True,
                original_namespace_restored=True,
                bootstrap_journal_prepared=True,
                no_runtime_attempt=not (driver and driver.activation_attempted),
                # This terminal path always follows durable S1 preparation.
                # Closing FDs or never starting the frontend cannot undo that history.
                no_S1_or_GPU_effects=False,
                normal_route_restoration_checked=restored,
                private_credentials_removed=True,
                native_root_preserved=True,
                authority=False,
            )
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
