"""Install independently pinned offline inputs; never create source/native rights.

Bootstrap uses only the standard library. The existing release/image verifiers
run in the freshly installed environment, never the old image/developer site.
Existing or partial installations are retained and never adopted or overwritten.
CLI writes only the dedicated prefix; no daemon spawn, host configuration,
credentials, journal, allocation/fence or accounting effects. The explicit
prepare-native-keys command creates only two original private native journal
signing inputs, never a source/credential rotation or execution authority.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import struct
import subprocess
import sys
import tarfile
import tomllib
from contextlib import ExitStack, contextmanager
from pathlib import Path

PREFIX = Path("/var/lib/gpu-platform/runtime-pilot")
PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v1"
FRESH_PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v2"
FRESH_PREFIX = Path("/var/lib/gpu-platform/runtime-pilot-v0416")
READY_PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v3"
READY_PREFIX = Path("/var/lib/gpu-platform/runtime-pilot-v0416-ready")
CONTENT_PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v4"
FRONTEND_PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v5"
WHOLE_FRONTEND_PROFILE = "gpu-platform-runtime-pilot-offline-input-capsule/v6"
WHOLE_PAIR_PROFILE = "gpu-platform-original-runtime-build-pair/v3"
PACKAGE_MODULES = (
    "gpu_platform_agent",
    "gpu_platform_cli",
    "gpu_platform_client",
    "gpu_platform_contracts",
    "gpu_platform_evidence",
    "gpu_platform",
    "gpu_platform_sdk",
)
LEGACY_WHOLE_NATIVE_INPUTS = tuple(
    "packages/agent/native/" + name
    for name in (
        "internal/kubeletbridge/main.go",
        "internal/kubeletbridge/routed.go",
        "internal/kubeletbridge/events.go",
        "internal/kubeletbridge/primary_relay.go",
        "internal/controlfixture/main.go",
        "cmd/containerd-shim-gpu-platform-v1/main.go",
        "go.mod",
        "go.sum",
        "daemonport/local_linux.go",
        "daemonport/member.go",
        "daemonport/build.sum",
        "daemonport/build.mod",
        "daemonport/sandbox_member.go",
        "daemonport/source.go",
        "daemonport/original_member.go",
        "daemonport/endpoint.go",
        "scopedshim/group.go",
        "scopedshim/plugin.go",
        "installed/transport_linux.go",
        "installed/client_linux.go",
        "installed/record_linux.go",
        "creatorport/custody_linux.go",
        "ociproducer/original_user.go",
        "ociproducer/original_network.go",
        "ociproducer/installed.go",
        "ociproducer/transport.go",
        "ociproducer/build.sum",
        "ociproducer/build.mod",
        "ociproducer/sandbox.go",
        "ociproducer/original_image.go",
        "ociproducer/internal/transportfixture/main.go",
        "crihook/native.go",
        "crihook/group.go",
        "crihook/launch.go",
        "crihook/precreate.go",
        "crihook/control.go",
        "crihook/original_create.go",
        "crihook/message.go",
    )
)
WHOLE_NATIVE_INPUTS = LEGACY_WHOLE_NATIVE_INPUTS + (
    "packages/agent/native/imagecache/cache_linux.go",
)
LEGACY_WHOLE_REQUIRED_PAYLOAD = tuple(
    "gpu_platform_agent/" + name + ".py"
    for name in (
        "runtime_kubelet_frontend",
        "runtime_kubelet_command",
        "runtime_kubelet_ingress",
        "runtime_kubelet_queries",
        "runtime_kubelet_owned",
        "runtime_kubelet_outcome",
        "runtime_kubelet_domains",
        "runtime_kubelet_packet",
        "runtime_kubelet_events",
        "runtime_gpu_host_execution",
        "runtime_gpu_host_runtime",
    )
) + tuple(
    "gpu_platform_evidence/" + name
    for name in (
        "runtime_cri_wire.py",
        "runtime_cri_queries.py",
        "runtime_cri_domains.py",
        "runtime_cri_packets.py",
        "runtime_cri_views.py",
        "runtime_cri_events.py",
        "proto/cri/api.pb",
    )
)
WHOLE_REQUIRED_PAYLOAD = LEGACY_WHOLE_REQUIRED_PAYLOAD + tuple(
    "gpu_platform_agent/" + name + ".py"
    for name in ("runtime_image", "runtime_image_prepare", "runtime_image_cache")
)
FRONTEND_MODULES = tuple(
    "gpu_platform_agent/" + name + ".py"
    for name in (
        "runtime_kubelet_frontend",
        "runtime_kubelet_command",
        "runtime_kubelet_ingress",
        "runtime_kubelet_queries",
        "runtime_kubelet_owned",
        "runtime_kubelet_outcome",
        "runtime_gpu_host_execution",
        "runtime_gpu_host_runtime",
    )
)
FRONTEND_BINARY = "gpu-platform-kubelet-frontend"
RUNTIME = "io.containerd.gpu-platform.v1"
LIMIT = 1024 * 1024 * 1024
SHA = re.compile(r"[a-f0-9]{64}\Z")


class InstallationError(ValueError):
    def __init__(self):
        super().__init__("RuntimePilotInstallationRejected")


def check(value):
    if not value:
        raise InstallationError()


def source_payload(project_root):
    """The existing seven-package source walk, shared by wheel and pair checks.

    All package data, not an import-discovery authority or a new verifier.
    Build cache bytecode is excluded exactly as in the original release check.
    """
    source = {}
    for module in PACKAGE_MODULES:
        matches = list((Path(project_root) / "packages").glob("*/src/" + module))
        if len(matches) != 1 or matches[0].is_symlink():
            raise ValueError("release runtime source is unavailable")
        for path in sorted(matches[0].rglob("*")):
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if path.is_symlink():
                raise ValueError("release runtime source is not regular")
            if path.is_dir():
                continue
            if not path.is_file():
                raise ValueError("release runtime source is not regular")
            source[path.relative_to(matches[0].parent).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return source


def whole_frontend_inputs(inputs):
    """Closed v6 same-release inputs; metadata only, never runtime permission."""
    check(type(inputs) is dict and set(inputs) == {"native_sha256", "package_payload_sha256"})
    native, payload = inputs["native_sha256"], inputs["package_payload_sha256"]
    check(type(payload) is dict)
    # Same v6 wire layout, TWO exact release source closures. Preserve old
    # capsules; never accept a current cache entrypoint with its native/Python
    # implementation omitted, or an arbitrary extra native file.
    cache = "gpu_platform_agent/runtime_image_cache.py" in payload
    expected = WHOLE_NATIVE_INPUTS if cache else LEGACY_WHOLE_NATIVE_INPUTS
    required = WHOLE_REQUIRED_PAYLOAD if cache else LEGACY_WHOLE_REQUIRED_PAYLOAD
    check(type(native) is dict and set(native) == set(expected))
    check(set(required) <= set(payload))
    check({n.split("/", 1)[0] for n in payload} == set(PACKAGE_MODULES))
    for mapping in (native, payload):
        for name, digest in mapping.items():
            check(type(name) is str and all(p not in {"", ".", ".."} for p in name.split("/")))
            check(type(digest) is str and SHA.fullmatch(digest))
    raw = json.dumps(inputs, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(raw).hexdigest()


def dependency_target(manifest, architecture):
    """CPython3.12 Linux GNU wheel tags, not host execution or a second issuer.

    Read the existing hash-pinned wheel manifest. Return the minimum glibc
    needed by a compatible tag for every file; native host checks follow.
    No development packaging dependency in the standalone bootstrap.
    """
    check(architecture in {"amd64", "arm64"})
    machine = {"amd64": "x86_64", "arm64": "aarch64"}[architecture]
    check(type(manifest) is dict and set(manifest) == {"contract", "packages"})
    check(manifest["contract"] == "gpu-platform-dependency-wheel-set/v1")
    packages = manifest["packages"]
    check(type(packages) is dict and bool(packages))
    minimum = (2, 0)
    for item in packages.values():
        check(type(item) is dict and set(item) == {"version", "filename", "sha256"})
        check(type(item["version"]) is str and bool(item["version"]))
        check(type(item["sha256"]) is str and SHA.fullmatch(item["sha256"]))
        name = item["filename"]
        check(type(name) is str and name.endswith(".whl") and "/" not in name)
        parts = name[:-4].rsplit("-", 3)
        check(len(parts) == 4 and all(parts))
        _distribution, python, abi, platforms = parts
        compatible = []
        for py in python.split("."):
            for tag in abi.split("."):
                pure = tag == "none" and (
                    py == "cp312" or re.fullmatch(r"py3(?:[0-9]|1[0-2])?", py)
                )
                native = (py == "cp312" and tag in {"cp312", "none"}) or (
                    tag == "abi3" and re.fullmatch(r"cp3(?:[2-9]|1[0-2])", py)
                )
                for platform_tag in platforms.split("."):
                    if platform_tag == "any" and pure:
                        compatible.append((2, 0))
                    elif pure or native:
                        match = re.fullmatch(
                            r"manylinux_([0-9]+)_([0-9]+)_" + machine, platform_tag
                        )
                        if match and match[1] == "2":
                            compatible.append((2, int(match[2])))
                        aliases = {"manylinux2014": (2, 17)}
                        if architecture == "amd64":
                            aliases.update({"manylinux1": (2, 5), "manylinux2010": (2, 12)})
                        for alias, floor in aliases.items():
                            if platform_tag == alias + "_" + machine:
                                compatible.append(floor)
        check(bool(compatible))
        minimum = max(minimum, min(compatible))
    return minimum


def host_manifest_compatible(manifest):
    host_compatible(manifest["architecture"])
    if manifest["contract"] == WHOLE_FRONTEND_PROFILE:
        floor = dependency_target(manifest["dependency_wheel_manifest"], manifest["architecture"])
        libc, version = platform.libc_ver()
        match = re.fullmatch(r"([0-9]+)\.([0-9]+)(?:\.[0-9]+)*", version)
        check(libc == "glibc" and match is not None)
        assert match is not None
        check((int(match[1]), int(match[2])) >= floor)


def frontend_elf(raw, architecture):
    """ELF64 little-endian target check, never semantic/execution authority."""
    check(type(raw) is bytes and len(raw) >= 64)
    check(raw[:7] == b"\x7fELF\x02\x01\x01")
    check(architecture in {"amd64", "arm64"})
    kind, machine, version = struct.unpack_from("<HHI", raw, 16)
    check(kind in {2, 3} and machine == {"amd64": 62, "arm64": 183}[architecture] and version == 1)


def unique(pairs):
    value = {}
    for name, item in pairs:
        check(name not in value)
        value[name] = item
    return value


def installation_prefix(manifest):
    """Closed deployment destinations, not caller-selected host paths."""
    if manifest["contract"] == PROFILE:
        check("installation_prefix" not in manifest)
        return PREFIX
    if manifest["contract"] in {CONTENT_PROFILE, FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE}:
        payload = manifest["package_payload"]
        check(type(payload) is dict and bool(payload))
        for name, value in payload.items():
            check(type(name) is str and name and not name.startswith("/"))
            check(all(p not in {"", ".", ".."} for p in name.split("/")))
            check(type(value) is str and SHA.fullmatch(value))
        raw = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
        ).encode()
        expected = hashlib.sha256(raw).hexdigest()
        check(manifest["source_payload_sha256"] == expected)
        prefix = content_prefix(expected)
        check(manifest["installation_prefix"] == str(prefix))
        return prefix
    prefixes = {FRESH_PROFILE: FRESH_PREFIX, READY_PROFILE: READY_PREFIX}
    check(manifest["contract"] in prefixes)
    prefix = prefixes[manifest["contract"]]
    check(manifest["installation_prefix"] == str(prefix))
    return prefix


def content_prefix(source_payload_sha256):
    """One fixed parent and payload-addressed leaf; never an arbitrary path."""
    check(type(source_payload_sha256) is str and SHA.fullmatch(source_payload_sha256))
    # Keep original Unix socket paths within Linux sun_path. The complete
    # digest remains bound in the manifest; a colliding/existing leaf is never
    # adopted, overwritten or retried, including a different full digest.
    return Path("/var/lib/gpu-platform/runtime-pilot-" + source_payload_sha256[:32])


def runtime_config_policy(raw, image_reference, prefix):
    check(
        prefix in {PREFIX, FRESH_PREFIX, READY_PREFIX}
        or re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", str(prefix))
    )
    prefix = str(prefix)
    value = tomllib.loads(raw.decode())
    check(value["version"] == 3)
    check(value["root"] == prefix + "/root" and value["state"] == prefix + "/state")
    check(value["grpc"]["address"] == prefix + "/state/containerd.sock")
    check(not value["grpc"].get("tcp_address"))
    check(not value.get("debug", {}).get("address"))
    check(value.get("imports", []) == [])
    check("io.containerd.nri.v1.nri" in value["disabled_plugins"])
    check(not value.get("metrics", {}).get("address"))
    if prefix != str(PREFIX):
        check(value["ttrpc"]["address"] == prefix + "/state/containerd.ttrpc")
        for listener in (value["grpc"], value["ttrpc"]):
            check(all(type(listener[k]) is int and listener[k] == 0 for k in ("uid", "gid")))
    plugins = value["plugins"]
    images = plugins["io.containerd.cri.v1.images"]
    check(images["pinned_images"]["sandbox"] == image_reference)
    check(images["snapshotter"] == "native")
    runtime = plugins["io.containerd.cri.v1.runtime"]
    check(runtime["netns_mounts_under_state_dir"] is True)
    check(runtime["cni"]["conf_dir"] == prefix + "/cni/conf")
    check(runtime["cni"]["bin_dirs"] == [prefix + "/cni/bin"])
    table = runtime["containerd"]
    check(table["default_runtime_name"] == "gpu-platform")
    handlers = set(table["runtimes"])
    check(handlers in ({"gpu-platform", "runc"}, {"gpu-platform", "runc", "gpu-platform-scoped"}))
    if "gpu-platform-scoped" in handlers:
        # Fixed alias only, never another native backend or option envelope.
        check(
            json.dumps(
                table["runtimes"]["gpu-platform-scoped"], sort_keys=True, separators=(",", ":")
            )
            == json.dumps(table["runtimes"]["gpu-platform"], sort_keys=True, separators=(",", ":"))
        )
    expected = {
        "BinaryName": prefix + "/python/bin/gpu-platform-runtime-cri",
        "Root": prefix + "/native",
        "SystemdCgroup": False,
        "NoNewKeyring": True,
        "NoPivotRoot": True,
        "IoUid": 0,
        "IoGid": 0,
    }
    for row in table["runtimes"].values():
        check(row["runtime_type"] == RUNTIME and row["sandboxer"] == "podsandbox")
        check(row["runtime_path"] == prefix + "/bin/containerd-shim-gpu-platform-v1")
        check(row["snapshotter"] == "native")
        # Canonical JSON distinguishes bool/int; preserve the original policy.
        check(
            json.dumps(row["options"], sort_keys=True, separators=(",", ":"))
            == json.dumps(expected, sort_keys=True, separators=(",", ":"))
        )


def identity(info):
    return (
        info.st_dev,
        info.st_ino,
        info.st_uid,
        info.st_gid,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


@contextmanager
def directory(path):
    path = str(path)
    check(path.startswith("/") and "\x00" not in path)
    parts = path.split("/")[1:]
    check(parts and all(p not in {"", ".", ".."} for p in parts))
    with ExitStack() as stack:
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        stack.callback(os.close, fd)
        for index, part in enumerate(parts):
            fd = os.open(
                part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd
            )
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            sticky = index == 0 and part == "tmp" and stat.S_IMODE(info.st_mode) == 0o1777
            check(info.st_uid in {0, os.geteuid()} or sticky)
            check(not info.st_mode & 0o022 or sticky)
        yield fd


@contextmanager
def regular(path):
    path = Path(path)
    with ExitStack() as stack, directory(path.parent) as parent:
        pin = os.open(path.name, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
        stack.callback(os.close, pin)
        check(stat.S_ISREG(os.fstat(pin).st_mode))
        fd = os.open(f"/proc/self/fd/{pin}", os.O_RDONLY | os.O_CLOEXEC)
        stack.callback(os.close, fd)
        check(identity(os.fstat(pin)) == identity(os.fstat(fd)))
        info = os.fstat(fd)
        check(
            stat.S_ISREG(info.st_mode)
            and not info.st_mode & 0o022
            and info.st_uid in {0, os.geteuid()}
        )
        check(info.st_nlink == 1 and 0 < info.st_size <= LIMIT)
        yield fd


def read_entry(archive, name):
    stream = archive.extractfile(name)
    check(stream is not None)
    return stream.read()


def digest(fd):
    before = identity(os.fstat(fd))
    os.lseek(fd, 0, os.SEEK_SET)
    h = hashlib.sha256()
    while raw := os.read(fd, 1048576):
        h.update(raw)
    check(identity(os.fstat(fd)) == before)
    os.lseek(fd, 0, os.SEEK_SET)
    return h.hexdigest()


def verify_python_input(python, python_sha256):
    """Reject a bad interpreter before consuming any deployment output."""
    try:
        check(type(python_sha256) is str and SHA.fullmatch(python_sha256))
        with regular(python) as fd:
            check(digest(fd) == python_sha256)
    except Exception:
        raise InstallationError() from None


def host_compatible(architecture):
    expected = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine())
    check(expected is not None and architecture == expected)
    check(sys.version_info[:2] == (3, 12))


def write(fd, name, raw, mode):
    check(type(mode) is int and mode in {0o600, 0o755})
    descriptor = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd
    )
    try:
        view = memoryview(raw)
        while view:
            size = os.write(descriptor, view)
            check(size > 0)
            view = view[size:]
        # Apply the reviewed mode to our new inode, not a pathname that another
        # writer could replace. Caller umask must not change manifest semantics.
        os.fchmod(descriptor, mode)
        check(stat.S_IMODE(os.fstat(descriptor).st_mode) == mode)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def read_manifest(archive):
    members: list[tarfile.TarInfo] = []
    for member in archive:
        check(len(members) < 128)
        members.append(member)
    names = [m.name for m in members]
    check(len(names) == len(set(names)) and "manifest.json" in names)
    check(all(m.isfile() and not m.pax_headers for m in members))
    check(
        all(
            not m.name.startswith("/") and all(p not in {"", ".", ".."} for p in m.name.split("/"))
            for m in members
        )
    )
    manifest_member = archive.getmember("manifest.json")
    check(0 < manifest_member.size <= 1048576)
    raw = read_entry(archive, "manifest.json")
    value = json.loads(raw, object_pairs_hook=unique)
    installation_prefix(value)
    check(
        value["credentials_and_keys_included"] == 0
        and value["metadata_is_not_execution_authority"] is True
    )
    check(value["daemon_started"] is False and value["pilot_installed"] is False)
    check(value["architecture"] in {"amd64", "arm64"})
    files = value["files"]
    check(type(files) is dict and set(names) == {"manifest.json", *files})
    fixed = {
        "bin/containerd",
        "bin/containerd-shim-gpu-platform-v1",
        "bin/uv",
        "runtime.toml",
        "images/original-pause.tar",
        "requirements.txt",
    }
    if value["contract"] in {FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE}:
        fixed.add("bin/" + FRONTEND_BINARY)
        frontend = value["kubelet_frontend"]
        if value["contract"] == WHOLE_FRONTEND_PROFILE:
            check(
                type(frontend) is dict
                and set(frontend) == {"inputs_sha256", "source_sha256", "protocol"}
            )
            check(frontend["protocol"] == "GPCRID05")
            check(whole_frontend_inputs(frontend["inputs_sha256"]) == frontend["source_sha256"])
            check(frontend["inputs_sha256"]["package_payload_sha256"] == value["package_payload"])
            dependency_target(value["dependency_wheel_manifest"], value["architecture"])
        else:
            check(type(frontend) is dict and set(frontend) == {"python_sha256", "source_sha256"})
            check(
                type(frontend["source_sha256"]) is str and SHA.fullmatch(frontend["source_sha256"])
            )
            python = frontend["python_sha256"]
            check(type(python) is dict and set(python) == set(FRONTEND_MODULES))
            check(python == {name: value["package_payload"].get(name) for name in FRONTEND_MODULES})
            check(all(type(h) is str and SHA.fullmatch(h) for h in python.values()))
    else:
        check("kubelet_frontend" not in value)
    product = {
        n
        for n in files
        if n.startswith("wheelhouse/product/") and n.endswith(".whl") and len(n.split("/")) == 3
    }
    deps = {
        n
        for n in files
        if n.startswith("wheelhouse/dependencies/")
        and n.endswith(".whl")
        and len(n.split("/")) == 3
    }
    check(len(product) == 7 and deps and set(files) == fixed | product | deps)
    if value["contract"] == WHOLE_FRONTEND_PROFILE:
        packages = value["dependency_wheel_manifest"]["packages"]
        check(len(packages) == len(deps))
        check({"wheelhouse/dependencies/" + p["filename"] for p in packages.values()} == deps)
        for item in packages.values():
            check(files["wheelhouse/dependencies/" + item["filename"]]["sha256"] == item["sha256"])
    if value["contract"] in {FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE}:
        binaries = ["containerd", "containerd-shim-gpu-platform-v1", FRONTEND_BINARY]
        if value["contract"] == WHOLE_FRONTEND_PROFILE:
            binaries.append("uv")
        for name in binaries:
            with archive.extractfile("bin/" + name) as stream:
                frontend_elf(stream.read(64), value["architecture"])
    for name, item in files.items():
        member = archive.getmember(name)
        check(type(item) is dict and set(item) == {"bytes", "sha256", "mode"})
        check(
            type(item["bytes"]) is int
            and 0 < item["bytes"] <= LIMIT
            and member.size == item["bytes"]
        )
        check(type(item["sha256"]) is str and SHA.fullmatch(item["sha256"]))
        mode = 0o755 if name.startswith("bin/") else 0o600
        check(type(item["mode"]) is int and item["mode"] == member.mode == mode)
        check(not member.uid and not member.gid)
    return raw, value


def install_files(capsule, capsule_sha256, destination=None):
    """Byte staging only. Hash/layout and exclusive output are NOT native rights."""
    try:
        check(type(capsule_sha256) is str and SHA.fullmatch(capsule_sha256))
        host_install = destination is None
        if host_install:
            check(os.geteuid() == 0)
        with regular(capsule) as source:
            pin = identity(os.fstat(source))
            check(digest(source) == capsule_sha256)
            with (
                os.fdopen(os.dup(source), "rb") as stream,
                tarfile.open(fileobj=stream, mode="r:") as archive,
            ):
                raw, manifest = read_manifest(archive)
                if host_install:
                    host_manifest_compatible(manifest)
                prefix = installation_prefix(manifest)
                destination = prefix if host_install else Path(destination)
                # Validate every entry before consuming the destination name.
                for name, item in manifest["files"].items():
                    content = read_entry(archive, name)
                    check(
                        len(content) == item["bytes"]
                        and hashlib.sha256(content).hexdigest() == item["sha256"]
                    )
                config = read_entry(archive, "runtime.toml")
                reference = tomllib.loads(config.decode())["plugins"][
                    "io.containerd.cri.v1.images"
                ]["pinned_images"]["sandbox"]
                check(reference.rsplit("@", 1)[1] == manifest["image"]["root_digest"])
                runtime_config_policy(config, reference, prefix)
                check(identity(os.fstat(source)) == pin)
                with directory(destination.parent) as parent:
                    os.mkdir(
                        destination.name, 0o700, dir_fd=parent
                    )  # Existing/partial is never adopted.
                    with directory(destination) as output:
                        current = os.fstat(output)
                        check(
                            current.st_uid == os.geteuid()
                            and stat.S_IMODE(current.st_mode) == 0o700
                        )
                        write(output, "manifest.json", raw, 0o600)
                        for name, item in sorted(manifest["files"].items()):
                            parts = name.split("/")
                            with ExitStack() as stack:
                                fd = output
                                for part in parts[:-1]:
                                    try:
                                        os.mkdir(part, 0o700, dir_fd=fd)
                                    except FileExistsError:
                                        pass
                                    fd = os.open(
                                        part,
                                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                        dir_fd=fd,
                                    )
                                    stack.callback(os.close, fd)
                                    check(
                                        stat.S_IMODE(os.fstat(fd).st_mode) == 0o700
                                        and os.fstat(fd).st_uid == os.geteuid()
                                    )
                                content = read_entry(archive, name)
                                check(hashlib.sha256(content).hexdigest() == item["sha256"])
                                write(fd, parts[-1], content, item["mode"])
                                os.fsync(fd)
                        os.fsync(output)
                        check(
                            os.stat(destination.name, dir_fd=parent, follow_symlinks=False).st_ino
                            == current.st_ino
                        )
                    os.fsync(parent)
            check(identity(os.fstat(source)) == pin and digest(source) == capsule_sha256)
        return manifest
    except Exception:
        raise InstallationError() from None


def install_python(destination, manifest, *, python, python_sha256):
    """Trusted installer operation; reuse existing checks in a fresh environment."""
    try:
        check(Path(destination) == installation_prefix(manifest) and os.geteuid() == 0)
        host_manifest_compatible(manifest)
        root = Path(destination)
        with regular(root / "manifest.json") as fd:
            raw = os.read(fd, 1048577)
            check(len(raw) <= 1048576 and json.loads(raw, object_pairs_hook=unique) == manifest)
        for name, item in manifest["files"].items():
            with regular(root / name) as fd:
                check(
                    digest(fd) == item["sha256"]
                    and stat.S_IMODE(os.fstat(fd).st_mode) == item["mode"]
                )
        verify_python_input(python, python_sha256)
        env = {
            "PATH": "/usr/bin:/bin",
            "LANG": "C.UTF-8",
            "UV_OFFLINE": "true",
            "UV_CACHE_DIR": str(root / "uv-cache"),
            "UV_LINK_MODE": "copy",
            "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": str(root / "tmp"),
        }
        uv = str(root / "bin/uv")
        environment = root / "python"
        check(
            not os.path.lexists(environment)
            and not os.path.lexists(root / "uv-cache")
            and not os.path.lexists(root / "tmp")
        )
        os.mkdir(environment, 0o700)  # One installer; partial attempts never re-enter.
        os.mkdir(root / "uv-cache", 0o700)
        os.mkdir(root / "tmp", 0o700)
        commands = [
            [
                uv,
                "venv",
                "--offline",
                "--allow-existing",
                "--python",
                str(python),
                str(environment),
            ],
            [
                uv,
                "pip",
                "install",
                "--offline",
                "--no-index",
                "--require-hashes",
                "--no-deps",
                "--python",
                str(environment / "bin/python"),
                "--find-links",
                str(root / "wheelhouse/dependencies"),
                "-r",
                str(root / "requirements.txt"),
            ],
            [
                uv,
                "pip",
                "install",
                "--offline",
                "--no-index",
                "--no-deps",
                "--python",
                str(environment / "bin/python"),
                *[str(p) for p in sorted((root / "wheelhouse/product").glob("*.whl"))],
            ],
        ]
        for command in commands:
            result = subprocess.run(command, env=env, capture_output=True, timeout=120, check=False)
            check(result.returncode == 0)
        # Existing packaged probes, not a separately supplied development script.
        code = """import json,subprocess,sys,tomllib
from pathlib import Path
from gpu_platform.entrypoints.release_install_probe import MODULES,PROBE,RUNTIME_PROBE,_validate_probe
from gpu_platform.entrypoints.deployment import wheel_manifest
root=Path(sys.argv[1]);manifest=json.loads((root/'manifest.json').read_bytes())
probe=subprocess.run([sys.executable,'-I','-c',PROBE,json.dumps(MODULES), ''],capture_output=True,check=True)
entries=_validate_probe(json.loads(probe.stdout),wheel_manifest(root/'wheelhouse/product'),manifest['dependency_wheel_manifest'])
code="import sys,json;"+RUNTIME_PROBE.split('release = ',1)[0]+"print(json.dumps({'payload':payload},sort_keys=True))"
result=subprocess.run([sys.executable,'-I','-c',code,json.dumps(MODULES),'',PROBE],capture_output=True,check=True)
assert json.loads(result.stdout)['payload']==manifest['package_payload']
for entry in entries:subprocess.run([str(root/'python/bin'/entry),'--help'],capture_output=True,check=True,timeout=20)
from gpu_platform_agent.runtime_sandbox_image import SandboxImageApproval
reference=tomllib.loads((root/'runtime.toml').read_text())['plugins']['io.containerd.cri.v1.images']['pinned_images']['sandbox']
image=SandboxImageApproval.from_archive(str(root/'images/original-pause.tar'),reference,manifest['architecture'])
assert image.config_sha256==manifest['image']['config_sha256'] and image.tree_sha256==manifest['image']['tree_sha256']
print(json.dumps({'console_entry_points':len(entries),'payload_files':len(manifest['package_payload']),'fresh_wheel_only_original_image_verified':True}))
"""
        result = subprocess.run(
            [str(environment / "bin/python"), "-I", "-c", code, str(root)],
            env=env,
            capture_output=True,
            timeout=180,
            check=False,
        )
        check(result.returncode == 0 and len(result.stdout) <= 65536)
        report = json.loads(result.stdout, object_pairs_hook=unique)
        for path, expected in [(python, python_sha256)]:
            with regular(path) as fd:
                check(digest(fd) == expected)
        for name, item in manifest["files"].items():
            with regular(root / name) as fd:
                check(digest(fd) == item["sha256"])
        return {
            **report,
            "daemon_started": False,
            "source_native_allocation_fence_rights_created": False,
        }
    except Exception:
        raise InstallationError() from None


def prepare_layout(prefix, manifest_sha256, prefix_pin, *, destination=None):
    """Fixed empty private directories only; never native or execution rights.

    The exclusive state directory is the one-attempt name, not a new journal.
    Existing/partial layouts are preserved and never adopted, repaired or
    replayed. Explicit destination is local file-test staging, NOT a CLI option.
    """
    try:
        check(type(manifest_sha256) is str and SHA.fullmatch(manifest_sha256))
        check(type(prefix_pin) is dict and set(prefix_pin) == {"device", "inode", "owner", "mode"})
        check(all(type(v) is int and v >= 0 for v in prefix_pin.values()))
        check(prefix_pin["inode"] > 0 and prefix_pin["owner"] == os.geteuid())
        check(prefix_pin["mode"] == stat.S_IFDIR | 0o700)
        prefix_pin = dict(prefix_pin)  # Detached metadata; never caller-mutated policy.
        host = destination is None
        if host:
            check(os.getuid() == os.geteuid() == 0)
        root = Path(prefix if host else destination)

        def pin(fd):
            info = os.fstat(fd)
            check(info.st_uid == os.geteuid() and info.st_mode == stat.S_IFDIR | 0o700)
            return dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode)

        def manifest():
            with regular(root / "manifest.json") as fd:
                check(os.fstat(fd).st_size <= 1048576 and digest(fd) == manifest_sha256)
                value = json.loads(os.read(fd, 1048577), object_pairs_hook=unique)
            check(value["contract"] in {CONTENT_PROFILE, FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE})
            check(Path(prefix) == installation_prefix(value))
            if host:
                host_manifest_compatible(value)
            return value

        with directory(root) as parent:
            check(pin(parent) == prefix_pin)
            value = manifest()

            def files():
                for name, item in value["files"].items():
                    check(type(name) is str and not name.startswith("/"))
                    check(all(p not in {"", ".", ".."} for p in name.split("/")))
                    with regular(root / name) as fd:
                        info = os.fstat(fd)
                        check(
                            info.st_uid == os.geteuid()
                            and stat.S_IMODE(info.st_mode) == item["mode"]
                        )
                        check(info.st_size == item["bytes"] and digest(fd) == item["sha256"])
                with regular(root / "runtime.toml") as fd:
                    raw = os.read(fd, 1048577)
                config = tomllib.loads(raw.decode())
                image = config["plugins"]["io.containerd.cri.v1.images"]["pinned_images"]["sandbox"]
                runtime_config_policy(raw, image, Path(prefix))

            files()  # All original inputs checked before the first directory write.
            paths = ["state", "root", "native", "cni", "cni/bin", "cni/conf", "state/netns"]
            paths += [
                "state/journal",
                "state/journal/host",
                "state/journal/sandbox",
                "state/journal/gpu",
            ]
            for service in ("sandbox", "gpu"):
                base = "state/" + service
                paths += [
                    base,
                    base + "/ports",
                    base + "/sources",
                    base + "/sources/k8s.io",
                    base + "/sources/enrollment",
                    base + "/sources/enrollment/k8s.io",
                    base + "/launches",
                    base + "/launches/k8s.io",
                    base + "/bundles",
                ]
            # These top-level names are exclusively consumed by this operation.
            check(
                all(not os.path.lexists(root / name) for name in ("state", "root", "native", "cni"))
            )
            created: dict[str, dict[str, int]] = {}
            with ExitStack() as stack:
                descriptors = {"": parent}

                def current():
                    with directory(root) as fd:
                        check(pin(fd) == prefix_pin == pin(parent))
                    check(manifest() == value)
                    for name, expected in created.items():
                        check(pin(descriptors[name]) == expected)
                        with directory(root / name) as fd:
                            check(pin(fd) == expected)

                for name in paths:
                    current()
                    base, _, leaf = name.rpartition("/")
                    fd = descriptors[base]
                    os.mkdir(leaf, 0o700, dir_fd=fd)  # Never catch FileExistsError/adopt.
                    before = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
                    opened = os.open(
                        leaf, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd
                    )
                    stack.callback(os.close, opened)
                    check(identity(before) == identity(os.fstat(opened)))
                    descriptors[name] = opened
                    created[name] = pin(opened)
                    os.fsync(fd)
                    current()
                for fd in descriptors.values():
                    os.fsync(fd)
                files()
                current()
                return dict(
                    installation_prefix=str(prefix),
                    manifest_sha256=manifest_sha256,
                    prefix_pin=prefix_pin,
                    directory_pins={str(root / n): p for n, p in created.items()},
                    layout_prepared=True,
                    daemon_started=False,
                    credentials_or_keys_created=0,
                    source_native_allocation_fence_rights_created=False,
                )
    except Exception:
        raise InstallationError() from None


def prepare_native_keys(prefix, manifest_sha256, prefix_pin, *, destination=None):
    """Two new independent journal seeds only; no S1/source/native authority.

    Exclusive keys directory is the one-attempt name. Existing/partial files
    are preserved and never adopted, overwritten or retried. Raw seeds never
    leave the original directory; outputs contain paths/pins/hashes only.
    """
    try:
        check(type(manifest_sha256) is str and SHA.fullmatch(manifest_sha256))
        check(type(prefix_pin) is dict and set(prefix_pin) == {"device", "inode", "owner", "mode"})
        check(all(type(v) is int and v >= 0 for v in prefix_pin.values()))
        check(prefix_pin["inode"] > 0 and prefix_pin["owner"] == os.geteuid())
        check(prefix_pin["mode"] == stat.S_IFDIR | 0o700)
        prefix_pin = dict(prefix_pin)
        host = destination is None
        if host:
            check(os.getuid() == os.geteuid() == 0)
        root = Path(prefix if host else destination)

        def pin(fd):
            info = os.fstat(fd)
            check(info.st_uid == os.geteuid() and info.st_mode == stat.S_IFDIR | 0o700)
            return dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode)

        with directory(root) as parent, regular(root / "manifest.json") as manifest_fd:
            check(pin(parent) == prefix_pin)
            check(
                os.fstat(manifest_fd).st_size <= 1048576 and digest(manifest_fd) == manifest_sha256
            )
            manifest_pin = identity(os.fstat(manifest_fd))
            value = json.loads(os.read(manifest_fd, 1048577), object_pairs_hook=unique)
            check(value["contract"] in {CONTENT_PROFILE, FRONTEND_PROFILE, WHOLE_FRONTEND_PROFILE})
            check(Path(prefix) == installation_prefix(value))
            if host:
                host_manifest_compatible(value)
            capsule_pins = {}
            for name, item in value["files"].items():
                check(type(name) is str and not name.startswith("/"))
                check(all(p not in {"", ".", ".."} for p in name.split("/")))
                with regular(root / name) as fd:
                    info = os.fstat(fd)
                    check(
                        info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == item["mode"]
                    )
                    check(info.st_size == item["bytes"] and digest(fd) == item["sha256"])
                    capsule_pins[name] = identity(info)

            def current():
                with directory(root) as fresh:
                    check(pin(fresh) == prefix_pin == pin(parent))
                with regular(root / "manifest.json") as fresh:
                    check(
                        identity(os.fstat(fresh)) == manifest_pin == identity(os.fstat(manifest_fd))
                    )
                    check(digest(fresh) == manifest_sha256)
                for name, item in value["files"].items():
                    with regular(root / name) as fresh:
                        check(identity(os.fstat(fresh)) == capsule_pins[name])
                        check(digest(fresh) == item["sha256"])

            current()
            os.mkdir("keys", 0o700, dir_fd=parent)
            os.fsync(parent)
            with directory(root / "keys") as keys:
                keys_pin = pin(keys)
                result = {}

                def keys_current():
                    current()
                    with directory(root / "keys") as fresh:
                        check(pin(fresh) == keys_pin == pin(keys))

                keys_current()
                for role in ("sandbox", "gpu"):
                    keys_current()
                    raw = os.urandom(32)
                    check(type(raw) is bytes and len(raw) == 32)
                    name = role + ".key"
                    write(keys, name, raw, 0o600)
                    os.fsync(keys)
                    keys_current()
                    with regular(root / "keys" / name) as fd:
                        info = os.fstat(fd)
                        check(info.st_uid == os.geteuid() and info.st_gid == os.getegid())
                        check(info.st_mode == stat.S_IFREG | 0o600 and info.st_size == 32)
                        check(digest(fd) == hashlib.sha256(raw).hexdigest())
                        result[role] = dict(
                            path=str(Path(prefix) / "keys" / name),
                            device=info.st_dev,
                            inode=info.st_ino,
                            owner=info.st_uid,
                            mode=info.st_mode,
                            bytes=32,
                            sha256=hashlib.sha256(raw).hexdigest(),
                        )
                    del raw
                check(result["sandbox"]["sha256"] != result["gpu"]["sha256"])
                keys_current()
                for role, expected in result.items():
                    with regular(root / "keys" / (role + ".key")) as fresh:
                        info = os.fstat(fresh)
                        check(
                            dict(
                                device=info.st_dev,
                                inode=info.st_ino,
                                owner=info.st_uid,
                                mode=info.st_mode,
                                bytes=info.st_size,
                            )
                            == {
                                k: expected[k]
                                for k in ("device", "inode", "owner", "mode", "bytes")
                            }
                        )
                        check(digest(fresh) == expected["sha256"])
                keys_current()
                return dict(
                    native_journal_keys_created=2,
                    keys=result,
                    directory=str(Path(prefix) / "keys"),
                    directory_pin=keys_pin,
                    manifest_sha256=manifest_sha256,
                    journals_or_source_credentials_created=0,
                    native_allocation_fence_or_accounting_authority=False,
                )
    except Exception:
        raise InstallationError() from None


def prepare_cni(
    prefix,
    manifest_sha256,
    prefix_pin,
    directory_pins,
    inputs,
    *,
    destination=None,
    original_root=None,
):
    """Exact original Canal byte supply only; no CNI execution or credential copy.

    Original config continues referencing its original protected kubeconfig.
    This is optional FIRST preparation, never a condition for Owned/cleanup.
    Explicit staging roots are local file tests only, absent from the CLI.
    """
    try:
        check(destination is not None or original_root is None)
        host = destination is None
        if host:
            check(os.getuid() == os.geteuid() == 0)
        root = Path(prefix if host else destination)
        check(type(manifest_sha256) is str and SHA.fullmatch(manifest_sha256))
        prefix_pin, directory_pins, inputs = json.loads(
            json.dumps([prefix_pin, directory_pins, inputs]), object_pairs_hook=unique
        )

        def pin(info):
            return dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode)

        def directory_pin(value):
            check(type(value) is dict and set(value) == {"device", "inode", "owner", "mode"})
            check(all(type(v) is int and v >= 0 for v in value.values()))
            check(value["inode"] > 0 and value["owner"] == os.geteuid())
            check(value["mode"] == stat.S_IFDIR | 0o700)

        directory_pin(prefix_pin)
        names = ("cni", "cni/bin", "cni/conf")
        check(
            type(directory_pins) is dict and set(directory_pins) == {str(root / n) for n in names}
        )
        for value in directory_pins.values():
            directory_pin(value)
        check(
            type(inputs) is dict and set(inputs) == {"profile", "config", "binaries", "credential"}
        )
        check(inputs["profile"] == "gpu-platform-original-canal-cni-inputs/v1")
        binary_names = ("loopback", "calico", "host-local", "portmap", "bandwidth")
        check(type(inputs["binaries"]) is dict and set(inputs["binaries"]) == set(binary_names))

        def source(item, path, mode, maximum):
            check(
                type(item) is dict
                and set(item) == {"path", "device", "inode", "owner", "mode", "bytes", "sha256"}
            )
            check(
                item["path"] == path
                and type(item["sha256"]) is str
                and SHA.fullmatch(item["sha256"])
            )
            check(
                all(
                    type(item[k]) is int and item[k] >= 0
                    for k in ("device", "inode", "owner", "mode", "bytes")
                )
            )
            check(item["inode"] > 0 and item["owner"] == os.geteuid())
            check(item["mode"] == stat.S_IFREG | mode and 0 < item["bytes"] <= maximum)
            file = Path(path) if original_root is None else Path(original_root) / path[1:]
            with regular(file) as fd:
                check(
                    pin(os.fstat(fd)) == {k: item[k] for k in ("device", "inode", "owner", "mode")}
                )
                check(os.fstat(fd).st_size == item["bytes"] and digest(fd) == item["sha256"])
                raw = os.read(fd, maximum + 1)
                check(
                    len(raw) == item["bytes"] and hashlib.sha256(raw).hexdigest() == item["sha256"]
                )
                return raw

        with ExitStack() as stack:
            descriptors = {"": stack.enter_context(directory(root))}
            for name in names:
                descriptors[name] = stack.enter_context(directory(root / name))

            def current():
                for name, fd in descriptors.items():
                    expected = prefix_pin if not name else directory_pins[str(root / name)]
                    check(pin(os.fstat(fd)) == expected)
                    with directory(root / name) as now:
                        check(pin(os.fstat(now)) == expected)
                with regular(root / "manifest.json") as fd:
                    check(os.fstat(fd).st_size <= 1048576 and digest(fd) == manifest_sha256)
                    value = json.loads(os.read(fd, 1048577), object_pairs_hook=unique)
                check(Path(prefix) == installation_prefix(value))
                if host:
                    host_manifest_compatible(value)
                return value

            manifest = current()

            def originals():
                raw = source(inputs["config"], "/etc/cni/net.d/10-canal.conflist", 0o600, 1048576)
                config = json.loads(raw, object_pairs_hook=unique)
                check(config["name"] == "k8s-pod-network" and config["cniVersion"] == "0.3.1")
                check([p["type"] for p in config["plugins"]] == ["calico", "portmap", "bandwidth"])
                calico = config["plugins"][0]
                check(
                    calico["datastore_type"] == "kubernetes"
                    and calico["ipam"]["type"] == "host-local"
                )
                check(calico["kubernetes"] == {"kubeconfig": "/etc/cni/net.d/calico-kubeconfig"})
                # Hash privately; never retain/copy/return credential bytes.
                source(inputs["credential"], "/etc/cni/net.d/calico-kubeconfig", 0o600, 1048576)
                files = {"cni/conf/10-canal.conflist": (raw, 0o600)}
                for name in binary_names:
                    raw = source(inputs["binaries"][name], "/opt/cni/bin/" + name, 0o755, 268435456)
                    frontend_elf(raw, manifest["architecture"])
                    files["cni/bin/" + name] = raw, 0o755
                return files

            original = originals()  # All source bytes/pins checked BEFORE writes.
            check(
                not os.listdir(descriptors["cni/bin"]) and not os.listdir(descriptors["cni/conf"])
            )
            copied: dict[str, dict[str, int]] = {}
            for name in ["cni/bin/" + n for n in binary_names] + ["cni/conf/10-canal.conflist"]:
                check(current() == manifest and originals() == original)
                for done, expected in copied.items():
                    with regular(root / done) as fd:
                        check(pin(os.fstat(fd)) == expected)
                        check(digest(fd) == hashlib.sha256(original[done][0]).hexdigest())
                raw, mode = original[name]
                parent, _, leaf = name.rpartition("/")
                write(descriptors[parent], leaf, raw, mode)  # First loopback is exclusive winner.
                os.fsync(descriptors[parent])
                with regular(root / name) as fd:
                    check(os.fstat(fd).st_uid == os.geteuid())
                    check(os.fstat(fd).st_mode == stat.S_IFREG | mode)
                    check(os.fstat(fd).st_size == len(raw))
                    check(digest(fd) == hashlib.sha256(raw).hexdigest())
                    copied[name] = pin(os.fstat(fd))
            check(current() == manifest and originals() == original)
            for done, expected in copied.items():
                with regular(root / done) as fd:
                    check(pin(os.fstat(fd)) == expected)
                    check(digest(fd) == hashlib.sha256(original[done][0]).hexdigest())
            return dict(
                installation_prefix=str(prefix),
                manifest_sha256=manifest_sha256,
                copied_files={str(root / n): p for n, p in copied.items()},
                original_file_sha256={
                    n: hashlib.sha256(v[0]).hexdigest() for n, v in original.items()
                },
                original_credential_path="/etc/cni/net.d/calico-kubeconfig",
                credential_copied=False,
                CNI_executed=False,
                daemon_started=False,
                host_network_changes=0,
                source_native_allocation_fence_rights_created=False,
            )
    except Exception:
        raise InstallationError() from None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["prepare-native-keys"]:
        parser = argparse.ArgumentParser(
            description="Create two original native journal keys only."
        )
        for name in ("prefix", "manifest-sha256", "prefix-pin-json"):
            parser.add_argument("--" + name, required=True)
        try:
            args = parser.parse_args(argv[1:])
            result = prepare_native_keys(
                args.prefix,
                args.manifest_sha256,
                json.loads(args.prefix_pin_json, object_pairs_hook=unique),
            )
            print(json.dumps(result, sort_keys=True))
        except (InstallationError, ValueError):
            parser.exit(1, "RuntimePilotInstallationRejected\n")
        return
    if argv[:1] == ["prepare-cni"]:
        parser = argparse.ArgumentParser(
            description="Copy exact original Canal inputs; no CNI execution or credential copy."
        )
        for name in (
            "prefix",
            "manifest-sha256",
            "prefix-pin-json",
            "directory-pins-json",
            "inputs-json",
        ):
            parser.add_argument("--" + name, required=True)
        try:
            args = parser.parse_args(argv[1:])
            result = prepare_cni(
                args.prefix,
                args.manifest_sha256,
                json.loads(args.prefix_pin_json, object_pairs_hook=unique),
                json.loads(args.directory_pins_json, object_pairs_hook=unique),
                json.loads(args.inputs_json, object_pairs_hook=unique),
            )
            print(json.dumps(result, sort_keys=True))
        except (InstallationError, ValueError):
            parser.exit(1, "RuntimePilotInstallationRejected\n")
        return
    if argv[:1] == ["prepare-layout"]:
        parser = argparse.ArgumentParser(
            description="Prepare fixed empty private runtime directories; no native rights."
        )
        for name in ("prefix", "manifest-sha256", "prefix-pin-json"):
            parser.add_argument("--" + name, required=True)
        try:
            args = parser.parse_args(argv[1:])
            result = prepare_layout(
                args.prefix,
                args.manifest_sha256,
                json.loads(args.prefix_pin_json, object_pairs_hook=unique),
            )
            print(json.dumps(result, sort_keys=True))
        except (InstallationError, ValueError):
            parser.exit(1, "RuntimePilotInstallationRejected\n")
        return
    parser = argparse.ArgumentParser(description=__doc__)
    for name in [
        "capsule",
        "capsule-sha256",
        "python",
        "python-sha256",
    ]:
        parser.add_argument("--" + name, required=True)
    try:
        args = parser.parse_args(argv)
        check(os.geteuid() == 0)
        verify_python_input(args.python, args.python_sha256)
        manifest = install_files(args.capsule, args.capsule_sha256)
        result = install_python(
            installation_prefix(manifest),
            manifest,
            python=args.python,
            python_sha256=args.python_sha256,
        )
        print(json.dumps(result, sort_keys=True))
    except InstallationError as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
