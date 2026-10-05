"""Real installed Go client/Python creator service; allocator/GPU are fixtures."""

import hashlib
import os
import select
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import pytest
import test_runtime_cri_launch as l
from gpu_platform_agent import runtime_cri_launch_owner as module
from gpu_platform_agent import runtime_cri_peer as peer
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin

target = l.target
elf = l.elf
native_setup = l.native_setup
native_os = l.native_os
head = l.head
handler_setup = l.handler_setup
gpu_setup = l.gpu_setup
image_native = l.image_native
inputs = l.inputs
incoming = l.incoming
genesis = l.genesis
oracle = l.oracle
original_go_manager = l.original_go_manager


@contextmanager
def owner_setup(genesis):
    with l.installed(genesis) as (server, listener, path, receipt):
        listener.setblocking(False)
        with peer.KernelProcessHandle(peer.ShimIdentity.inspect_kernel(os.getpid())) as creator:
            owner = module.OriginalLaunchOwner(
                l.enrolled(server, genesis),
                listener,
                path,
                DirectoryPin.capture(str(Path(path).parent)),
                SocketPin.capture(path),
                creator=creator,
            )
            try:
                yield owner, server, receipt, listener
            finally:
                owner.close()


def namespace(root):
    root.chmod(0o700)
    (root / "k8s.io").mkdir(mode=0o700)
    return root


def test_publisher_32_cas_same_bytes_and_original_restart(genesis, tmp_path):
    root = namespace(tmp_path)
    with owner_setup(genesis) as (owner, server, receipt, listener):
        with ThreadPoolExecutor(max_workers=8) as pool:
            hashes = list(pool.map(lambda _: owner.publish("k8s.io", root=str(root)), range(32)))
        record = root / "k8s.io" / (server.target.container_id + ".json")
        raw = record.read_bytes()
        before = record.stat()
        assert len(set(hashes)) == 1 and hashlib.sha256(raw).hexdigest() == hashes[0]
        assert before.st_nlink == 1 and not list((root / "k8s.io").glob(".launch-*"))
        launch, creator = owner.launch, owner.creator
        owner.close()
        # SAME original launch/listener/creator identity, not new enrollment.
        restored = module.OriginalLaunchOwner(
            launch,
            listener,
            path=owner.path,
            parent_pin=owner.parent_pin,
            socket_pin=owner.socket_pin,
            creator=creator,
        )
        try:
            assert restored.publish("k8s.io", root=str(root)) == hashes[0]
            assert record.read_bytes() == raw and record.stat().st_ino == before.st_ino
        finally:
            restored.close()


@pytest.mark.parametrize(
    "bad",
    [
        "namespace",
        "root-mode",
        "file-mode",
        "replace",
        "different-bytes",
        "fsync-loss",
        "creator-closed",
        "launch-changed",
        "rebase-root",
        "rebase-namespace",
    ],
)
def test_publication_failures_preserve_originals(genesis, tmp_path, monkeypatch, bad):
    root = namespace(tmp_path)
    with owner_setup(genesis) as (owner, server, receipt, listener):
        if bad == "namespace":
            with pytest.raises(module.LaunchOwnerError):
                owner.publish("../other", root=str(root))
            return
        if bad == "root-mode":
            root.chmod(0o755)
        if bad == "creator-closed":
            owner.creator.close()
        if bad == "launch-changed":
            owner.launch.approved = b"changed"
        if bad in {"root-mode", "creator-closed", "launch-changed"}:
            with pytest.raises(module.LaunchOwnerError):
                owner.publish("k8s.io", root=str(root))
            return
        if bad == "fsync-loss":
            fsync = module.os.fsync
            count = 0

            def lost(fd):
                nonlocal count
                count += 1
                if count == 2:
                    raise OSError("private durability failure")
                return fsync(fd)

            with monkeypatch.context() as patch:
                patch.setattr(module.os, "fsync", lost)
                with pytest.raises(module.LaunchOwnerError):
                    owner.publish("k8s.io", root=str(root))
            record = root / "k8s.io" / (server.target.container_id + ".json")
            before = record.read_bytes(), record.stat().st_ino
            owner.publish("k8s.io", root=str(root))
            assert (record.read_bytes(), record.stat().st_ino) == before
            return
        owner.publish("k8s.io", root=str(root))
        record = root / "k8s.io" / (server.target.container_id + ".json")
        raw = record.read_bytes()
        if bad in {"rebase-root", "rebase-namespace"}:
            other_root = root / "other" if bad == "rebase-root" else root
            if other_root != root:
                other_root.mkdir(mode=0o700)
            other_namespace = "other"
            (other_root / other_namespace).mkdir(mode=0o700)
            with pytest.raises(module.LaunchOwnerError):
                owner.publish(other_namespace, root=str(other_root))
            assert not (other_root / other_namespace / record.name).exists()
            assert record.read_bytes() == raw
            return
        if bad == "file-mode":
            record.chmod(0o644)
        if bad == "replace":
            record.rename(record.with_suffix(".old"))
            record.write_bytes(raw)
            record.chmod(0o600)
        if bad == "different-bytes":
            record.write_bytes(b"{}")
        with pytest.raises(module.LaunchOwnerError):
            owner.publish("k8s.io", root=str(root))
        assert not server.used and server.first is None


def test_installed_client_to_published_original_owner_and_factory(genesis):
    with tempfile.TemporaryDirectory(prefix="gp-launch-", dir="/tmp") as directory:
        root = namespace(Path(directory))
        with owner_setup(genesis) as (owner, server, receipt, listener):
            owner.publish("k8s.io", root=str(root))
            record = root / "k8s.io" / (server.target.container_id + ".json")
            raw = record.read_bytes()
            stop = threading.Event()
            with ThreadPoolExecutor(max_workers=1) as pool:
                service = pool.submit(owner.run, stop)
                try:
                    l.c.command(
                        genesis[4],
                        operation="installed-control",
                        root=str(root),
                        namespace="k8s.io",
                    )
                    l.c.state(genesis[4], "prepared")
                    assert owner.active == 1
                    stop.set()  # original in-flight control drains, never cancels Create
                    assert not service.done()
                    l.c.dispatch(genesis, receipt)
                    until = time.monotonic() + 10
                    while server.owner.completed < 1:
                        assert time.monotonic() < until
                        select.select([], [], [], 0.005)
                    l.c.command(genesis[4], operation="finish")
                    l.c.state(genesis[4], "finished-denied")
                    assert server.first.node is not None and server.owner.rejected == 1
                    assert record.read_bytes() == raw
                    with pytest.raises(module.LaunchOwnerError):
                        owner.publish("k8s.io", root=str(root))
                finally:
                    stop.set()
                    service.result(timeout=15)


def test_native_record_go_string_escaping_and_large_integer():
    raw = module.wire({"path": "/<>&한\u2028\u2029", "inode": 2**63 + 17})
    assert (
        raw
        == b'{"inode":9223372036854775825,"path":"/\\u003c\\u003e\\u0026'
        + "한".encode()
        + b'\\u2028\\u2029"}'
    )
