"""Install the exact release's host socket on the current node."""

import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


def require(condition):
    if not condition:
        raise ValueError("HostRuntimeInstallationRejected")


def directory(path):
    info = path.stat()
    require(path.resolve() == path and info.st_uid == 0 and not info.st_mode & 0o022)
    require(stat.S_ISDIR(info.st_mode))


def current_file(path):
    info = path.lstat()
    require(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == 0
        and info.st_nlink == 1
        and not info.st_mode & 0o022
        and info.st_size <= 2**20
    )
    return path.read_bytes()


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def install_exact(path, raw, *, replace_sha256=None):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(raw)
            temporary.flush()
            os.fchmod(temporary.fileno(), 0o644)
            os.fsync(temporary.fileno())
            if replace_sha256 is not None:
                current = current_file(path)
                if current != raw:
                    require(hashlib.sha256(current).hexdigest() == replace_sha256)
                    os.replace(staged, path)
            else:
                try:
                    os.link(staged, path)
                except FileExistsError:
                    require(current_file(path) == raw)
        finally:
            staged.unlink(missing_ok=True)
    sync_directory(path.parent)


def systemctl(*args):
    return (
        subprocess.run(["/usr/bin/systemctl", *args], check=True, capture_output=True, timeout=25)
        .stdout.decode()
        .strip()
    )


def verify_units(systemd, socket_file, service_file):
    for unit, file in [
        (socket_file, socket_file),
        ("gpu-platform-runtime@install-check.service", service_file),
    ]:
        require(systemctl("show", "-P", "FragmentPath", unit) == str(systemd / file))
        require(systemctl("show", "-P", "DropInPaths", unit) == "")


def verify_socket(socket_file):
    require(systemctl("is-active", socket_file) == "active")
    endpoint = Path("/run/gpu-platform-runtime/session.sock").lstat()
    require(stat.S_ISSOCK(endpoint.st_mode) and endpoint.st_uid == 0 and endpoint.st_gid == 0)
    require(stat.S_IMODE(endpoint.st_mode) == 0o600)


def install(value):
    require(os.getresuid() == os.getresgid() == (0, 0, 0))
    require(Path("/etc/hostname").read_text().strip() == value["name"])
    require(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == value["bootID"])
    require(not os.environ.get("SYSTEMD_OFFLINE"))
    prefix = Path(value["prefix"])
    require(re.fullmatch(r"/var/lib/gpu-platform/runtime-pilot-[a-f0-9]{32}", str(prefix)))
    systemd = Path("/etc/systemd/system")
    for path in [prefix, prefix / "bin", prefix / "state", systemd]:
        directory(path)
    require(
        hashlib.sha256(current_file(prefix / "manifest.json")).hexdigest() == value["manifestSHA"]
    )
    require((prefix / "python/bin/python").is_file())
    socket_file = "gpu-platform-runtime.socket"
    service_file = "gpu-platform-runtime@.service"
    worker_file = "gpu-platform-host-session.py"
    artifacts = value["artifacts"]
    require(set(artifacts) == {socket_file, service_file, worker_file})
    worker = prefix / "bin" / worker_file
    desired = {
        worker: artifacts[worker_file].encode(),
        systemd / service_file: artifacts[service_file].encode(),
        systemd / socket_file: artifacts[socket_file].encode(),
    }
    compile(desired[worker], worker_file, "exec")
    previous_worker = value.get("previousWorkerSHA")
    previous_service = value.get("previousServiceSHA")
    require(previous_worker is None or previous_service is None)
    for fingerprint in (previous_worker, previous_service):
        if fingerprint is not None:
            require(re.fullmatch(r"[a-f0-9]{64}", fingerprint))
    lock = systemd / ".gpu-platform-runtime.install.lock"
    fd = os.open(lock, os.O_RDWR | os.O_NOFOLLOW | os.O_CREAT, 0o600)
    try:
        info = os.fstat(fd)
        require(
            info.st_uid == 0 and stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
        )
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if previous_service is not None:
            unit = systemd / service_file
            current = current_file(unit)
            require(
                current == desired[unit] or hashlib.sha256(current).hexdigest() == previous_service
            )
            require(current_file(systemd / socket_file) == desired[systemd / socket_file])
            verify_units(systemd, socket_file, service_file)
            verify_socket(socket_file)
            install_exact(worker, desired[worker])
            install_exact(unit, desired[unit], replace_sha256=previous_service)
            systemctl("daemon-reload")
            verify_units(systemd, socket_file, service_file)
        elif previous_worker is None:
            for path, raw in desired.items():
                if os.path.lexists(path):
                    require(current_file(path) == raw)
            for path, raw in desired.items():
                install_exact(path, raw)
            systemctl("daemon-reload")
            verify_units(systemd, socket_file, service_file)
            systemctl("enable", "--now", socket_file)
        else:
            for path in (systemd / service_file, systemd / socket_file):
                require(current_file(path) == desired[path])
            verify_units(systemd, socket_file, service_file)
            verify_socket(socket_file)
            install_exact(worker, desired[worker], replace_sha256=previous_worker)
        verify_socket(socket_file)
    finally:
        os.close(fd)
    return {
        "node": value["name"],
        "socket": "active",
        "worker_sha256": hashlib.sha256(desired[worker]).hexdigest(),
    }


if __name__ == "__main__":
    os.umask(0o077)
    try:
        result = install(json.loads(sys.argv[1]))
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        raise SystemExit("HostRuntimeInstallationRejected") from None
    print(json.dumps(result), flush=True)
