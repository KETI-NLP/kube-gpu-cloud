import os
import socket
import subprocess
import sys

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_kubelet_preface import (
    _SETTINGS,
    accept_startup_connection,
    connection_pin,
)


def test_startup_preface_holds_the_exact_client_and_leaves_its_pending_bytes(tmp_path):
    path = str(tmp_path / "cri.sock")
    with (
        socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener,
        socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client,
        KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as kubelet,
    ):
        listener.bind(path)
        listener.listen()
        listener.setblocking(False)
        client.settimeout(2)
        client.connect(path)
        client.sendall(b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n")
        held = accept_startup_connection(listener, kubelet)
        assert held is not None
        with held:
            assert connection_pin(held, kubelet)["inode"] > 0
            assert client.recv(len(_SETTINGS)) == _SETTINGS
            assert held.recv(24) == b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"


def test_startup_preface_does_not_answer_a_foreign_client_with_the_same_uid(tmp_path):
    path = str(tmp_path / "cri.sock")
    with (
        socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener,
        KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as kubelet,
    ):
        listener.bind(path)
        listener.listen()
        listener.setblocking(False)
        # The subprocess holds its own connection open so PID authentication
        # distinguishes it from the actual caller even with the same UID/GID.
        with subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import socket,sys; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]);"
                "print('connected',flush=True); s.settimeout(3); assert s.recv(9)==b''",
                path,
            ],
            stdout=subprocess.PIPE,
        ) as foreign:
            assert foreign.stdout.readline() == b"connected\n"
            assert accept_startup_connection(listener, kubelet) is None
            assert foreign.wait(4) == 0
