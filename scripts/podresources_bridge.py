"""Temporary owner-only local Unix bridge to an existing read-only PodResources socket.

Diagnostic harness only: the supplied command must connect stdio to the fixed remote socket.
No listener is opened on the node. Every child and thread is bounded and reaped.
"""

import os
import signal
import socket
import subprocess
import tempfile
import threading
from pathlib import Path


class Bridge:
    def __init__(self, command, check, *, limit=8 * 1024 * 1024):
        self.command, self.check, self.limit = command, check, limit
        self.child = None
        self.client = None
        self.fault = False
        self.stop = threading.Event()
        self.lifecycle = threading.Lock()

    def __enter__(self):
        self.directory = tempfile.TemporaryDirectory(prefix="gpupr-")
        self.path = str(Path(self.directory.name) / "socket")
        self.listener = socket.socket(socket.AF_UNIX)
        self.listener.bind(self.path)
        os.chmod(self.path, 0o600)
        self.listener.listen(1)
        self.listener.settimeout(0.1)
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()
        return self

    def serve(self):
        try:
            while not self.stop.is_set():
                try:
                    self.client, _ = self.listener.accept()
                    break
                except TimeoutError:
                    continue
            if self.client is None:
                return
            self.check()
            with self.lifecycle:
                if self.stop.is_set():
                    return
                self.child = subprocess.Popen(
                    self.command,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            assert self.child.stdin is not None and self.child.stdout is not None
            self.client.settimeout(5)

            def upload():
                total = 0
                try:
                    while not self.stop.is_set():
                        data = self.client.recv(65536)
                        if not data:
                            break
                        total += len(data)
                        if total > self.limit:
                            raise ValueError("Bridge limit")
                        self.child.stdin.write(data)
                        self.child.stdin.flush()
                except (OSError, ValueError):
                    self.fault = True
                finally:
                    try:
                        self.child.stdin.close()
                    except OSError:
                        pass

            sender = threading.Thread(target=upload, daemon=True)
            sender.start()
            try:
                total = 0
                while not self.stop.is_set():
                    data = os.read(self.child.stdout.fileno(), 65536)
                    if not data:
                        break
                    total += len(data)
                    if total > self.limit:
                        raise ValueError("Bridge limit")
                    self.client.sendall(data)
            finally:
                self.close_client()
                self.kill()
                sender.join(timeout=5)
                self.child.stdout.close()
        except (OSError, ValueError, AssertionError, RuntimeError):
            self.fault = True
        finally:
            self.close_client()
            self.kill()

    def close_client(self):
        if self.client is not None:
            try:
                self.client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.client.close()

    def kill(self):
        if self.child is not None:
            try:
                os.killpg(self.child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.child.wait(timeout=5)

    def __exit__(self, *args):
        with self.lifecycle:
            self.stop.set()
        self.listener.close()
        if self.client is not None:
            try:
                self.client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.kill()
        self.thread.join(timeout=6)
        self.directory.cleanup()
