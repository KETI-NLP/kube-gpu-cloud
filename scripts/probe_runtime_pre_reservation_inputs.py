"""Read-only FIRST input capture, never live custody or execution authority.

Run with the already reviewed host interpreter in the approved helper. The
caller supplies an immutable installation/boot pin; no credential, discovery
owner, signal, file creation, resource reservation or recovery adoption occurs.
The subsequent ORIGINAL live frame must independently recheck and retain FDs.
"""

import hashlib
import inspect
import json
import os
import stat
import sys
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity, _caller_policy
from gpu_platform_agent.runtime_daemon_process import runtime_handler_options
from gpu_platform_agent.scoped_runc import directory_identity, file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_contracts.workload_bindings import ServingRuntimeClassBinding
from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha, uuid

MAX_PACKET = 2 * 1024**2
RUNTIME_CLASS_PROFILE = "gpu-platform-pre-reservation-runtime-class/v1"


def _source():
    return inspect.getsource(sys.modules[__name__])


def inputs(value):
    """Detached read-only declaration, no file/process/credential effects."""
    check(type(value) is dict)
    legacy = {"prefix", "manifest_sha256", "boot_id"}
    explicit = "profile" in value or "runtime_class" in value
    check(set(value) == (legacy | {"profile", "runtime_class"} if explicit else legacy))
    value = json.loads(canonical(value))
    if explicit:
        check(value["profile"] == RUNTIME_CLASS_PROFILE)
        selected = ServingRuntimeClassBinding.model_validate(value["runtime_class"])
        check(selected.model_dump(mode="json") == value["runtime_class"])
    check(type(value["prefix"]) is str)
    path_parts(value["prefix"])
    sha(value["manifest_sha256"])
    uuid(value["boot_id"])
    prefix = Path(value["prefix"])
    check(prefix.parent == Path("/var/lib/gpu-platform"))
    check(prefix.name.startswith("runtime-pilot-") and len(prefix.name) <= 128)
    return dict(value)


def handler_preflight(raw, declaration):
    """Match the independently selected handler before reserve; never add an alias.

    Legacy input keeps its original fixed scoped-handler check. The explicit
    profile carries the actual placement RuntimeClass, not a guessed default.
    This proves config compatibility only; no Kubernetes/source/native authority.
    """
    value = inputs(declaration)
    selected = value.get("runtime_class")
    runtime_handler_options(
        raw, value["prefix"], selected["handler"] if selected else "gpu-platform-scoped"
    )
    if selected is None:
        return None
    return dict(
        profile=RUNTIME_CLASS_PROFILE,
        runtime_class=selected,
        runtime_config_sha256=hashlib.sha256(raw).hexdigest(),
        runtime_handler_verified=True,
        allocation_fence_release_accounting_authority=False,
    )


def packet(value):
    """Public current collector + declaration over stdin, never exec URL argv.

    The caller retains its existing current/helper checks and original process.
    No subprocess, credential, host file, source or execution owner is created.
    """
    value = inputs(value)
    code = _source()
    header = dict(code=code, sha256=hashlib.sha256(code.encode()).hexdigest())
    body = canonical(value) + b"\n"
    check(len(body) <= 4096)
    wire = canonical(header) + b"\n" + body
    check(len(wire) <= MAX_PACKET)
    return wire


def launcher():
    """Short fixed carrier; SHA pins current collector, not untrusted wire code.

    Source integrity is NOT authenticated source/S1 or execution authority.
    Forward main's original 0/1 status; a clean carrier exit is not acceptance.
    """
    expected = hashlib.sha256(_source().encode()).hexdigest()
    return f"""import hashlib,json,sys
try:
 raw=sys.stdin.buffer.readline({MAX_PACKET + 1})
 if not raw.endswith(b'\\n') or len(raw)>{MAX_PACKET}:raise ValueError()
 v=json.loads(raw[:-1])
 if type(v)is not dict or set(v)!={{'code','sha256'}} or type(v['code'])is not str:raise ValueError()
 if json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()+b'\\n'!=raw:raise ValueError()
 if v['sha256']!='{expected}' or hashlib.sha256(v['code'].encode()).hexdigest()!='{expected}':raise ValueError()
 ns={{'__name__':'official_readonly_FIRST_input_collector'}}
 exec(compile(v['code'],'<official-readonly-FIRST-input-collector>','exec'),ns)
 status=ns['main']()
 if type(status)is not int or status not in (0,1):raise ValueError()
except Exception:
 print('{{"error":"PreReservationTransportRejected"}}',flush=True)
 raise SystemExit(1)
raise SystemExit(status)
"""


def check(value):
    if not value:
        raise ValueError("PreReservationInputsRejected")


def content_pin(info):
    # atime can change solely because of this read. Content metadata cannot.
    return (
        file_identity(info),
        info.st_gid,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def capture_file(path, *, proc=False, maximum=64 * 1024**2, owner=0):
    """Bounded original FD and named-path check, with no access-time pin.

    ``proc`` is selected only for the fixed interpreter and PID1 executable by
    capture(), never an input option. owner is a file-reader policy, not a grant;
    the actual host collector always supplies root and has no override option.
    """
    path_parts(str(path))
    check(type(maximum) is int and 0 < maximum <= 128 * 1024**2)
    stack = ExitStack()
    try:
        parent = stack.enter_context(opened(str(Path(path).parent), directory=True))
        parent_pin = directory_identity(os.fstat(parent))
        fd = os.open(
            Path(path).name,
            os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | (0 if proc else os.O_NOFOLLOW),
            dir_fd=parent,
        )
        stack.callback(os.close, fd)
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == owner)
        check(before.st_nlink == 1 and not before.st_mode & 0o6022)
        check(0 < before.st_size <= maximum)
        hashed, size = hashlib.sha256(), 0
        while part := os.read(fd, min(65536, before.st_size + 1 - size)):
            size += len(part)
            check(size <= before.st_size)
            hashed.update(part)
        check(size == before.st_size and content_pin(os.fstat(fd)) == content_pin(before))
        # Reject replacement/unlink/symlink races as well as in-place mutation.
        check(
            content_pin(os.stat(Path(path).name, dir_fd=parent, follow_symlinks=proc))
            == content_pin(before)
        )
        with opened(str(Path(path).parent), directory=True) as current:
            check(directory_identity(os.fstat(current)) == parent_pin)
        return dict(
            path=str(path),
            device=before.st_dev,
            inode=before.st_ino,
            owner=before.st_uid,
            mode=before.st_mode,
            bytes=size,
            sha256=hashed.hexdigest(),
        )
    finally:
        stack.close()


def directory(path):
    entered = False
    try:
        with opened(str(path), directory=True) as fd:
            entered = True
            info = os.fstat(fd)
            check(info.st_uid == info.st_gid == 0 and not info.st_mode & 0o022)
            empty = not os.listdir(fd)
            check(content_pin(os.stat(path, follow_symlinks=False)) == content_pin(info))
            return dict(
                path=str(path),
                exists=True,
                pin=dict(
                    device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode
                ),
                empty=empty,
            )
    except FileNotFoundError:
        check(not entered)
        return dict(path=str(path), exists=False)


def capture(value):
    value = inputs(value)
    prefix = Path(value["prefix"])
    check(sys.prefix == str(prefix / "python") and os.getuid() == os.getgid() == 0)
    check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == value["boot_id"])
    manifest_path = prefix / "manifest.json"
    manifest_pin = capture_file(manifest_path, maximum=2 * 1024**2)
    check(manifest_pin["sha256"] == value["manifest_sha256"])
    raw = manifest_path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == manifest_pin["sha256"])
    manifest = json.loads(raw)
    for name, item in manifest["files"].items():
        path_parts("/" + name)
        check(not name.startswith("/"))
        entry = capture_file(prefix / name)
        check(entry["sha256"] == item["sha256"] and stat.S_IMODE(entry["mode"]) == item["mode"])
    files = {
        name: capture_file(path, proc=proc)
        for name, path, proc in [
            ("anchor", "/usr/bin/sleep", False),
            ("interpreter", str(prefix / "python/bin/python"), True),
            ("shim", str(prefix / "bin/containerd-shim-gpu-platform-v1"), False),
            ("frontend", str(prefix / "bin/gpu-platform-kubelet-frontend"), False),
            ("manager", "/proc/1/exe", True),
        ]
    }
    script = prefix / "python/bin/gpu-platform-runtime-cri"
    files["caller_script"] = capture_file(script)
    check(script.read_bytes().splitlines()[0] == b"#!" + str(prefix / "python/bin/python").encode())
    caller = dict(
        shim_executable_sha256=files["shim"]["sha256"],
        caller_executable_sha256=files["interpreter"]["sha256"],
        argv_prefix=[str(prefix / "python/bin/python"), str(script)],
    )
    _caller_policy(caller["caller_executable_sha256"], tuple(caller["argv_prefix"]))
    init = ShimIdentity.inspect_kernel(1)
    check(init.executable_sha256 == files["manager"]["sha256"])
    cgroup = os.stat("/proc/1/ns/cgroup")
    check(cgroup.st_uid == cgroup.st_gid == 0)
    candidates = []
    for name in os.listdir("/proc"):
        if not name.isdecimal():
            continue
        try:
            executable = Path(os.readlink("/proc/" + name + "/exe"))
        except (FileNotFoundError, PermissionError, OSError):
            continue
        if executable.name == "kubelet":
            candidates.append((int(name), str(executable)))
    check(len(candidates) == 1)
    pid, path = candidates[0]
    check(path.startswith("/var/lib/rancher/rke2/data/") and path.endswith("/bin/kubelet"))
    kubelet = ShimIdentity.inspect_kernel(pid)
    check(kubelet.uid == kubelet.gid == 0 and kubelet.boot_id == init.boot_id)
    check(kubelet.namespaces[1:] == init.namespaces[1:])
    with KernelProcessHandle(kubelet) as held:
        check(held.inspect() == kubelet)
    files["original_kubelet_binary"] = capture_file(path, maximum=128 * 1024**2)
    check(files["original_kubelet_binary"]["sha256"] == kubelet.executable_sha256)
    endpoint = "/run/k3s/containerd/containerd.sock"
    info = Path(endpoint).lstat()
    check(stat.S_ISSOCK(info.st_mode) and info.st_uid == info.st_gid == 0)
    check(info.st_nlink == 1 and stat.S_IMODE(info.st_mode) in {0o600, 0o660})
    handler = handler_preflight((prefix / "runtime.toml").read_bytes(), value)
    native_root = directory(prefix / "state/native-runc")
    if native_root["exists"]:
        check(native_root["empty"] and native_root["pin"]["mode"] == 0o40700)
    check(capture_file(manifest_path, maximum=2 * 1024**2) == manifest_pin)
    check(Path(endpoint).lstat() == info)
    return dict(
        prefix=str(prefix),
        manifest_sha256=manifest_pin["sha256"],
        payload_files=len(manifest["package_payload"]),
        files=files,
        caller=caller,
        original_manager=asdict(init),
        original_cgroup_namespace=[cgroup.st_dev, cgroup.st_ino],
        original_kubelet=asdict(kubelet),
        primary_endpoint=endpoint,
        primary_path_pin=dict(
            device=info.st_dev,
            inode=info.st_ino,
            owner=info.st_uid,
            group=info.st_gid,
            mode=info.st_mode,
        ),
        native_root=native_root,
        original_native_lifetime_FDs_obtained=False,
        native_authority=False,
        host_writes=0,
        **({"runtime_handler_preflight": handler} if handler is not None else {}),
    )


def main():
    try:
        raw = sys.stdin.buffer.read(4097)
        check(len(raw) <= 4096)
        print(json.dumps(capture(decode_json(raw, "PreReservationInputsRejected"))))
        return 0
    except Exception:
        print(json.dumps(dict(error="PreReservationInputsRejected")))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
