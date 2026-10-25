"""Lifetime CRI owner on an ORIGINAL installation-held Unix listener.

No bind/unlink/receipt/key/journal/provider creation. The installed owner restores
its original handlers BEFORE serving; the manager retains the listener across
restarts. Socket identity and queue bounds never grant allocation/fence authority.
"""

import fcntl
import os
import select
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from weakref import WeakValueDictionary

from gpu_platform_agent.runtime_cri_transport import PROFILE, CRIServer, SocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts

# Process-local listener ownership only, NOT allocation/fence/history authority.
_listeners: WeakValueDictionary[tuple, "_ListenerOwner"] = WeakValueDictionary()
_listener_lock = threading.Lock()


class CRIOwnerError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIOwnerUnavailable")


def check(value):
    if not value:
        raise CRIOwnerError()


class _ListenerOwner:
    """One exclusive accept loop, bounded active calls, drain without cancellation.

    listener MUST be installation-owned, listening/nonblocking and exclusively
    handed to this service (e.g. a retained manager socket, NOT socket discovery).
    resolve_handler/authorize remain mandatory production ports; no default grant.
    stop prevents new accepts; already accepted native calls finish and preserve
    original Known/Unresolved. Draining is NOT a physical return or fence proof.
    """

    def __init__(self, listener, path, parent_pin, socket_pin, *, server, workers=4):
        try:
            check(type(listener) is socket.socket and listener.family == socket.AF_UNIX)
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_SEQPACKET)
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
            check(fcntl.fcntl(listener.fileno(), fcntl.F_GETFL) & os.O_NONBLOCK)
            path_parts(path)
            check(listener.getsockname() == path)
            check(type(parent_pin) is DirectoryPin and type(socket_pin) is SocketPin)
            check(type(workers) is int and 1 <= workers <= 32)
            self.path, self.parent_pin, self.socket_pin = path, parent_pin, socket_pin
            self._path()
            self._retain_listener(listener, server=server, workers=workers)
        except Exception:
            raise CRIOwnerError() from None

    def _retain_listener(self, listener, *, server, workers):
        """Shared bounded scheduler on an already validated, installation-owned FD.

        A concrete transport validates its own family/address/pins BEFORE this
        call and in _current. Never bind/listen, change shared flags or adopt an
        endpoint here. The SAME registry excludes competing local accept loops.
        """
        duplicate = None
        try:
            check(type(workers) is int and 1 <= workers <= 32)
            self.owner_pid, self.workers = os.getpid(), workers
            self.server = server
            self.mutex, self.running = threading.RLock(), threading.Lock()
            # Local transport startup only, NOT native/Ready/current authority.
            # running owns the loop BEFORE its first validation has completed.
            self.accept_ready = threading.Event()
            self.active = self.peak = self.completed = self.rejected = 0
            self.closed = False
            duplicate = listener.dup()  # Only our duplicate closes; no shared FD flag changes.
            self.channel = duplicate
            self.listener_identity = self._identity(listener)
            check(self._identity(self.channel) == self.listener_identity)
            self._current()
            with _listener_lock:
                check(self.listener_identity not in _listeners)
                _listeners[self.listener_identity] = self
        except Exception:
            if duplicate is not None:
                duplicate.close()
            raise CRIOwnerError() from None

    @staticmethod
    def _identity(channel):
        s = os.fstat(channel.fileno())
        return s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode

    def _path(self):
        parent, name = self.path.rsplit("/", 1)
        with opened(parent, directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, name)

    def _current(self):
        check(not self.closed and os.getpid() == self.owner_pid)
        check(self._identity(self.channel) == self.listener_identity)
        check(self.channel.getsockname() == self.path)
        check(self.channel.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        check(fcntl.fcntl(self.channel.fileno(), fcntl.F_GETFL) & os.O_NONBLOCK)
        self._path()

    def _handle(self, channel, available):
        try:
            self.server.handle(channel)
        except Exception:
            with self.mutex:
                self.rejected += 1  # Sanitized count only; no raw peer/native error output.
        finally:
            channel.close()
            with self.mutex:
                self.active -= 1
                self.completed += 1
            available.release()

    def _accept_current(self):
        """Default full owner check. Metadata-only sources may split idle polling.

        A specialized transport check must still pin the original listener,
        process and record. Its handler MUST perform original admission checks
        on every state-changing request; accepting a socket is not permission.
        BinaryName/launch/recovered owners retain this full default unchanged.
        """
        self._current()

    def run(self, stop):
        """The caller owns stop and original handler lifetime, including final drain."""
        acquired = False
        try:
            check(type(stop) is threading.Event)
            acquired = self.running.acquire(blocking=False)
            check(acquired)
            self._accept_current()
            available = threading.BoundedSemaphore(self.workers)
            self.accept_ready.set()
            # Exiting the executor waits for effects; NEVER cancel or replay them.
            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                while not stop.is_set():
                    self._accept_current()
                    if not available.acquire(timeout=0.1):
                        continue
                    channel = None
                    submitted = False
                    try:
                        if not select.select([self.channel], [], [], 0.1)[0]:
                            continue
                        if stop.is_set():
                            continue
                        self._accept_current()
                        try:
                            channel, _ = self.channel.accept()
                        except BlockingIOError:
                            continue
                        # Stop or path loss after accept must not dispatch a new effect.
                        self._accept_current()
                        if stop.is_set():
                            continue
                        with self.mutex:
                            self.active += 1
                            self.peak = max(self.peak, self.active)
                        try:
                            pool.submit(self._handle, channel, available)
                        except Exception:
                            with self.mutex:
                                self.active -= 1
                            raise
                        submitted = True
                    finally:
                        if not submitted:
                            if channel is not None:
                                channel.close()
                            available.release()
        except Exception:
            raise CRIOwnerError() from None
        finally:
            if acquired:
                self.accept_ready.clear()
                self.running.release()

    def close(self):
        # No socket/receipt unlink, original listener close, bootstrap deletion,
        # native cancellation, journal close or accounting/Unknown changes.
        acquired = self.running.acquire(blocking=False)
        try:
            check(acquired and os.getpid() == self.owner_pid)
            self._close_locked()
        except Exception:
            raise CRIOwnerError() from None
        finally:
            if acquired:
                self.running.release()

    def _close_locked(self):
        """Caller holds running: no accept/effect can race final owned-FD close."""
        with self.mutex:
            check(self.active == 0)
            if not self.closed:
                self.channel.close()
                self.closed = True
                with _listener_lock:
                    check(_listeners.get(self.listener_identity) is self)
                    del _listeners[self.listener_identity]


class CRIOwner(_ListenerOwner):
    """Existing BinaryName service using the same original listener scheduler."""

    def __init__(
        self, listener, path, parent_pin, socket_pin, *, resolve_handler, authorize, workers=4
    ):
        try:
            super().__init__(
                listener,
                path,
                parent_pin,
                socket_pin,
                server=CRIServer(resolve_handler=resolve_handler, authorize=authorize),
                workers=workers,
            )
        except Exception:
            raise CRIOwnerError() from None

    def client_record(self):
        """Existing installer may persist this exact receipt; never writes it here."""
        try:
            self._current()
            return {
                "profile": PROFILE,
                "socket_path": self.path,
                "parent_pin": asdict(self.parent_pin),
                "socket_pin": asdict(self.socket_pin),
                "peer_uid": self.socket_pin.owner,
                "peer_gid": self.socket_pin.group,
            }
        except Exception:
            raise CRIOwnerError() from None
