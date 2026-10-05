"""Original creator-enrolled launch bytes before the SAME pre-Create control.

Not a creator/allocation authority, incoming-request approval, new receipt or
history. The original manager supplies approved protobuf bytes independently,
then serves CID-only routing on its already accepted original connection.
"""

import base64
import hashlib
import os
import threading

from gpu_platform_evidence import digest

from gpu_platform_agent.runtime_cri_control import PreCreateControl
from gpu_platform_agent.runtime_cri_origin import ShimOrigin
from gpu_platform_agent.runtime_cri_peer import ProcessHandle, socket_peer_handle
from gpu_platform_agent.runtime_cri_transport import peer, receive, send

PROFILE = "gpu-platform-runtime-cri-original-launch/v1"
LIMIT = 65536


class CRILaunchError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalLaunchRejected")


def check(value):
    if not value:
        raise CRILaunchError()


class OriginalLaunch:
    """One original enrolled target; manager retains it across grouped requests.

    approved_create is the COMPLETE original creator-approved native protobuf,
    never first-client bytes. This transport cannot parse/approve OCI/allocation.
    Native LoadOriginalLaunch separately requires exact CID/bundle, safe explicit
    BinaryName/root and full approved message equality BEFORE owner/native.
    Existing lease/bootstrap/current/central handler remain authoritative.
    """

    def __init__(self, control, approved_create):
        check(type(control) is PreCreateControl)
        check(type(control.group_origin) is ShimOrigin)  # No cross-member Connect fallback.
        check(type(approved_create) is bytes and 0 < len(approved_create) <= 32768)
        self.control = control
        self.approved = approved_create
        self.approved_sha = hashlib.sha256(approved_create).hexdigest()
        self.policy = control, control.target, self.approved_sha
        self.pid = os.getpid()
        self.running = threading.Lock()

    def _current(self):
        check(self.pid == os.getpid())
        check(self.policy == (self.control, self.control.target, self.approved_sha))
        check(type(self.approved) is bytes)
        check(hashlib.sha256(self.approved).hexdigest() == self.approved_sha)
        self.control._current()
        self.control.group_origin.current()
        check(not self.control.used)

    def handle(self, channel):
        acquired = self.running.acquire(blocking=False)
        try:
            check(acquired)
            self._current()
            channel.settimeout(5)  # Lookup only, never native lifetime/release.
            identity = peer(channel)
            with receive(channel, LIMIT) as (query, fds):
                check(not fds and type(query) is dict)
                check(set(query) == {"profile", "container_id"})
                check(query["profile"] == PROFILE)
                check(query["container_id"] == self.control.target.container_id)
            # Authenticate before exposing original approved metadata. Endpoint
            # and identity are ORIGINAL manager inputs, never incoming adoption.
            with socket_peer_handle(channel) as kernel:
                with self.control.factory["creation_lease"](self.control.target):
                    with self.control.origin_scope() as origin:
                        check(
                            identity
                            == (origin.identity.pid, origin.identity.uid, origin.identity.gid)
                        )
                        with ProcessHandle(origin.identity, kernel_fd=kernel) as original_peer:
                            self._current()
                            origin.current()
                            original_peer.inspect()
                            send(
                                channel,
                                {
                                    "profile": PROFILE,
                                    "container_id": self.control.target.container_id,
                                    "request_sha256": digest(query),
                                    "approved_create": base64.b64encode(self.approved).decode(
                                        "ascii"
                                    ),
                                    "origin": "retained-group",
                                },
                                LIMIT,
                            )
                            original_peer.inspect()
                            origin.current()
                            self._current()
            # SAME connection and retained control/owner. Release the original
            # thread-owned creation lease before waiting for BinaryName worker.
            self.control.handle(channel)
        except Exception:
            raise CRILaunchError() from None
        finally:
            if acquired:
                self.running.release()
