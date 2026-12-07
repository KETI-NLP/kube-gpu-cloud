"""Original native FD publication to the already-known installer parent.

Only metadata custody: signed S1/bootstrap/journal constrain the two kernel
objects. No new creator, source, grant, physical verdict or accounting path.
Lost ACK/producer death retains parent copies; no publication retry/adoption.
"""

import json
import os
import sqlite3
import stat
import threading
from contextlib import ExitStack, closing
from datetime import datetime
from urllib.parse import quote
from uuid import uuid4

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_dispatch as dispatch
from gpu_platform_evidence.node_observation import sha, shape, uuid
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_allocation_recovery import DATABASE, SCHEMA
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_dispatch_journal import binding
from gpu_platform_agent.runtime_gpu_deadline_kernel import (
    GPUDeadlineKernelCustody,
    GPUKernelSnapshot,
)
from gpu_platform_agent.runtime_gpu_host_plan import from_record, identity, response
from gpu_platform_agent.runtime_gpu_host_references import reference
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_fd_custody import (
    LIMIT,
    authenticated,
    bounded_wire,
    check,
    publication_channel,
)
from gpu_platform_agent.runtime_native_fd_keeper import OriginalNativeFDKeeper
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-native-kernel-custody/v2"


def _private(info):
    check(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid())
    check(info.st_nlink == 1 and not info.st_mode & 0o077)


def _stable(info):
    return file_identity(info), info.st_size, info.st_mtime_ns, info.st_ctime_ns


def read_prefix(ref, execution):
    """RO committed original prefix while producer holds its authority mutex.

    Never acquire/release its lifetime writer flock or load a private key. Open
    the exact validated directory/DB FD, reject all sidecars and mutation, and
    replay the existing signed contract. Caller validates ref in original S1
    BEFORE this function may open its path. Not a recovery owner or end proof.
    """
    check(execution is not None)  # Retirement-only mode must not weaken the Raw reader.
    return _read_prefix(ref, execution)


def read_retirement_prefix(ref):
    """Same original signed prefix, ONLY for disposing original metadata copies.

    Not a Raw/source reader or execution admission: the caller must already
    bind this reference to original S1 and hold current whole-graph Owned leases.
    Allocated histories additionally require the existing completed claim result
    and fresh central settlement read; this reader grants neither.
    """
    return _read_prefix(ref, None)


def _read_prefix(ref, execution):
    body = bootstrap.receipt(ref["directory"], ref["bootstrap_sha256"])
    check(body["directory_pin"] == ref["directory_pin"])
    check(body["public_key"] == ref["public_key"])
    check(body["plan_sha256"] == ref["plan_sha256"] and body.get("gpu_managed") is True)
    fields = dict(body["target"])
    fields["binding"] = WorkloadBinding.model_validate(fields["binding"])
    fields["start_before"] = datetime.fromisoformat(fields["start_before"])
    target = RuntimeTarget(**fields)
    check(target.record() == body["target"] and target.sha256 == body["target_sha256"])
    check(target.allocation_binding_profile == INTENT)
    if execution is not None:
        check(target.binding.model_dump(mode="json") == execution["binding"])
        check(target.start_before == datetime.fromisoformat(execution["start_before"]))
        check(
            target.matches_allocation(
                execution["allocation_plan"] | {"container_id": target.container_id}
            )
        )
    scope = binding(target, body["custody_sha256"])
    check(scope == ref["binding"])
    with opened(ref["directory"], directory=True) as directory:
        pin = DirectoryPin(**ref["directory_pin"])
        pin.matches(directory)

        def current():
            pin.matches(directory)
            for suffix in ("-journal", "-wal", "-shm"):
                try:
                    os.stat(DATABASE + suffix, dir_fd=directory, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                check(False)
            check(bootstrap.receipt(ref["directory"], ref["bootstrap_sha256"]) == body)

        current()
        fd = os.open(
            DATABASE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directory
        )
        try:
            info = os.fstat(fd)
            _private(info)
            before = _stable(info)
            check(0 < info.st_size <= dispatch.MAX_BYTES + 4 * 1024**2)
            # FD path, not a second pathname resolution. Immutable never repairs
            # a hot journal; sidecars and exact metadata are checked both sides.
            uri = "file:" + quote(f"/proc/self/fd/{fd}", safe="/") + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True, isolation_level=None)) as db:
                db.execute("PRAGMA query_only=ON")
                db.execute("PRAGMA trusted_schema=OFF")
                schema = db.execute("SELECT name,sql FROM sqlite_schema").fetchall()
                check(len(schema) == len(SCHEMA))
                check({name: " ".join(sql.split()) for name, sql in schema} == SCHEMA)
                header = db.execute("SELECT body FROM identity").fetchall()
                check(len(header) == 1 and type(header[0][0]) is str and len(header[0][0]) <= 32768)
                bundle = decode_json(header[0][0].encode(), "original native identity")
                check(canonical(bundle).decode() == header[0][0])
                check(
                    bundle
                    == dict(
                        schema_version=1, scope=scope, journal_key=body["public_key"], records=[]
                    )
                )
                count, size = db.execute(
                    "SELECT count(*),coalesce(sum(length(body)),0) FROM records"
                ).fetchone()
                check(0 <= count <= dispatch.MAX_RECORDS and 0 <= size <= dispatch.MAX_BYTES)
                for seq, raw in db.execute("SELECT sequence,body FROM records ORDER BY sequence"):
                    check(seq == len(bundle["records"]) + 1 and type(raw) is str)
                    record = decode_json(raw.encode(), "original native record")
                    check(canonical(record).decode() == raw)
                    bundle["records"].append(record)
                state = dispatch.replay(bundle, scope, body["public_key"])
            check(_stable(os.fstat(fd)) == before)
            check(_stable(os.stat(DATABASE, dir_fd=directory, follow_symlinks=False)) == before)
            current()
            return state
        finally:
            os.close(fd)


class RetainedNativeHandles:
    """Duplicate exact received kernel objects; keep them after producer loss.

    Live validation is mandatory at receipt. After loss, pins() checks only own
    FD/boot continuity, NOT live PID/path, return, group emptiness or authority.
    """

    def __init__(self, anchor, group, fds):
        check(type(anchor) is ShimIdentity and type(group) is CgroupIdentity and len(fds) == 2)
        self.stack, self.pid, self.closed = ExitStack(), os.getpid(), False
        try:
            self.anchor = self.stack.enter_context(KernelProcessHandle(anchor, kernel_fd=fds[0]))
            self.group = self.stack.enter_context(
                CgroupHandle(anchor.cgroup, group, kernel_fd=fds[1])
            )
            self.pin = self.anchor, self.group, anchor, group, self.pid, self.stack
            self.fd_pins = (
                (self.anchor.fd, file_identity(os.fstat(self.anchor.fd))),
                (self.group.fd, CgroupIdentity.read(self.group.fd)),
            )
            self.live()
        except BaseException:
            self.stack.close()
            raise

    def pins(self):
        check(not self.closed and self.pid == os.getpid())
        check(
            self.pin
            == (
                self.anchor,
                self.group,
                self.anchor.original,
                self.group.original,
                self.pid,
                self.stack,
            )
        )
        check(
            (
                (self.anchor.fd, file_identity(os.fstat(self.anchor.fd))),
                (self.group.fd, CgroupIdentity.read(self.group.fd)),
            )
            == self.fd_pins
        )
        with open("/proc/sys/kernel/random/boot_id", encoding="ascii") as stream:
            check(stream.read().strip() == self.anchor.original.boot_id)

    def live(self):
        self.pins()
        check(
            self.anchor.inspect() == self.anchor.original
            and self.group.inspect() == self.group.original
        )

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self.pins()
            self.stack.close()
            self.closed = True


def _ack(query):
    return dict(
        profile=PROFILE,
        query_sha256=digest(query),
        metadata_only=True,
        independent_keeper_retained=True,
    )


class OriginalNativePublisher:
    """Same original connected wire and manager; no reconnect or uncertain retry."""

    def __init__(self, custody, channel, manager):
        check(type(custody) is _Custody and type(manager) is KernelProcessHandle)
        self.custody, self.channel, self.manager = custody, channel, manager
        self.pid, self.lock = os.getpid(), threading.RLock()
        self.pin = (
            custody,
            channel,
            manager,
            self.pid,
            self.lock,
            file_identity(os.fstat(channel.fileno())),
        )
        self.attempted = self.retire_attempted = False
        self.retirement_acknowledged = False
        self.record = self.node = None
        self.current()

    def _owned(self):
        check(self.pid == os.getpid())
        check(
            self.pin
            == (
                self.custody,
                self.channel,
                self.manager,
                self.pid,
                self.lock,
                file_identity(os.fstat(self.channel.fileno())),
            )
        )

    def manager_current(self):
        """Same parent only, including during the known installer SELF move.

        No input/actor/admission grant: full current() remains required for
        publication and native effects. Do not rediscover a parent by PID.
        """
        self._owned()
        authenticated(self.channel, self.manager)
        self._owned()

    def current(self):
        self._owned()
        self.custody.current()
        self.manager_current()

    def _record(self, runtime, node):
        runtime._local()
        check(runtime.native_publisher is self and runtime.owner is not None)
        check(node.handler.authority.gpu_allocation_issuer.creation_lease.owner is runtime.owner)
        held = node.handler.authority.gpu_deadline_kernel_custody
        check(type(held) is GPUDeadlineKernelCustody)
        state = node.handler.authority.journal.state()
        kernel = held.original.record()
        check(state.get("deadline_kernel") == kernel)
        refs = runtime.host.journal.host_read()["operations"]["gpu_references"]["response"][
            "members"
        ]
        candidates = [r for r in refs if r["binding"] == node.handler.authority.journal.binding]
        check(len(candidates) == 1)
        return dict(reference=candidates[0], kernel=kernel), state, held

    def _exchange(self, action, record, state, fds=()):
        query = dict(
            profile=PROFILE, nonce=str(uuid4()), action=action, **record, head=state["head"]
        )
        self.current()
        with bounded_wire(self.channel):
            send(self.channel, query, LIMIT, fds)
            with receive(self.channel, LIMIT) as (answer, rights):
                check(not rights and answer == _ack(query))
        self.current()

    def retain(self, runtime, node):
        check(self.pid == os.getpid())
        with self.lock:
            check(not self.attempted)
            self.attempted = True  # Before read/send: no uncertain re-publication.
            record, state, held = self._record(runtime, node)
            check(
                state.get("gpu_allocation_attempt") is None
                and "device-allow" not in state["operations"]
            )
            held.inspect(node.handler.native.target)
            self._exchange("retain", record, state, (held.anchor.fd, held.group.fd))
            check(self._record(runtime, node)[0] == record)
            held.inspect(node.handler.native.target)
            self.record, self.node = canonical(record), node

    def before_effect(self, runtime, node):
        check(self.pid == os.getpid())
        with self.lock:
            check(self.node is node and self.record is not None and not self.retire_attempted)
            record, state, _ = self._record(runtime, node)
            check(canonical(record) == self.record)
            self._exchange(
                "check", record, state
            )  # Deny-only live mirror, NOT a fence/current grant.
            after_record, after_state, _ = self._record(runtime, node)
            check(after_record == record and after_state == state)

    def retire(self, runtime, node):
        check(self.pid == os.getpid())
        with self.lock:
            check(self.node is node and self.record is not None)
            record, state, _ = self._record(runtime, node)
            check(
                canonical(record) == self.record
                and state.get("gpu_claim_release_result") is not None
            )
            if self.retirement_acknowledged:
                return  # Existing normal central replay was reauthorized first.
            check(not self.retire_attempted)
            self.retire_attempted = True
            self._exchange("retire", record, state)
            self.retirement_acknowledged = True


def original_s1_pin(journal, startup):
    """Borrow the caller's ORIGINAL pre-effect RO S1, never adopt by filename.

    Header/file custody only: concurrent original appends need not have the
    same head. Neither this reader nor the check creates/initializes a store.
    """
    from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs

    check(type(journal) is S1InstallJournal and journal.read_only)
    check(journal.origin_pid == os.getpid())
    with closing(S1InstallJournal(**_journal_inputs(startup), read_only=True)) as view:
        check(view.read_view_pin == journal.read_view_pin)
        journal.host_read()
        check(
            journal.read_view_pin
            == (digest(journal.read_view_args), digest(journal.header), journal._file_pin())
        )
        return journal.read_view_pin


class OriginalNativeCustodian:
    """Parent of the known original child; original S1 constrains SELF and refs."""

    def __init__(
        self,
        custody,
        publisher,
        startup,
        channel,
        *,
        original_s1=None,
        keeper_path=None,
        keeper=None,
    ):
        check(type(custody) is _Custody and type(publisher) is KernelProcessHandle)
        if keeper is not None:
            check(keeper_path is None and type(keeper) is OriginalNativeFDKeeper)
            keeper._owned()
            check(keeper.record is None and not keeper.retained and not keeper.retired)
        custody.current()
        publisher.inspect()
        self.custody, self.publisher = custody, publisher
        self.original = publisher.original
        self.startup = canonical(startup)
        self.pid, self.lock = os.getpid(), threading.RLock()
        self.finished = threading.Event()
        self.thread = threading.Thread(
            target=self._run, name="original-native-custody", daemon=True
        )
        self.held = self.record = None
        self.native_pin = self.cleanup_receipt = None
        self.original_s1 = original_s1
        self.initial_s1_pin = None if original_s1 is None else original_s1_pin(original_s1, startup)
        self.s1_pin = self.initial_s1_pin
        self.attempted = self.retired = self.failed = self.closed = False
        self.channel = publication_channel(channel.fileno())
        self.keeper = keeper
        try:
            if keeper_path is not None:
                self.keeper = OriginalNativeFDKeeper(keeper_path)
        except BaseException:
            self.channel.close()  # No native pair/effect yet, own duplicate only.
            raise
        self.policy = self._policy()

    def _policy(self):
        return (
            self.custody,
            self.publisher,
            self.original,
            self.publisher.fd,
            file_identity(os.fstat(self.publisher.fd)),
            self.startup,
            self.channel,
            file_identity(os.fstat(self.channel.fileno())),
            self.pid,
            self.lock,
            self.finished,
            self.thread,
            self.original_s1,
            self.initial_s1_pin,
            self.keeper,
        )

    def _owned(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        check(self.publisher.original == self.original)

    def start(self):
        self._owned()
        check(self.thread.ident is None)
        self.thread.start()

    def _accept(self, query, fds):
        from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs

        self._owned()
        check(not self.failed)
        shape(query, "profile nonce action reference kernel head")
        check(query["profile"] == PROFILE and query["action"] in {"retain", "check", "retire"})
        uuid(query["nonce"])
        sha(query["head"])
        self.custody.current()
        startup = json.loads(self.startup)
        # Only fixed original startup inputs select S1; never a sender path.
        with closing(S1InstallJournal(**_journal_inputs(startup), read_only=True)) as journal:
            check(self.s1_pin is None or self.s1_pin == journal.read_view_pin)
            self.s1_pin = journal.read_view_pin
            host = journal.host_read()
            creator = host["operations"]["creator"]
            plan = from_record(creator["plan"])
            check(plan.controller == self.original)
            response(creator["plan"], "creator", creator["response"])
            ref = reference(query["reference"], journal.header)
            graph = host["operations"]["gpu_references"]
            check(graph["plan"] == plan.record() and ref in graph["response"]["members"])
            # SAME held kernel PID object, only the S1 Known SELF cgroup change.
            with KernelProcessHandle(
                identity(creator["response"]["controller"]), kernel_fd=self.publisher.fd
            ) as peer:
                authenticated(self.channel, peer)
                state = read_prefix(ref, startup["execution"])
                kernel = GPUKernelSnapshot.from_record(query["kernel"])
                check(kernel.record() == state.get("deadline_kernel"))
                check(kernel.target_sha256 == ref["binding"]["target_sha256"])
                check(kernel.plan_sha256 == ref["plan_sha256"] and state["head"] == query["head"])
                record = canonical(dict(reference=ref, kernel=kernel.record()))
                if query["action"] == "retain":
                    check(type(self.keeper) is OriginalNativeFDKeeper)
                    assert self.keeper is not None
                    check(not self.attempted and self.held is None and len(fds) == 2)
                    self.attempted = True
                    check(
                        state.get("gpu_allocation_attempt") is None
                        and "device-allow" not in state["operations"]
                    )
                    for role in ("anchor", "timer"):
                        check(state["operations"]["deadline-" + role]["exit_code"] == 0)
                    self.held = RetainedNativeHandles(kernel.anchor, kernel.cgroup, fds)
                    self.record = record  # Retain BEFORE ACK/current rechecks.
                    self.native_pin = self.held, self.record
                    self.held.live()
                    self.keeper.retain(
                        json.loads(record), fds
                    )  # Independent copies BEFORE native ACK.
                else:
                    check(
                        not fds
                        and self.held is not None
                        and self.record == record
                        and not self.retired
                    )
                    check(type(self.keeper) is OriginalNativeFDKeeper)
                    assert self.keeper is not None
                    if query["action"] == "retire":
                        check(state.get("gpu_claim_release_result") is not None)
                    else:
                        self.keeper.check_current(json.loads(record))
                    assert self.held is not None
                    self.held.pins()
                check(journal.host_read() == host)
                self.custody.current()
                authenticated(self.channel, peer)
                if query["action"] == "retire":
                    # Only discard our metadata copies AFTER existing normal
                    # central/native settlement and durable claim CAS result.
                    assert self.held is not None
                    assert self.keeper is not None
                    self.keeper.retire(json.loads(record))
                    check(journal.host_read() == host)
                    self.custody.current()
                    authenticated(self.channel, peer)
                    self.held.close()
                    self.retired = True
                send(self.channel, _ack(query), LIMIT)

    def _run(self):
        try:
            self.channel.settimeout(0.2)
            while not self.finished.is_set():
                with ExitStack() as stack:
                    try:
                        query, fds = stack.enter_context(receive(self.channel, LIMIT))
                    except TimeoutError:
                        continue  # Only empty receive wait, not a failed S1/ACK.
                    with self.lock:
                        self._accept(query, fds)
        except BaseException:
            self.failed = True  # EOF/error: never discard received originals.

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            self._owned()
            check(self.held is None or self.retired)
            self.finished.set()
        if self.thread.ident is not None:
            self.thread.join(timeout=2)
        check(not self.thread.is_alive())
        if self.keeper is not None:
            self.keeper.close()
        self.channel.close()
        self.closed = True

    def recovery_original(self):
        check(self.pid == os.getpid())  # Before any fork-inherited mutex.
        with self.lock:
            return self._recovery_original()

    def cleanup_snapshot(self):
        """Cleanup needs original S1/rights, not a missing allocation FD pair.

        No pair -> only the pre-effect caller-held S1 is accepted. Existing
        complete-pair recovery remains stricter and still owns Raw/end checks.
        """
        from gpu_platform_agent.runtime_kernel_end import pidfd_exit

        check(self.pid == os.getpid())
        with self.lock:
            self._owned()
            if self.held is not None or self.record is not None:
                return self.recovery_original()[2]
            check(self.native_pin is None and self.original_s1 is not None)
            check(self.s1_pin == self.initial_s1_pin and self.initial_s1_pin is not None)
            self.custody.current()
            pidfd_exit(self.publisher)
            startup = json.loads(self.startup)
            check(original_s1_pin(self.original_s1, startup) == self.initial_s1_pin)
            host = self.original_s1.host_read()
            creator = host["operations"]["creator"]
            check(from_record(creator["plan"]).controller == self.original)
            response(creator["plan"], "creator", creator["response"])
            self.custody.current()
            pidfd_exit(self.publisher)
            check(self.original_s1.host_read() == host)
            self._owned()
            return host

    def _recovery_original(self):
        """Original dead producer + same S1/FD/raw, never a replacement owner.

        Caller holds this receiver's lock. No live producer, publication wire,
        startup Ready/current admission or timeout-based death prerequisite.
        Missing originals fail before source credentials or Owned effects.
        """
        from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs
        from gpu_platform_agent.runtime_kernel_end import pidfd_exit

        self._owned()
        check(self.record is not None and self.held is not None and self.s1_pin is not None)
        assert self.record is not None and self.held is not None
        check(self.native_pin == (self.held, self.record))
        self.custody.current()
        pidfd_exit(self.publisher)  # Same original PID object, including after wait/reap.
        if not self.retired:
            self.held.pins()  # Does not rediscover/live-inspect the exited anchor.
        record = decode_json(self.record, "original native custody")
        shape(record, "reference kernel")
        startup = json.loads(self.startup)
        with closing(S1InstallJournal(**_journal_inputs(startup), read_only=True)) as journal:
            check(journal.read_view_pin == self.s1_pin)
            host = journal.host_read()
            creator = host["operations"]["creator"]
            check(from_record(creator["plan"]).controller == self.original)
            response(creator["plan"], "creator", creator["response"])
            ref = reference(record["reference"], journal.header)
            graph = host["operations"]["gpu_references"]
            check(graph["plan"] == creator["plan"] and ref in graph["response"]["members"])
            state = read_prefix(ref, startup["execution"])
            kernel = GPUKernelSnapshot.from_record(record["kernel"])
            check(kernel.record() == state.get("deadline_kernel"))
            check(kernel.target_sha256 == ref["binding"]["target_sha256"])
            check(kernel.plan_sha256 == ref["plan_sha256"])
            check(journal.host_read() == host)
        self.custody.current()
        pidfd_exit(self.publisher)
        self._owned()
        return record, state, host

    def seal_original_inventory(self):
        """Positive producer exit -> existing S1 CAS admission cutoff only.

        No native cleanup, replacement owner, physical fence or settlement.
        Verify every original signed member before closing the complete list;
        the later Owned command must independently obtain current rights.
        """
        from gpu_platform_agent.runtime_gpu_host_references import verify_inventory
        from gpu_platform_agent.runtime_gpu_host_runtime import _journal_inputs

        check(self.pid == os.getpid())
        with self.lock:
            host = self.cleanup_snapshot()
            if "gpu_references" not in host["operations"]:
                # CPU-only is not an empty GPU inventory or physical absence.
                check("sandbox_reference" in host["operations"])
                return "NoOriginalGPUInventory"
            startup = json.loads(self.startup)
            with closing(
                S1InstallJournal(**_journal_inputs(startup), existing_only=True)
            ) as journal:
                check(journal.read_view_pin == self.s1_pin and journal.host_read() == host)
                plan = host["operations"]["creator"]["plan"]
                inventory = verify_inventory(journal, from_record(plan))
                check(self.cleanup_snapshot() == host)
                result = journal.host_gpu_reference(
                    plan, expected_inventory_sha256=digest(inventory | {"closed": False})
                )
                after = self.cleanup_snapshot()
                expected = json.loads(canonical(host))
                expected["operations"]["gpu_references"]["response"]["closed"] = True
                if result == "AdmissionClosed":
                    expected["event_head"] = digest(
                        dict(
                            previous_hash=host["event_head"],
                            body=dict(
                                phase="HostGPUReferencesClosed",
                                plan=plan,
                                reference=None,
                                inventory_sha256=digest(inventory),
                            ),
                        )
                    )
                else:
                    check(result == "AlreadyRecorded" and inventory["closed"])
                check(after == expected and journal.host_read() == after)
                return result

    def owned_declaration(self):
        """Derive existing Owned input from original startup, not caller paths."""
        from gpu_platform_agent.runtime_host_owned_command import PROFILE as OWNED_PROFILE
        from gpu_platform_agent.runtime_host_owned_command import inputs

        check(self.pid == os.getpid())
        with self.lock:
            self.seal_original_inventory()
            host = self.cleanup_snapshot()
            startup = json.loads(self.startup)
            policy = startup["execution"]["permission"]
            return inputs(
                dict(
                    profile=OWNED_PROFILE,
                    startup=startup,
                    actor=json.loads(canonical(self.custody.actor.__dict__)),
                    expected_snapshot_sha256=digest(host),
                    permissions=dict(
                        origin=policy["server"].rstrip("/"),
                        kind="allocation",
                        token_file=policy["token_file"],
                        ca_file=policy["ca_file"],
                        ca_sha256=policy["ca_sha256"],
                        connect_address=policy.get("connect_address"),
                    ),
                )
            )

    def cleanup_owned(self, owner):
        """Existing joint Owned cleanup, then positive ORIGINAL FD end metadata.

        Cleanup/receipt/end is never GPU physical release or settlement. Only a
        never-attempted grant can retire these metadata copies without the
        normal claim result. Allocated/uncertain histories retain their copies.
        """
        from gpu_platform_agent.runtime_host_owned import OwnedHostRecovery
        from gpu_platform_agent.runtime_kernel_end import cgroup_end, pidfd_exit

        check(type(owner) is OwnedHostRecovery)
        check(self.pid == os.getpid())
        with self.lock:
            snapshot = self.cleanup_snapshot()
            check(owner.gpu.actor == owner.sandbox.actor == self.custody.actor)
            check(owner.gpu.journal.read_view_pin == self.s1_pin)
            check(owner.gpu.snapshot == snapshot and owner.sandbox.snapshot == snapshot)
            check(owner.gpu.plan.record() == snapshot["operations"]["creator"]["plan"])
            inventory = snapshot["operations"]["gpu_references"]["response"]
            check(
                dict(owner.gpu.refs)
                == {ref["binding"]["target_sha256"]: ref for ref in inventory["members"]}
            )
            owner.current()
            owner._permissions()
            result = owner.cleanup()  # Original central/native/leases/CAS/journals only.
            owner._permissions()
            check(result["original_app_cleanup_recorded"] is True)
            check(self.cleanup_snapshot() == snapshot)
            if self.held is None:
                check(
                    self.record is self.native_pin is self.cleanup_receipt is None
                    and not self.retired
                )
                owner._permissions()  # Last S1 IO cannot carry cached Owned rights.
                return result | dict(
                    retained_native_end=None,
                    native_metadata_retired=False,
                    original_native_pair_available=False,
                    physical_release_verified=False,
                    settlement_authorized=False,
                )
            _, state, after = self.recovery_original()
            check(after == snapshot)
            if self.cleanup_receipt is not None:
                retained = decode_json(self.cleanup_receipt, "original metadata cleanup")
                check(self.retired and retained["head"] == state["head"])
                end = retained["end"]
            elif self.retired:
                check(state.get("gpu_claim_release_result") is not None)
                end = None  # Original normal retirement; no new end measurement.
            else:
                check(not self.retired and self.held is not None)
                assert self.held is not None
                end = dict(anchor=pidfd_exit(self.held.anchor), group=cgroup_end(self.held.group))
                owner._permissions()  # Revocation during end read cannot authorize disposal.
                _, current_state, current_host = self.recovery_original()
                check(current_state == state and current_host == snapshot)
                # Not a physical-return conclusion: discard our own metadata
                # copies only after original cleanup/end and NO grant dispatch.
                unissued = (
                    state.get("gpu_allocation_attempt") is None
                    and state.get("gpu_allocation_open") is None
                    and "device-allow" not in state["operations"]
                )
                if unissued:
                    check(type(self.keeper) is OriginalNativeFDKeeper)
                    assert self.keeper is not None and self.record is not None
                    self.keeper.retire(json.loads(self.record))
                    owner._permissions()
                    _, current_state, current_host = self.recovery_original()
                    check(current_state == state and current_host == snapshot)
                    self.cleanup_receipt = canonical(dict(head=state["head"], end=end))
                    self.held.close()
                    self.retired = True
            owner._permissions()
            return result | dict(
                retained_native_end=json.loads(canonical(end)),
                native_metadata_retired=self.retired,
                physical_release_verified=False,
                settlement_authorized=False,
            )

    def cleanup_gpu_owned(self, graph):
        """No original CPU reference: existing GPU-only app cleanup, not CPU end.

        Never choose this if CPU custody is present or unknown/corrupt. This
        creates no missing reference/pair/fact and never disposes native FDs.
        """
        from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps
        from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph

        check(type(graph) is OwnedGPUHostGraph and self.pid == os.getpid())
        with self.lock:
            snapshot = self.cleanup_snapshot()
            check("sandbox_reference" not in snapshot["operations"])
            check(graph.actor == self.custody.actor and graph.journal.read_view_pin == self.s1_pin)
            check(
                graph.snapshot == snapshot
                and graph.plan.record() == snapshot["operations"]["creator"]["plan"]
            )
            graph.current()
            graph._permissions("state")
            result = cleanup_apps(graph)
            graph._permissions("state")
            check(result["original_app_cleanup_recorded"] is True)
            check(self.cleanup_snapshot() == snapshot)
            graph._permissions("state")
            return result | dict(
                cleanup_scope="OriginalGPUOnly",
                original_cpu_reference_present=False,
                retained_native_end=None,
                native_metadata_retired=False,
                physical_release_verified=False,
                settlement_authorized=False,
            )

    def cleanup_sandbox_owned(self, sandbox):
        """Original CPU-only reference; no fabricated GPU inventory/FD/fact."""
        from gpu_platform_agent.runtime_host_owned import _sandbox_permissions, cleanup_sandbox
        from gpu_platform_agent.runtime_sandbox_host_recovery import OwnedSandboxHost

        check(type(sandbox) is OwnedSandboxHost and self.pid == os.getpid())
        with self.lock:
            snapshot = self.cleanup_snapshot()
            check("gpu_references" not in snapshot["operations"])
            check(sandbox.snapshot == snapshot and sandbox.actor == self.custody.actor)
            check(sandbox.journal.read_view_pin == self.s1_pin)
            check(sandbox.plan.record() == snapshot["operations"]["creator"]["plan"])
            result = cleanup_sandbox(sandbox)
            check(result["original_app_cleanup_recorded"] is True)
            check(self.cleanup_snapshot() == snapshot)
            _sandbox_permissions(sandbox)  # Recheck only, never dispatch cleanup twice.
            return result | dict(
                cleanup_scope="OriginalCPUOnly",
                original_gpu_inventory_present=False,
                retained_native_end=None,
                native_metadata_retired=False,
                physical_release_verified=False,
                settlement_authorized=False,
            )

    def recover_raw(self, *, capability="allocation", flush=False, committed_prefix_only=False):
        """Same original source + already committed raw; no facts/Close creation."""
        check(self.pid == os.getpid())
        from gpu_platform_agent.runtime_allocation_raw import recovery_options
        from gpu_platform_agent.runtime_allocation_recovery import PROFILE as ALLOCATION
        from gpu_platform_agent.runtime_allocation_recovery import RuntimeAllocationRawRecovery
        from gpu_platform_agent.runtime_release_recovery import PROFILE as RELEASE
        from gpu_platform_agent.runtime_release_recovery import ROWS, RuntimeReleaseRawRecovery

        recovery_options(
            capability=capability, flush=flush, committed_prefix_only=committed_prefix_only
        )
        with self.lock:
            record, state, _ = self.recovery_original()
            check(committed_prefix_only or state.get("gpu_allocation_close") is not None)
            ref = record["reference"]
            execution = json.loads(self.startup)["execution"]
            value = dict(directory=ref["directory"], bootstrap_sha256=ref["bootstrap_sha256"])
            cls: type[RuntimeAllocationRawRecovery] | type[RuntimeReleaseRawRecovery]
            if capability == "allocation":
                value.update(profile=ALLOCATION, source=execution["source"])
                cls = RuntimeAllocationRawRecovery
            else:
                check(state.get(ROWS[capability]))
                original = (
                    execution["operating_release"]
                    if capability == "operational_release"
                    else execution["release_sources"][capability]
                )
                value.update(
                    profile=RELEASE,
                    capability=capability,
                    source=original["source"],
                    session_id=original["session_id"],
                    source_declaration_sha256=digest(original["source"]),
                )
                cls = RuntimeReleaseRawRecovery
            recovery = (
                RuntimeAllocationRawRecovery(value, parent_custody=self, committed_prefix_only=True)
                if committed_prefix_only
                else cls(value, parent_custody=self)
            )
            with closing(recovery):
                self.recovery_original()
                result = recovery.flush() if flush else recovery.recover()
                self.recovery_original()
            return result | dict(
                original_parent_custody_retained=True,
                physical_release_verified=False,
                settlement_authorized=False,
            )


def publisher_for(issuer):
    """Exact original host admission only; legacy standalone path unchanged."""
    from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission

    admission = issuer.creation_lease.owner.gpu_host_admission
    if admission is None:
        return None
    check(type(admission) is OriginalGPUHostAdmission)
    runtime = admission.runtime
    runtime._local()
    publisher = runtime.native_publisher
    check(publisher is None or type(publisher) is OriginalNativePublisher)
    return None if publisher is None else (publisher, runtime)
