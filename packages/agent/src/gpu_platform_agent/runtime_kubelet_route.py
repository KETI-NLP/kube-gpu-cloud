"""Installer-only single drop-in custody; not routing/native/accounting authority.

Never signal kubelet, start a daemon, edit defaults, or overwrite an existing leaf.
Rollback retains bytes by rename, including a concurrently replaced foreign leaf.
Actual node/owner approval and the post-restart original FD handoff remain the
installation operator's responsibility, not a permission granted by this plan.
"""

import argparse
import ctypes
import errno
import fcntl
import hashlib
import json
import os
import stat
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

from gpu_platform_evidence import canonical, digest

from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

HOST = Path("/var/lib/rancher/rke2/agent/etc/kubelet.conf.d")
LEAF = "99-gpu-platform-pilot.conf"
DEFAULT = "00-rke2-defaults.conf"
PROFILE = "gpu-platform-kubelet-route-file/v1"
MAXIMUM = 1 << 20


def check(value):
    if not value:
        raise ValueError("KubeletRouteFileRejected")


def pin(info):
    return dict(device=info.st_dev, inode=info.st_ino, owner=info.st_uid, mode=info.st_mode)


def identities(value):
    check(type(value) is dict and set(value) == {"directory", "defaults"})
    for name in ("directory", "defaults"):
        keys = {"device", "inode", "owner", "mode"}
        check(
            type(value[name]) is dict
            and set(value[name]) == keys | ({"sha256"} if name == "defaults" else set())
        )
        check(all(type(value[name][k]) is int and value[name][k] >= 0 for k in keys))
        check(value[name]["device"] > 0 and value[name]["inode"] > 0)


def read_at(directory, name, *, links=(1,)):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid())
        check(stat.S_IMODE(before.st_mode) == 0o600 and before.st_nlink in links)
        check(0 < before.st_size <= MAXIMUM)
        raw = b""
        while chunk := os.read(fd, min(65536, MAXIMUM + 1 - len(raw))):
            raw += chunk
            check(len(raw) <= MAXIMUM)
        after = os.fstat(fd)
        check(pin(after) == pin(before))
        check(
            (after.st_mtime_ns, after.st_ctime_ns, after.st_nlink, after.st_size)
            == (before.st_mtime_ns, before.st_ctime_ns, before.st_nlink, before.st_size)
        )
        # Reading may update atime; it is not a file-content/identity mutation.
        check(len(raw) == before.st_size)
        return raw, pin(before)
    finally:
        os.close(fd)


def save_at(directory, name, value):
    raw = value if type(value) is bytes else canonical(value) + b"\n"
    fd = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory
    )
    try:
        view = memoryview(raw)
        while view:
            size = os.write(fd, view)
            check(size > 0)
            view = view[size:]
        os.fsync(fd)
    finally:
        os.close(fd)
    os.fsync(directory)


def record(directory, name, value):
    if exists(directory, name):
        check(canonical(decode_json(read_at(directory, name)[0], name)) == canonical(value))
    else:
        save_at(directory, name, value)


def exists(directory, name):
    try:
        os.stat(name, dir_fd=directory, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def body(endpoint):
    check(type(endpoint) is str and endpoint.startswith("unix:///var/lib/gpu-platform/"))
    path_parts(endpoint.removeprefix("unix://"))
    check(len(os.fsencode(endpoint.removeprefix("unix://"))) < 108)
    return (
        canonical(
            dict(
                apiVersion="kubelet.config.k8s.io/v1beta1",
                kind="KubeletConfiguration",
                containerRuntimeEndpoint=endpoint,
            )
        )
        + b"\n"
    )


def snapshot(host):
    with opened(str(host), directory=True) as fd:
        DirectoryPin.capture(str(host)).matches(fd)
        raw, identity = read_at(fd, DEFAULT)
        return dict(
            directory=pin(os.fstat(fd)),
            defaults=dict(**identity, sha256=hashlib.sha256(raw).hexdigest()),
        )


def prepare(directory, host, expected, endpoint, *, cluster_uid, node_uid, boot_id):
    """Explicit current metadata supplied by the trusted installer, never a grant."""
    identities(expected)
    check(snapshot(host) == expected)
    for value in (cluster_uid, node_uid, boot_id):
        check(type(value) is str and str(UUID(value)) == value)
    check(boot_id == Path("/proc/sys/kernel/random/boot_id").read_text().strip())
    raw = body(endpoint)
    with opened(str(host), directory=True) as target:
        check(not exists(target, LEAF))
        with opened(str(directory.parent), directory=True) as parent:
            os.mkdir(directory.name, 0o700, dir_fd=parent)
            os.fsync(parent)
        with opened(str(directory), directory=True) as own:
            DirectoryPin.capture(str(directory)).matches(own)
            check(os.fstat(own).st_dev == os.fstat(target).st_dev)
            save_at(own, "body", raw)
            _, original = read_at(own, "body")
            value = dict(
                profile=PROFILE,
                host=str(host),
                operation=pin(os.fstat(own)),
                expected=expected,
                endpoint=endpoint,
                body_pin=original,
                body_sha256=hashlib.sha256(raw).hexdigest(),
                token=str(uuid4()),
                cluster_uid=cluster_uid,
                node_uid=node_uid,
                boot_id=boot_id,
            )
            value["sha256"] = digest(value)
            save_at(own, "plan.json", value)
    return result(value)


def plan(own):
    value = decode_json(read_at(own, "plan.json")[0], "kubelet route plan")
    check(
        type(value) is dict
        and set(value)
        == {
            "profile",
            "host",
            "operation",
            "expected",
            "endpoint",
            "body_pin",
            "body_sha256",
            "token",
            "cluster_uid",
            "node_uid",
            "boot_id",
            "sha256",
        }
    )
    identities(value["expected"])
    for name in ("operation", "body_pin"):
        identity = value[name]
        check(type(identity) is dict and set(identity) == {"device", "inode", "owner", "mode"})
        check(all(type(v) is int and v >= 0 for v in identity.values()))
        check(identity["device"] > 0 and identity["inode"] > 0)
    check(value["profile"] == PROFILE and value["operation"] == pin(os.fstat(own)))
    check(value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"}))
    check(value["body_sha256"] == hashlib.sha256(body(value["endpoint"])).hexdigest())
    for key in ("token", "cluster_uid", "node_uid", "boot_id"):
        check(type(value[key]) is str and str(UUID(value[key])) == value[key])
    return value


def original(directory, name, value):
    raw, identity = read_at(directory, name, links=(1, 2, 3))
    check(identity == value["body_pin"] and raw == body(value["endpoint"]))
    return identity


@contextmanager
def operation(directory):
    with opened(str(directory), directory=True) as own:
        DirectoryPin.capture(str(directory)).matches(own)
        value = plan(own)
        with opened(value["host"], directory=True) as target:
            check(pin(os.fstat(target)) == value["expected"]["directory"])
            DirectoryPin(**value["expected"]["directory"]).matches(target)
            fcntl.flock(target, fcntl.LOCK_EX)
            try:
                original(own, "body", value)
                # Re-open the declared paths after acquiring the cooperative lock.
                with opened(value["host"], directory=True) as current:
                    check(pin(os.fstat(current)) == pin(os.fstat(target)))
                with opened(str(directory), directory=True) as current:
                    check(pin(os.fstat(current)) == value["operation"])
                yield own, target, value
            finally:
                fcntl.flock(target, fcntl.LOCK_UN)


def result(value, **extra):
    return dict(
        profile=PROFILE,
        plan_sha256=value["sha256"],
        host_approval_or_current_node_permission=False,
        kubelet_restarted=False,
        runtime_or_GPU_or_accounting_authority=False,
        **extra,
    )


def history(own, value):
    """Validate retained metadata, never infer current runtime state from it."""
    for name in ("publish-intent.json", "retire-intent.json"):
        if exists(own, name):
            check(decode_json(read_at(own, name)[0], name) == dict(plan_sha256=value["sha256"]))
    for name, answer in (
        ("published.json", result(value, published_original_inode=True)),
        ("retired.json", result(value, route_leaf_absent=True, original_bytes_retained=True)),
    ):
        if exists(own, name):
            check(canonical(decode_json(read_at(own, name)[0], name)) == canonical(answer))
            intent = "publish-intent.json" if name == "published.json" else "retire-intent.json"
            check(exists(own, intent))


def publish(directory):
    with operation(directory) as (own, target, value):
        history(own, value)
        check(not exists(own, "retire-intent.json") and not exists(own, "retired.json"))
        check(value["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip())
        check(snapshot(Path(value["host"])) == value["expected"])
        attempted = exists(own, "publish-intent.json")
        if exists(target, LEAF):
            original(target, LEAF, value)
            check(attempted)
        else:
            # Lost response + missing original is unresolved, never recreation.
            check(not attempted)
            record(own, "publish-intent.json", dict(plan_sha256=value["sha256"]))
            source = os.open("body", os.O_RDONLY | os.O_NOFOLLOW, dir_fd=own)
            try:
                check(pin(os.fstat(source)) == value["body_pin"])
                check(snapshot(Path(value["host"])) == value["expected"])
                os.link(f"/proc/self/fd/{source}", LEAF, dst_dir_fd=target, follow_symlinks=True)
            finally:
                os.close(source)
            original(target, LEAF, value)
        os.fsync(target)
        check(snapshot(Path(value["host"])) == value["expected"])
        answer = result(value, published_original_inode=True)
        record(own, "published.json", answer)
        return answer


def move(source, name, destination, retained):
    """Linux no-replace rename; never unlink or overwrite an unknown inode."""
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    rename.restype = ctypes.c_int
    if rename(source, os.fsencode(name), destination, os.fsencode(retained), 1) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def retire(directory):
    """Retain the original leaf; cleanup does not require defaults/boot/daemon."""
    with operation(directory) as (own, target, value):
        history(own, value)
        if exists(own, "retired.json"):
            check(not exists(target, LEAF))
            if exists(own, "publish-intent.json"):
                original(own, "retained", value)
            return result(value, route_leaf_absent=True, original_bytes_retained=True)
        record(own, "retire-intent.json", dict(plan_sha256=value["sha256"]))
        if exists(own, "retained"):
            check(exists(own, "publish-intent.json"))
            original(own, "retained", value)
        elif exists(target, LEAF):
            check(exists(own, "publish-intent.json"))
            original(target, LEAF, value)
            move(target, LEAF, own, "retained")
            try:
                original(own, "retained", value)
            except Exception:
                # A non-cooperating privileged writer won the pre-rename race.
                # Restore without replacement; if occupied, retain both bytes.
                try:
                    move(own, "retained", target, LEAF)
                except OSError as error:
                    if error.errno != errno.EEXIST:
                        raise
                os.fsync(own)
                os.fsync(target)
                raise
        else:
            check(not exists(own, "publish-intent.json"))
        check(not exists(target, LEAF))
        os.fsync(own)
        os.fsync(target)
        answer = result(value, route_leaf_absent=True, original_bytes_retained=True)
        record(own, "retired.json", answer)
        return answer


def verify(directory):
    with opened(str(directory), directory=True) as own:
        value = plan(own)
        original(own, "body", value)
        history(own, value)
        return result(
            value,
            historical_published=exists(own, "published.json"),
            historical_retired=exists(own, "retired.json"),
            current_route_verified=False,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "publish", "retire", "verify"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--inputs", type=Path)
    args = parser.parse_args()
    try:
        check(os.getuid() == os.getgid() == 0)
        if args.action == "prepare":
            check(args.inputs is not None)
            with opened(str(args.inputs.parent), directory=True) as parent:
                DirectoryPin.capture(str(args.inputs.parent)).matches(parent)
                value = decode_json(read_at(parent, args.inputs.name)[0], "kubelet route inputs")
            check(
                type(value) is dict
                and set(value) == {"expected", "endpoint", "cluster_uid", "node_uid", "boot_id"}
            )
            answer = prepare(args.directory, HOST, **value)
        else:
            check(args.inputs is None)
            with opened(str(args.directory), directory=True) as own:
                check(plan(own)["host"] == str(HOST))
            answer = {"publish": publish, "retire": retire, "verify": verify}[args.action](
                args.directory
            )
        print(json.dumps(answer, sort_keys=True))
    except Exception as error:
        parser.error(type(error).__name__)


if __name__ == "__main__":
    main()
