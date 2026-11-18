import io
import json
import socket
import struct
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts import runtime_installed_bootstrap as bootstrap
from scripts.build_runtime_host_session import worker_source
from scripts.runtime_original_installer_startup import INSTALLED_CODE_PINS, LAUNCHER


def wire():
    modules = dict(frame="frame", **dict.fromkeys(bootstrap.ATTACHED_MODULES, "approved"))
    pins = {key: bootstrap.code_digest(code) for key, code in modules.items()}
    inputs = {"stage": "local-test"}
    for module in bootstrap.ATTACHED_MODULES:
        inputs.update({module + "_code": modules[module], module + "_sha256": pins[module]})
    return {"code": modules["frame"]}, inputs, pins


def encode(loader, inputs):
    return (json.dumps(loader) + "\n" + json.dumps(inputs) + "\n").encode()


def test_installed_pins_accept_exact_bootstrap_without_consuming_follow_up():
    loader, inputs, pins = wire()
    stream = io.BytesIO(encode(loader, inputs) + b"follow-up\n")
    assert bootstrap.read_pinned_packet(stream, pins) == (loader["code"], inputs)
    assert stream.readline() == b"follow-up\n"


@pytest.mark.parametrize("module", ["frame", *bootstrap.ATTACHED_MODULES])
def test_sender_supplied_hash_does_not_replace_installation_pin(module):
    loader, inputs, pins = wire()
    if module == "frame":
        loader["code"] = "changed"
    else:
        inputs[module + "_code"] = "changed"
        inputs[module + "_sha256"] = bootstrap.code_digest("changed")
    with pytest.raises(ValueError, match="InstalledNativeBootstrapRejected"):
        bootstrap.read_pinned_packet(io.BytesIO(encode(loader, inputs)), pins)


def test_launcher_rejects_a_foreign_frame_before_evaluating_it():
    loader, inputs, _ = wire()
    loader["code"] = "print('unexpected bootstrap execution')"
    proc = subprocess.run(
        [sys.executable, "-I", "-B", "-c", LAUNCHER],
        input=encode(loader, inputs),
        capture_output=True,
        check=False,
    )
    assert proc.returncode != 0
    assert proc.stdout == b""
    assert b"InstalledNativeBootstrapRejected" in proc.stderr
    assert b"unexpected bootstrap execution" not in proc.stderr
    assert set(INSTALLED_CODE_PINS) == {"frame", *bootstrap.ATTACHED_MODULES}


def test_host_worker_pins_installed_node_and_original_attempt(monkeypatch):
    cluster, node, boot, attempt = (str(uuid4()) for _ in range(4))
    prefix = "/var/lib/gpu-platform/runtime-pilot-" + "1" * 32
    namespace = {"__name__": "test_worker"}
    exec(compile(worker_source(prefix, "2" * 64, cluster, node), "worker.py", "exec"), namespace)
    calls = []
    namespace["remote_main"] = lambda config, launcher: calls.append((config, launcher)) or 0
    monkeypatch.setattr(sys, "argv", ["worker.py"])
    namespace["socket_request"] = lambda: [attempt, boot]
    assert namespace["main"]() == 0
    [(config, launcher)] = calls
    assert config == {
        "prefix": prefix,
        "manifest_sha256": "2" * 64,
        "boot_id": boot,
        "stage": "/run/gp-original-ssh-stage-" + attempt.replace("-", ""),
        "session": prefix + "/state/service-control-" + attempt.replace("-", ""),
    }
    assert launcher.index("prepare()\n") < launcher.index("run_pinned_packet(")
    assert "'node_uid': " + repr(node) in launcher
    assert "'cluster_uid': " + repr(cluster) in launcher
    compile(launcher, "installed-launcher.py", "exec")
    namespace["socket_request"] = lambda: [attempt, "../wrong-boot"]
    with pytest.raises(ValueError):
        namespace["main"]()
    assert len(calls) == 1


@pytest.mark.parametrize("peer_uid", [0, 10001])
def test_host_socket_uses_peer_credentials_and_leaves_bootstrap_on_original_fd(
    peer_uid, monkeypatch
):
    cluster, node, boot, attempt = (str(uuid4()) for _ in range(4))
    prefix = "/var/lib/gpu-platform/runtime-pilot-" + "1" * 32
    namespace = {"__name__": "test_worker"}
    exec(compile(worker_source(prefix, "2" * 64, cluster, node), "worker.py", "exec"), namespace)
    real_fromfd = socket.fromfd

    class Peer:
        def __init__(self, *args):
            self.sock = real_fromfd(*args)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.sock.close()

        def getsockopt(self, level, kind, *args):
            if level == socket.SOL_SOCKET and kind == socket.SO_PEERCRED:
                return struct.pack("3i", 123, peer_uid, peer_uid)
            return self.sock.getsockopt(level, kind, *args)

    monkeypatch.setattr(socket, "fromfd", Peer)
    caller, receiver = socket.socketpair()
    with caller, receiver:
        monkeypatch.setattr(sys, "stdin", receiver)
        header = f"{attempt} {boot}\n".encode()
        caller.sendall(header + b"original-bootstrap\n")
        if peer_uid == 0:
            assert namespace["socket_request"]() == [attempt, boot]
            assert receiver.recv(100) == b"original-bootstrap\n"
        else:
            with pytest.raises(ValueError, match="RetainedInstallerStreamRejected"):
                namespace["socket_request"]()
            assert receiver.recv(100) == header + b"original-bootstrap\n"


@pytest.mark.parametrize(
    "field",
    ["cluster_uid", "node_uid", "boot_id", "attempt_id", "prefix", "manifest_sha256", "stage"],
)
def test_matching_code_cannot_rebind_the_installed_session(field, monkeypatch):
    loader, inputs, pins = wire()
    loader["code"] = "raise AssertionError('unbound frame was evaluated')"
    pins["frame"] = bootstrap.code_digest(loader["code"])
    target = {"cluster_uid": "cluster", "node_uid": "node", "boot_id": "boot"}
    inputs.update(
        target=target.copy(), attempt_id="attempt", prefix="prefix", manifest_sha256="manifest"
    )
    binding = {
        **target,
        **{key: inputs[key] for key in ("stage", "attempt_id", "prefix", "manifest_sha256")},
    }
    disposition = inputs["target"] if field in target else inputs
    disposition[field] = "mismatch"
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(encode(loader, inputs))))
    with pytest.raises(ValueError, match="InstalledNativeBootstrapRejected"):
        bootstrap.run_pinned_packet(pins, host_binding=binding)
