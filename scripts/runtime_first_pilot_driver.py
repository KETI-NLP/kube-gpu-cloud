"""Same parent for original bootstrap, existing admission/observer/native order.

Explicit caller-driven steps, no discovery/restart/automatic retry/close/refund.
The existing native frames and central usage/release own effects and authority.
This transcript records installer operations, never reconstructible FD custody.
"""

import hashlib
import os
import threading
from pathlib import Path

from gpu_platform_evidence import canonical

from scripts.release_pilot_kubernetes_bundle import _private_output_directory, _write_new
from scripts.runtime_first_serving import OriginalServingSequence
from scripts.runtime_original_installer_startup import OriginalInstallerStartup, packet


def check(value):
    if not value:
        raise ValueError("FirstPilotDriverRejected")


class FirstPilotDriver:
    def __init__(self, startups, observer, boot_ids, directory, *, clock=None):
        check(type(startups) is dict and len(startups) == 2 and set(startups) == set(boot_ids))
        check(
            all(
                type(s) is OriginalInstallerStartup
                and s.expected["node_uid"] == uid
                and s.expected["boot_id"] == boot_ids[uid]
                for uid, s in startups.items()
            )
        )
        check(len({id(s.port.child) for s in startups.values()}) == 2)
        check(
            all(
                callable(getattr(observer, k, None))
                for k in ("preflight", "prepare", "ready", "advance_once")
            )
        )
        self.startups, self.observer, self.boots = dict(startups), observer, dict(boot_ids)
        self.directory = _private_output_directory(Path(directory))
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.clock = clock
        self.pin = self._policy()
        self.sequence = None
        self.admission_attempted = False
        self.closed = False
        self.index = 0
        self._save(
            "prepared",
            dict(
                node_uids=sorted(startups),
                same_original_parent_required=True,
                physical_authority=False,
            ),
        )

    def _policy(self):
        return (
            tuple((u, id(s), id(s.port), id(s.port.child)) for u, s in self.startups.items()),
            id(self.observer),
            canonical(self.boots),
            id(self.clock),
        )

    def _owner(self):
        check(
            not self.closed
            and self.pid == os.getpid()
            and self.tid == threading.get_native_id()
            and self.pin == self._policy()
        )

    def _save(self, event, value):
        self._owner()
        self.index += 1
        _write_new(
            self.directory / (str(self.index).zfill(5) + "-" + event + ".json"),
            canonical(value),
            0o600,
        )
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def preflight(self):
        self._owner()
        check(not self.admission_attempted and self.sequence is None)
        self.observer.preflight()
        self._owner()

    def bootstrap_once(self, uid, inputs):
        self._owner()
        check(not self.admission_attempted and uid in self.startups)
        startup = self.startups[uid]
        check(not startup.write_attempted)
        raw = packet(inputs)
        self._save(
            "bootstrap-intent",
            dict(
                node_uid=uid,
                private_wire_sha256=hashlib.sha256(raw).hexdigest(),
                raw_or_credentials_recorded=False,
                automatic_retry=False,
            ),
        )
        startup.send(raw)
        self._owner()

    def observe_bootstrap(self, uid):
        self._owner()
        check(uid in self.startups and not self.admission_attempted)
        startup = self.startups[uid]
        check(startup.ready is None)
        port = startup.receive_ready()  # timeout retains SAME handle/buffer
        self._owner()
        check(port is startup.port)
        self._save(
            "bootstrap-observed",
            dict(
                node_uid=uid,
                ready_sha256=startup.ready["originals_sha256"],
                source_or_physical_authority=False,
            ),
        )
        return port

    def _current(self):
        self._owner()
        for startup in self.startups.values():
            check(startup.ready is not None)
            startup.current_bootstrap()
            self._owner()

    def request_admission(self, *args, **kwargs):
        self._owner()
        check(not self.admission_attempted and self.sequence is None)
        self._current()
        self.admission_attempted = True  # before existing sequence/API mutation
        self.sequence = OriginalServingSequence(
            {u: s.port for u, s in self.startups.items()},
            self.observer,
            self.boots,
            self.directory / "sequence",
            clock=self.clock,
        )
        return self.sequence.request_admission(*args, **kwargs)

    def observe_members_once(self, owner, read_pods):
        self._owner()
        check(self.sequence is not None)
        return self.sequence.observe_members_once(owner, read_pods)

    def advance_observer_once(self, uid):
        self._owner()
        check(self.sequence is not None and self.sequence.phase == "awaiting-observer")
        self._current()
        result = self.observer.advance_once(uid)
        self._owner()
        return result

    def launch_once(self):
        self._owner()
        check(self.sequence is not None)
        return self.sequence.launch_once()

    def rollback(self):
        self._owner()
        check(self.sequence is not None)
        return self.sequence.rollback()

    def observe_originals_once(self):
        self._owner()
        check(self.sequence is not None)
        return self.sequence.observe_originals_once()

    def stop_group_once(self, owner, revision, key):
        self._owner()
        check(self.sequence is not None)
        return self.sequence.stop_group_once(owner, revision, key)

    def observe_stop_once(self, owner):
        self._owner()
        check(self.sequence is not None)
        return self.sequence.observe_stop_once(owner)

    def close(self):
        self._owner()
        if self.sequence is not None:
            self.sequence.close()  # existing actual native restore/child safety checks
        else:
            for startup in self.startups.values():
                check(startup.ready is not None)  # unknown startup cannot be adopted/closed
            for startup in self.startups.values():
                startup.port.close()
        self._save(
            "close-requested", dict(same_originals=True, physical_return_or_accounting=False)
        )
        self.closed = True

    def observe_closed(self):
        check(
            self.closed
            and self.pid == os.getpid()
            and self.tid == threading.get_native_id()
            and self.pin == self._policy()
        )
        return {uid: s.port.observe_closed() for uid, s in self.startups.items()}
