"""FIRST pre-admission S1 metadata, never runtime custody or GPU authority.

Create one exclusive attempt directory under an independently pinned parent,
then reuse the existing S1 journal/header/immutable history and read-only view.
Partial/old attempts are preserved and refused. No native/key/source/lease IO.
"""

import json
import os
import threading
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_gpu_host_bootstrap import declaration
from gpu_platform_agent.runtime_gpu_host_runtime import (
    BOOTSTRAP_STARTUP_PROFILE,
    _startup_inputs,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts

PROFILE = "gpu-platform-first-bootstrap-journal/v1"


def check(value):
    if not value:
        raise ValueError("FirstBootstrapJournalRejected")


def reviewed_start_binding(request, expected):
    """Bind the verified start to the same placement, attempt and image receipt at both ends."""
    shape(expected, "deployment_id scope_id namespace_uid cluster_uid node_uid boot_id attempt_id")
    check(request.get("action") == "StartOriginalSession")
    check(all(request.get(key) == value for key, value in expected.items()))
    sha(request.get("prepared_images_sha256"))
    return {"request_sha256": digest(request), "images_sha256": request["prepared_images_sha256"]}


class FirstBootstrapJournal:
    """Caller-local original reader, NOT a replacement owner/creation provider."""

    def __init__(self, startup, parent_pin, current):
        startup, _ = _startup_inputs(startup)
        check(startup["profile"] == BOOTSTRAP_STARTUP_PROFILE and startup["execution"] is None)
        self._open(startup["journal"], digest(startup), parent_pin, current, None)

    @classmethod
    def for_preparation(
        cls, journal, startup_sha256, parent_pin, current, *, node_preparation, current_runtime=None
    ):
        """Open the original S1 journal using the installation declaration and owner pins."""
        shape(journal, "directory attempt_id host_bootstrap")
        path_parts(journal["directory"])
        uuid(journal["attempt_id"])
        sha(startup_sha256)
        journal = dict(journal, host_bootstrap=declaration(journal["host_bootstrap"]))
        if node_preparation is not None:
            shape(node_preparation, "request_sha256 images_sha256")
            for value in node_preparation.values():
                sha(value)
        if current_runtime is not None:
            observed = current_runtime()
            shape(observed, "kubelet primary")
            runtime_binding = canonical(observed)
        owner = cls.__new__(cls)
        owner._open(journal, startup_sha256, parent_pin, current, node_preparation)
        if current_runtime is not None:
            owner._runtime_reader = current_runtime
            owner._runtime_binding = runtime_binding
            try:
                owner._check_runtime()
            except BaseException:
                owner.close()
                raise
        return owner

    @classmethod
    def for_reviewed_node(
        cls,
        journal,
        startup_sha256,
        parent_pin,
        current,
        *,
        database,
        request,
        deployment_id,
        scope_id,
        clock,
        current_report,
        current_runtime=None,
    ):
        """Join the installed journal to the original, still-authorized node preparation."""
        from gpu_platform_agent.runtime_node_image_session import read_reviewed_original_start

        request = json.loads(canonical(request))
        journal = json.loads(canonical(journal))
        target = journal["host_bootstrap"]["target"]
        expected = {
            "attempt_id": journal["attempt_id"],
            "deployment_id": deployment_id,
            "scope_id": scope_id,
            "namespace_uid": target["trial_namespace_uid"],
            **{key: target[key] for key in ("cluster_uid", "node_uid", "boot_id")},
        }
        binding = reviewed_start_binding(request, expected)

        def approved():
            read_reviewed_original_start(database, request, clock, current_report)

        approved()
        owner = cls.for_preparation(
            journal,
            startup_sha256,
            parent_pin,
            current,
            node_preparation=binding,
            current_runtime=current_runtime,
        )
        try:
            approved()
            owner._reviewed_start = approved
            return owner
        except BaseException:
            owner.close()
            raise

    def _open(self, journal, startup_sha256, parent_pin, current, node_preparation):
        check(callable(current) and type(parent_pin) is DirectoryPin)
        self.pid = os.getpid()
        self.tid = threading.get_native_id()
        self.current_originals = current
        self.originals_pin = current
        self._startup_digest = startup_sha256
        self._node_binding = canonical(node_preparation) if node_preparation is not None else None
        self._runtime_reader = None
        self._runtime_binding = None
        self._ready_wire = None
        self._reviewed_start = None
        self.args = dict(journal, registered=None, items=None)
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

    def _check_runtime(self, originals=None):
        if self._runtime_reader is None:
            return
        identities = self._runtime_reader()
        check(canonical(identities) == self._runtime_binding)
        if originals is not None:
            check(all(canonical(originals.get(k)) == canonical(v) for k, v in identities.items()))

    def first_ready(self, originals):
        """Seal the frame from this journal owner after native preparation completes."""
        receipt = self.receipt()
        self._check_runtime(originals)
        if self._reviewed_start is not None:
            self._reviewed_start()
        check(self._ready_wire is None and originals["bootstrap_journal"] == receipt)
        check(digest(originals["startup"]) == self._startup_digest)
        startup, _ = _startup_inputs(originals["startup"])
        check(startup["profile"] == BOOTSTRAP_STARTUP_PROFILE and startup["execution"] is None)
        check(
            canonical(originals["startup"]["journal"])
            == canonical({k: self.args[k] for k in ("directory", "attempt_id", "host_bootstrap")})
        )
        if self._node_binding is not None:
            binding = originals.get("node_preparation")
            check(canonical(binding) == self._node_binding)
            check(digest(originals["prepared_images"]) == binding["images_sha256"])
        check(originals.get("original_route_prepared_before_reserve") is True)
        check(originals.get("original_child_images_prepared_before_reserve") is True)
        frame = dict(
            event="NativeExecutionBootstrapRetained",
            originals=originals,
            originals_sha256=digest(originals),
            same_private_FDs=True,
            originals_alive=True,
            prepared_before_reserve=True,
            bootstrap_journal_prepared=True,
            no_runtime_attempt=True,
            physical_or_settlement_authority=False,
        )
        # Preserve the original stream encoding, including its terminating newline.
        wire = json.dumps(frame, allow_nan=False).encode("ascii") + b"\n"
        check(len(wire) <= 2 * 1024**2 + 1)
        self.current(require_empty=True)
        if self._reviewed_start is not None:
            self._reviewed_start()
            self.current(require_empty=True)
        self._check_runtime(originals)
        self._ready_wire = wire
        return wire

    def read_first_ready(self):
        """Replay from this live owner only while the original journal remains empty."""
        self.current(require_empty=True)
        check(self._ready_wire is not None)
        if self._reviewed_start is not None:
            self._reviewed_start()
            self.current(require_empty=True)
        self._check_runtime()
        return self._ready_wire

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self.closed = True
            if self.reader is not None:
                self.reader.close()
