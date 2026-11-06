"""FIRST pre-admission S1 metadata, never runtime custody or GPU authority.

Create one exclusive attempt directory under an independently pinned parent,
then reuse the existing S1 journal/header/immutable history and read-only view.
Partial/old attempts are preserved and refused. No native/key/source/lease IO.
"""

import os
import threading
from pathlib import Path

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_runtime import (
    BOOTSTRAP_STARTUP_PROFILE,
    _journal_inputs,
    _startup_inputs,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, opened
from gpu_platform_evidence import canonical, digest

PROFILE = "gpu-platform-first-bootstrap-journal/v1"


def check(value):
    if not value:
        raise ValueError("FirstBootstrapJournalRejected")


class FirstBootstrapJournal:
    """Caller-local original reader, NOT a replacement owner/creation provider."""

    def __init__(self, startup, parent_pin, current):
        check(callable(current) and type(parent_pin) is DirectoryPin)
        startup, _ = _startup_inputs(startup)
        check(startup["profile"] == BOOTSTRAP_STARTUP_PROFILE and startup["execution"] is None)
        self.pid = os.getpid()
        self.tid = threading.get_native_id()
        self.current_originals = current
        self.originals_pin = current
        self.args = _journal_inputs(startup)
        self.args_pin = canonical(self.args)
        directory = Path(self.args["directory"])
        check(directory.name == self.args["attempt_id"])
        check(parent_pin.owner == os.geteuid() and parent_pin.mode == 0o40700)
        self.parent_pin = parent_pin
        self.reader = None
        self.closed = False
        self._originals()
        with opened(str(directory.parent), directory=True) as parent:
            parent_pin.matches(parent)
            # Never exist_ok/reopen/delete on loss. An existing/partial attempt
            # is not FIRST and cannot manufacture a fresh metadata checkpoint.
            os.mkdir(directory.name, 0o700, dir_fd=parent)
            with opened(str(directory), directory=True) as child:
                info = os.fstat(child)
                self.directory_pin = DirectoryPin(
                    info.st_dev, info.st_ino, info.st_uid, info.st_mode
                )
                check(self.directory_pin.owner == os.geteuid())
                check(self.directory_pin.mode == 0o40700 and not os.listdir(child))
                os.fsync(child)
            os.fsync(parent)
            self._originals()
            parent_pin.matches(parent)
            with opened(str(directory.parent), directory=True) as fresh:
                parent_pin.matches(fresh)
            with opened(str(directory), directory=True) as fresh:
                self.directory_pin.matches(fresh)
            writer = S1InstallJournal(**self.args)
            try:
                check(writer.host_read()["operations"] == {})
                self.header_sha256 = digest(writer.header)
                self.initial_head = writer.host_read()["event_head"]
            finally:
                writer.close()
            parent_pin.matches(parent)
            with opened(str(directory.parent), directory=True) as fresh:
                parent_pin.matches(fresh)
            with opened(str(directory), directory=True) as fresh:
                self.directory_pin.matches(fresh)
            self.reader = S1InstallJournal(**self.args, read_only=True)
        try:
            self.current(require_empty=True)
        except BaseException:
            self.reader.close()
            self.closed = True
            raise

    def _originals(self):
        check(not self.closed and self.pid == os.getpid())
        check(
            self.tid == threading.get_native_id() and self.current_originals is self.originals_pin
        )
        check(canonical(self.args) == self.args_pin)
        check(self.current_originals() is None)

    def current(self, *, require_empty=False):
        self._originals()
        check(type(require_empty) is bool and type(self.reader) is S1InstallJournal)
        assert self.reader is not None
        directory = Path(self.args["directory"])
        with opened(str(directory.parent), directory=True) as parent:
            self.parent_pin.matches(parent)
        with opened(str(directory), directory=True) as child:
            self.directory_pin.matches(child)
        check(digest(self.reader.header) == self.header_sha256)
        state = self.reader.host_read()
        if require_empty:
            self.reader.require_host_launch_allowed()
            check(state["operations"] == {} and state["event_head"] == self.initial_head)
        self._originals()
        return state

    def receipt(self):
        state = self.current(require_empty=True)
        return dict(
            contract=PROFILE,
            directory=self.args["directory"],
            directory_pin={
                name: getattr(self.directory_pin, name)
                for name in ("device", "inode", "owner", "mode")
            },
            header_sha256=self.header_sha256,
            event_head=state["event_head"],
            runtime_attempted=False,
            allocation_fence_release_accounting_authority=False,
        )

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self.closed = True
            if self.reader is not None:
                self.reader.close()
