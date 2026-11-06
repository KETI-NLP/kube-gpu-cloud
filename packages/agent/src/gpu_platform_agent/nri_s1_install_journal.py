"""Private durable S1 CREATE intent/response journal; no Kubernetes write path."""

import copy
import json
import os
import sqlite3
import stat
import threading
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_preflight import _directory_chain
from gpu_platform_agent.nri_s1_review import pilot_scope, review_candidate
from gpu_platform_agent.nri_s1_rollback import _identity, _uuid, review_rollback

CREATE_ORDER = {
    "Namespace": 0,
    "ServiceAccount": 1,
    "ConfigMap": 2,
    "Role": 3,
    "ClusterRole": 4,
    "RoleBinding": 5,
    "ClusterRoleBinding": 6,
    "DaemonSet": 7,
    "Job": 8,
}
ZERO = "0" * 64


def _private_directory(directory):
    info = os.lstat(directory)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_mode & 0o077 == 0
        and _directory_chain(directory, os.geteuid()),
        "S1InstallPrivateDirectoryRequired",
    )


def _private_database(path):
    info = os.lstat(path)
    check(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and info.st_mode & 0o077 == 0,
        "S1InstallPrivateJournalRequired",
    )


class S1InstallJournal:
    """One attempt per pre-created private directory; no automatic CREATE retry."""

    def __init__(
        self,
        directory,
        registered,
        items,
        attempt_id,
        *,
        pilot_target=None,
        admission_receipt_sha256=None,
        admission_expected_subject=None,
        read_only=False,
        existing_only=False,
        host_bootstrap=None,
    ):
        check(type(read_only) is bool, "S1InstallReadOnlyInvalid")
        check(type(existing_only) is bool and not (read_only and existing_only))
        if host_bootstrap is not None:
            from gpu_platform_agent.runtime_gpu_host_bootstrap import declaration

            host_bootstrap = declaration(host_bootstrap)
            check(
                registered
                is items
                is pilot_target
                is admission_receipt_sha256
                is admission_expected_subject
                is None,
                "S1HostBootstrapCannotAdoptObserver",
            )
            scope = host_bootstrap["target"]
            items = []
            review = {"manifest_digest": digest(host_bootstrap)}
        else:
            registration(registered)
            node_name = (
                pilot_scope(pilot_target, registered)[2]
                if pilot_target is not None
                else "workstation1"
            )
            review = review_candidate(
                items, registered, node_name=node_name, pilot_target=pilot_target
            )
            scope = registered["registration"]["scope"]
        _uuid(attempt_id)
        self.candidate_items = copy.deepcopy(items)
        self.items = sorted(
            self.candidate_items,
            key=lambda row: (CREATE_ORDER[row["kind"]], row["metadata"]["name"]),
        )
        self.rows = {_identity(row): row for row in self.items}
        self.header = {
            "attempt_id": attempt_id,
            "manifest_digest": review["manifest_digest"],
            "cluster_uid": scope["cluster_uid"],
            "node_uid": scope["node_uid"],
            "boot_id": scope["boot_id"],
        }
        if host_bootstrap is not None:
            self.header["host_bootstrap"] = host_bootstrap
        if pilot_target is not None:
            self.header["pilot_target_digest"] = digest(pilot_target)
            self.header["preexisting_namespace_uids"] = review["preexisting_namespace_uids"]
        if admission_receipt_sha256 is not None or admission_expected_subject is not None:
            check(
                pilot_target is not None
                and type(admission_receipt_sha256) is str
                and len(admission_receipt_sha256) == 64
                and all(value in "0123456789abcdef" for value in admission_receipt_sha256)
                and type(admission_expected_subject) is str
                and 0 < len(admission_expected_subject) <= 256
                and admission_expected_subject.strip() == admission_expected_subject,
                "S1InstallAdmissionReceiptBindingInvalid",
            )
            self.header["admission_receipt_sha256"] = admission_receipt_sha256
            self.header["admission_expected_subject"] = admission_expected_subject
        self.pilot_target = copy.deepcopy(pilot_target)
        self.registered = copy.deepcopy(registered)
        self.admission_receipt_verified = False
        self.read_only = read_only
        self.existing_only = existing_only
        self.directory = Path(directory)
        _private_directory(self.directory)
        path = self.directory / "s1-install.sqlite"
        if not read_only and not existing_only:
            try:
                fd = os.open(
                    path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                    0o600,
                )
            except FileExistsError:
                pass
            else:
                os.close(fd)
                parent = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
        _private_database(path)
        self.origin_pid, self.origin_thread = os.getpid(), threading.get_ident()
        self.read_view_args = dict(
            directory=str(self.directory),
            registered=self.registered,
            items=self.candidate_items,
            attempt_id=attempt_id,
            pilot_target=self.pilot_target,
            admission_receipt_sha256=admission_receipt_sha256,
            admission_expected_subject=admission_expected_subject,
        )
        if host_bootstrap is not None:
            self.read_view_args.update(items=None, host_bootstrap=host_bootstrap)
        self.read_view_pin = (digest(self.read_view_args), digest(self.header), self._file_pin())
        uri = read_only or existing_only
        database = path.as_uri() + ("?mode=ro" if read_only else "?mode=rw") if uri else path
        self.c = sqlite3.connect(database, timeout=5, isolation_level=None, uri=uri)
        try:
            if read_only:
                self.c.execute("PRAGMA query_only=ON")
                self._validate()
                return
            if existing_only:
                # Original recovery may append to this same store, but cannot
                # create/initialize/migrate a replacement after producer loss.
                self.c.execute("PRAGMA synchronous=EXTRA")
                self._validate()
                check(
                    self.read_view_pin
                    == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                    "S1InstallReadViewChanged",
                )
                return
            self.c.execute("PRAGMA journal_mode=DELETE")
            self.c.execute("PRAGMA synchronous=EXTRA")
            self.c.execute("PRAGMA max_page_count=16384")
            self.c.executescript("""
                CREATE TABLE IF NOT EXISTS scope(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL,
                    previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS scope_update BEFORE UPDATE ON scope
                    BEGIN SELECT RAISE(ABORT,'immutable scope'); END;
                CREATE TRIGGER IF NOT EXISTS scope_delete BEFORE DELETE ON scope
                    BEGIN SELECT RAISE(ABORT,'retained scope'); END;
                CREATE TRIGGER IF NOT EXISTS event_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable install event'); END;
                CREATE TRIGGER IF NOT EXISTS event_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'retained install event'); END;
            """)
            self.c.execute("BEGIN IMMEDIATE")
            try:
                old = self.c.execute("SELECT body FROM scope").fetchall()
                expected = canonical(self.header).decode()
                check(not old or old == [(expected,)], "S1InstallScopeChanged")
                if not old:
                    self.c.execute("INSERT INTO scope VALUES (1,?)", (expected,))
                self.c.commit()
            except BaseException:
                self.c.rollback()
                raise
            self._validate()
        except BaseException:
            self.c.close()
            raise

    def close(self):
        self.c.close()

    def require_host_launch_allowed(self):
        """Deny-only current marker; never termination or GPU return evidence."""
        from gpu_platform_agent.incident_native_retirement import require_launch_allowed

        require_launch_allowed(self.directory)

    def _file_pin(self):
        fields = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink")
        return tuple(
            tuple(getattr(os.lstat(path), field) for field in fields)
            for path in (self.directory, self.directory / "s1-install.sqlite")
        )

    def host_read(self):
        """SAME retained S1, read-only worker connection; never cross-thread SQLite.

        No CREATE/migrate, adoption, positive permission or effect. Re-read the
        immutable history and deny marker; do not cache a positive snapshot.
        The original writable connection/thread remains unchanged.
        """
        check(os.getpid() == self.origin_pid, "S1InstallReadViewForked")

        def current():
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )

        current()
        if threading.get_ident() == self.origin_thread:
            result = self.host_status()
        else:
            reader = S1InstallJournal(**self.read_view_args, read_only=True)
            try:
                check(reader.read_view_pin == self.read_view_pin, "S1InstallReadViewChanged")
                result = reader.host_status()
            finally:
                reader.close()
        current()
        return result

    def _validate_full(self):
        """Reconstruct intent/response state and hash head from immutable rows."""
        check(
            self.c.execute("SELECT body FROM scope").fetchall()
            == [(canonical(self.header).decode(),)],
            "S1InstallScopeChanged",
        )
        if "host_bootstrap" in self.header:
            from gpu_platform_agent.runtime_gpu_host_bootstrap import declaration

            bootstrap = declaration(self.header["host_bootstrap"])
            check(
                self.items == self.candidate_items == []
                and self.rows == {}
                and self.registered is self.pilot_target is None
                and digest(bootstrap) == self.header["manifest_digest"],
                "S1HostBootstrapChanged",
            )
        states: dict[tuple, dict] = {}
        host: dict[str, dict] = {}
        previous = ZERO
        rows = self.c.execute(
            "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
        ).fetchall()
        for index, (seq, raw, before, head) in enumerate(rows, 1):
            event = json.loads(raw)
            check(
                seq == index
                and raw == canonical(event).decode()
                and before == previous
                and head == digest({"previous_hash": before, "body": event}),
                "S1InstallJournalCorrupt",
            )
            if event.get("phase") in {"HostCRIIntent", "HostCRIResult"}:
                from gpu_platform_agent.runtime_host_cri_custody import event as cri_event

                cri_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {
                "NodeParentStopIntent",
                "NodeParentStopJob",
                "NodeParentStopResult",
            }:
                from gpu_platform_agent.runtime_node_parent_stop import event as node_stop_event

                node_stop_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {
                "HostGPUReference",
                "HostGPUReferencesClosed",
            }:
                from gpu_platform_agent.runtime_gpu_host_references import event as gpu_event

                gpu_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") == "HostSandboxReference":
                from gpu_platform_agent.runtime_sandbox_host_reference import event as sandbox_event

                sandbox_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {
                "HostRootDetachIntent",
                "HostRootDetachResult",
            }:
                from gpu_platform_agent.runtime_gpu_root_detach import event as root_detach_event

                root_detach_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {
                "HostParentStopIntent",
                "HostParentStopJob",
                "HostParentStopResult",
            }:
                from gpu_platform_agent.runtime_gpu_parent_stop import event as parent_stop_event

                parent_stop_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {
                "HostCreatorStopIntent",
                "HostCreatorStopJob",
                "HostCreatorStopResult",
            }:
                from gpu_platform_agent.runtime_gpu_host_stop import event as stop_event

                stop_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {
                "HostDaemonIntent",
                "HostDaemonKnown",
                "HostDaemonStopIntent",
                "HostDaemonExited",
            }:
                from gpu_platform_agent.runtime_gpu_host_daemon import event as daemon_event

                daemon_event(event, host, self.header)
                previous = head
                continue
            if event.get("phase") in {"HostIntent", "HostKnown"}:
                from gpu_platform_agent.runtime_gpu_host_plan import ROLES, response, validate

                check(
                    set(event) == {"phase", "operation", "plan", "response"}, "S1HostEventInvalid"
                )
                role, plan = event["operation"], event["plan"]
                validate(plan, self.header)
                check(role in ROLES, "S1HostOrderInvalid")
                self._host_prerequisites(states)
                check(
                    not host or all(s["plan"] == plan for s in host.values()), "S1HostPlanChanged"
                )
                if event["phase"] == "HostIntent":
                    check(
                        event["response"] is None and role not in host and role == ROLES[len(host)],
                        "S1HostOrderInvalid",
                    )
                    check(
                        all(s["response"] is not None for s in host.values()),
                        "S1HostUnknownOutcome",
                    )
                    host[role] = {"plan": plan, "response": None}
                else:
                    check(role in host and host[role]["response"] is None, "S1HostIntentRequired")
                    response(plan, role, event["response"])
                    if role == "creator":
                        check(
                            event["response"]["invocation"]
                            != host["parent"]["response"]["invocation"],
                            "S1HostInvocationReused",
                        )
                    host[role]["response"] = event["response"]
                previous = head
                continue
            check(not host, "S1HostKubeOrderInvalid")
            key = (event.get("kind"), event.get("namespace"), event.get("name"))
            check(key in self.rows, "S1InstallJournalCorrupt")
            candidate = self.rows[key]
            check(
                event.get("request_digest") == digest(candidate),
                "S1InstallJournalCorrupt",
            )
            if event.get("phase") == "Intent":
                check(
                    set(event)
                    == {"phase", "kind", "namespace", "name", "request_digest", "request"}
                    and event["request"] == candidate
                    and key not in states
                    and len(states) < len(self.items)
                    and key == _identity(self.items[len(states)])
                    and all(value["response"] is not None for value in states.values()),
                    "S1InstallJournalCorrupt",
                )
                states[key] = {"response": None}
            else:
                check(
                    event.get("phase") == "Response"
                    and set(event)
                    == {"phase", "kind", "namespace", "name", "request_digest", "response"}
                    and key in states
                    and states[key]["response"] is None,
                    "S1InstallJournalCorrupt",
                )
                self._validate_response(candidate, event["response"])
                states[key]["response"] = event["response"]
            previous = head
        return states, host, previous

    def _validate(self):
        states, _, head = self._validate_full()
        return states, head

    def host_status(self):
        """Pre-CID retained install metadata, NEVER permission/custody/release."""
        _, host, head = self._validate_full()
        return {
            "event_head": head,
            "operations": copy.deepcopy(host),
            "unknown_request_outcome": self._host_unknown(host),
            "allocation_authority_verified": False,
            "physical_release_verified": False,
            "settlement_authorized": False,
            **(
                {"node_bootstrap_only": True, "observer_create_verified": False}
                if "host_bootstrap" in self.header
                else {}
            ),
        }

    def _host_prerequisites(self, states):
        if "host_bootstrap" in self.header:
            # Explicit, independently bound node profile, NOT all([]) authority.
            check(not states and not self.items, "S1HostBootstrapCannotAdoptObserver")
        else:
            check(
                len(states) == len(self.items)
                and all(s["response"] is not None for s in states.values()),
                "S1HostKubeIncomplete",
            )

    @staticmethod
    def _host_unknown(host):
        from gpu_platform_agent.runtime_gpu_host_daemon import unknown
        from gpu_platform_agent.runtime_host_cri_custody import unknown as cri_unknown

        return unknown(host) or cri_unknown(host)

    def host_cri_event(self, plan, execution_sha256, member, method, phase, raw):
        """Private first wire before RPC, same immutable SQLite/atomic writer.

        Exact duplicate is historical only, not a permission to resend. New
        events are validated against the complete original history in the same
        transaction. Worker views never create/rebase a database or key.
        """
        check(not self.read_only, "S1InstallJournalReadOnly")
        check(os.getpid() == self.origin_pid, "S1InstallReadViewForked")
        check(
            self.read_view_pin
            == (digest(self.read_view_args), digest(self.header), self._file_pin()),
            "S1InstallReadViewChanged",
        )
        if threading.get_ident() != self.origin_thread:
            view = object.__new__(S1InstallJournal)
            view.__dict__ = self.__dict__.copy()
            view.origin_thread = threading.get_ident()
            view.c = sqlite3.connect(
                (self.directory / "s1-install.sqlite").as_uri() + "?mode=rw",
                timeout=5,
                isolation_level=None,
                uri=True,
            )
            try:
                view.c.execute("PRAGMA synchronous=EXTRA")
                result = view.host_cri_event(plan, execution_sha256, member, method, phase, raw)
            finally:
                view.close()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            return result
        from gpu_platform_agent.runtime_host_cri_custody import PHASES, encoded, event

        check(phase in PHASES and type(raw) is bytes, "S1HostCRIInvalid")
        value = json.loads(
            canonical(
                dict(
                    phase=phase,
                    plan=plan,
                    execution_sha256=execution_sha256,
                    member=member,
                    method=method,
                    wire_base64=encoded(raw),
                )
            )
        )
        self.c.execute("BEGIN IMMEDIATE")
        try:
            _, host, head = self._validate_full()
            old = [
                json.loads(row[0])
                for row in self.c.execute("SELECT body FROM events ORDER BY seq")
                if json.loads(row[0]).get("phase") == phase
                and json.loads(row[0]).get("execution_sha256") == execution_sha256
                and json.loads(row[0]).get("method") == method
            ]
            if old:
                check(old == [value], "S1HostCRIConflict")
                result = "AlreadyRecorded"
            else:
                event(value, host, self.header)
                self._append(value, head)
                result = "Recorded"
            self._validate_full()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def host_cri_wire(self, execution_sha256, method, phase):
        """Explicit PRIVATE raw lookup only; status/read never expose env/wire.

        No intent completion, discovery or native/current permission. Validate
        the original entire chain and store identity before and after reading.
        """
        from gpu_platform_evidence.node_observation import sha

        from gpu_platform_agent.runtime_host_cri_custody import METHODS, PHASES, decoded

        sha(execution_sha256)
        check(method in METHODS and phase in PHASES, "S1HostCRIInvalid")
        check(os.getpid() == self.origin_pid, "S1InstallReadViewForked")
        check(
            self.read_view_pin
            == (digest(self.read_view_args), digest(self.header), self._file_pin()),
            "S1InstallReadViewChanged",
        )
        if threading.get_ident() != self.origin_thread:
            reader = S1InstallJournal(**self.read_view_args, read_only=True)
            try:
                check(reader.read_view_pin == self.read_view_pin, "S1InstallReadViewChanged")
                result = reader.host_cri_wire(execution_sha256, method, phase)
            finally:
                reader.close()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            return result
        self.c.execute("BEGIN")
        try:
            self._validate_full()
            values = [
                json.loads(row[0])
                for row in self.c.execute("SELECT body FROM events ORDER BY seq")
                if json.loads(row[0]).get("phase") == phase
                and json.loads(row[0]).get("execution_sha256") == execution_sha256
                and json.loads(row[0]).get("method") == method
            ]
            check(len(values) <= 1, "S1HostCRIConflict")
            raw = None if not values else decoded(values[0]["wire_base64"])
            self._validate_full()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            self.c.commit()
            return raw
        except BaseException:
            self.c.rollback()
            raise

    def host_gpu_reference(
        self, plan, reference=None, *, expected_inventory_sha256=None, expected_head=None
    ):
        """Pre-effect reference/closed cutoff in SAME store; no schema/init/key.

        Native workers use their own rw connection to the already pinned file.
        The original thread's connection is never transferred or replaced.
        BEGIN IMMEDIATE serializes admission and closure across connections.
        """
        check(not self.read_only, "S1InstallJournalReadOnly")
        if expected_head is not None:
            from gpu_platform_evidence.node_observation import sha

            sha(expected_head)
        check(os.getpid() == self.origin_pid, "S1InstallReadViewForked")
        check(
            self.read_view_pin
            == (digest(self.read_view_args), digest(self.header), self._file_pin()),
            "S1InstallReadViewChanged",
        )
        if threading.get_ident() != self.origin_thread:
            view = object.__new__(S1InstallJournal)
            view.__dict__ = self.__dict__.copy()
            view.origin_thread = threading.get_ident()
            path = (self.directory / "s1-install.sqlite").as_uri() + "?mode=rw"
            view.c = sqlite3.connect(path, timeout=5, isolation_level=None, uri=True)
            try:
                view.c.execute("PRAGMA synchronous=EXTRA")
                check(
                    view.read_view_pin
                    == (digest(view.read_view_args), digest(view.header), view._file_pin()),
                    "S1InstallReadViewChanged",
                )
                result = view.host_gpu_reference(
                    plan,
                    reference,
                    expected_inventory_sha256=expected_inventory_sha256,
                    expected_head=expected_head,
                )
            finally:
                view.close()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            return result
        from gpu_platform_agent.runtime_gpu_host_references import event as gpu_event

        phase = "HostGPUReference" if reference is not None else "HostGPUReferencesClosed"
        value = json.loads(
            canonical(
                dict(
                    phase=phase,
                    plan=plan,
                    reference=reference,
                    inventory_sha256=expected_inventory_sha256,
                )
            )
        )
        self.c.execute("BEGIN IMMEDIATE")
        try:
            _, host, head = self._validate_full()
            check(expected_head is None or head == expected_head, "S1GPUReferenceHeadChanged")
            old = host.get("gpu_references")
            result = None
            if old is not None:
                check(old["plan"] == value["plan"], "S1HostPlanChanged")
                inventory = old["response"]
                if reference is not None:
                    check(not inventory["closed"], "S1GPUReferencesClosed")
                    if reference in inventory["members"]:
                        check(expected_inventory_sha256 is None, "S1GPUReferenceConflict")
                        result = "AlreadyRecorded"
                elif inventory["closed"]:
                    check(
                        expected_inventory_sha256 == digest(inventory | {"closed": False}),
                        "S1GPUReferenceConflict",
                    )
                    result = "AlreadyRecorded"
            if result is None:
                gpu_event(value, host, self.header)
                check(
                    self.read_view_pin
                    == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                    "S1InstallReadViewChanged",
                )
                self._append(value, head)
                result = "ReferenceDurable" if reference is not None else "AdmissionClosed"
            self._validate_full()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def host_sandbox_reference(self, plan, reference):
        """Original CPU bootstrap reference in SAME pinned store, pre-effect.

        Exact replay is metadata only. Conflicting/rebound/late new references
        fail; a lost acknowledgement never creates another native attempt.
        """
        check(not self.read_only, "S1InstallJournalReadOnly")
        check(os.getpid() == self.origin_pid, "S1InstallReadViewForked")
        check(
            self.read_view_pin
            == (digest(self.read_view_args), digest(self.header), self._file_pin()),
            "S1InstallReadViewChanged",
        )
        if threading.get_ident() != self.origin_thread:
            view = object.__new__(S1InstallJournal)
            view.__dict__ = self.__dict__.copy()
            view.origin_thread = threading.get_ident()
            path = (self.directory / "s1-install.sqlite").as_uri() + "?mode=rw"
            view.c = sqlite3.connect(path, timeout=5, isolation_level=None, uri=True)
            try:
                view.c.execute("PRAGMA synchronous=EXTRA")
                result = view.host_sandbox_reference(plan, reference)
            finally:
                view.close()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            return result
        from gpu_platform_agent.runtime_sandbox_host_reference import event as sandbox_event

        value = json.loads(
            canonical(dict(phase="HostSandboxReference", plan=plan, reference=reference))
        )
        self.c.execute("BEGIN IMMEDIATE")
        try:
            _, host, head = self._validate_full()
            old = host.get("sandbox_reference")
            if old is not None:
                check(
                    old == {"plan": value["plan"], "response": value["reference"]},
                    "S1SandboxReferenceConflict",
                )
                result = "AlreadyRecorded"
            else:
                sandbox_event(value, host, self.header)
                check(
                    self.read_view_pin
                    == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                    "S1InstallReadViewChanged",
                )
                self._append(value, head)
                result = "ReferenceDurable"
            self._validate_full()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def host_daemon_event(self, plan, request, phase, answer=None):
        """Existing private S1 CAS; accepted process identity is not GPU rights."""
        from gpu_platform_agent.runtime_gpu_host_daemon import event as daemon_event

        check(not self.read_only, "S1InstallJournalReadOnly")
        value = json.loads(
            canonical(dict(phase=phase, plan=plan, request=request, response=answer))
        )
        check(
            phase
            in {"HostDaemonIntent", "HostDaemonKnown", "HostDaemonStopIntent", "HostDaemonExited"},
            "S1HostDaemonPhaseInvalid",
        )
        check(phase != "HostDaemonIntent" or answer is None, "S1HostDaemonResponseConflict")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            _, host, head = self._validate_full()
            old = host.get("daemon")
            if old is not None:
                check(
                    old["plan"] == value["plan"] and old["request"] == value["request"],
                    "S1HostDaemonChanged",
                )
                if phase == "HostDaemonIntent":
                    result = (
                        "AlreadyRecorded"
                        if old["response"] is not None
                        else "UnknownRequestOutcome"
                    )
                elif phase == "HostDaemonKnown" and old["response"] is not None:
                    check(old["response"] == value["response"], "S1HostDaemonResponseConflict")
                    result = "AlreadyRecorded"
                elif phase == "HostDaemonStopIntent" and old["stop_requested"]:
                    check(value["response"] == old["stop_origin"], "S1HostDaemonResponseConflict")
                    result = "AlreadyRecorded" if old["exited"] else "UnknownRequestOutcome"
                elif phase == "HostDaemonExited" and old["exited"]:
                    check(
                        value["response"] == {"exit_code": old["exit_code"]},
                        "S1HostDaemonResponseConflict",
                    )
                    result = "AlreadyRecorded"
                else:
                    result = None
            else:
                result = None
            if result is None:
                daemon_event(value, host, self.header)
                self._append(value, head)
                result = "IntentDurable" if phase.endswith("Intent") else "ResponseDurable"
            self._validate_full()
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def host_creator_stop_event(self, plan, operator, phase, answer=None):
        return self._host_stop_event(plan, operator, phase, answer, role="creator")

    def host_node_parent_stop_event(self, plan, operator, phase, answer=None):
        return self._host_stop_event(plan, operator, phase, answer, role="node_parent")

    def host_parent_stop_event(self, plan, operator, prerequisites, phase, answer=None):
        return self._host_stop_event(
            plan, operator, phase, answer, role="parent", prerequisites=prerequisites
        )

    def host_root_detach_event(self, plan, operator, prerequisites, phase, answer=None):
        return self._host_stop_event(
            plan, operator, phase, answer, role="root_detach", prerequisites=prerequisites
        )

    def _host_stop_event(self, plan, operator, phase, answer, *, role, prerequisites=None):
        check(not self.read_only, "S1InstallJournalReadOnly")
        check(os.getpid() == self.origin_pid, "S1InstallReadViewForked")
        check(
            self.read_view_pin
            == (digest(self.read_view_args), digest(self.header), self._file_pin()),
            "S1InstallReadViewChanged",
        )
        if threading.get_ident() != self.origin_thread:
            # Existing pinned file only; no constructor/schema/migrate. Same
            # worker rw pattern as original host_gpu_reference, own connection.
            view = object.__new__(S1InstallJournal)
            view.__dict__ = self.__dict__.copy()
            view.origin_thread = threading.get_ident()
            path = (self.directory / "s1-install.sqlite").as_uri() + "?mode=rw"
            view.c = sqlite3.connect(path, timeout=5, isolation_level=None, uri=True)
            try:
                view.c.execute("PRAGMA synchronous=EXTRA")
                result = view._host_stop_event(
                    plan, operator, phase, answer, role=role, prerequisites=prerequisites
                )
            finally:
                view.close()
            check(
                self.read_view_pin
                == (digest(self.read_view_args), digest(self.header), self._file_pin()),
                "S1InstallReadViewChanged",
            )
            return result
        from gpu_platform_agent.runtime_gpu_host_plan import (
            GPUHostRecoveryPlan,
            from_record,
            identity,
        )

        if role == "creator":
            from gpu_platform_agent.runtime_gpu_host_stop import PHASES, event
        elif role == "node_parent":
            from gpu_platform_agent.runtime_node_parent_stop import PHASES, event
        elif role == "root_detach":
            from gpu_platform_agent.runtime_gpu_root_detach import PHASES, event
        else:
            check(role == "parent", "S1HostStopRoleInvalid")
            from gpu_platform_agent.runtime_gpu_parent_stop import PHASES, event

        check(not self.read_only, "S1InstallJournalReadOnly")
        check(phase in PHASES, "S1HostStopPhaseInvalid")
        value = json.loads(
            canonical(dict(phase=phase, plan=plan, operator=operator, response=answer))
        )
        if role in {"parent", "root_detach"}:
            value["prerequisites"] = json.loads(canonical(prerequisites))
        GPUHostRecoveryPlan(from_record(value["plan"]), identity(value["operator"]))
        check(not phase.endswith("Intent") or answer is None, "S1HostStopResponseConflict")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            _, host, head = self._validate_full()
            old = host.get("root_detach" if role == "root_detach" else role + "_stop")
            if old is not None:
                check(old["plan"] == value["plan"], "S1HostStopPlanChanged")
                if role in {"parent", "root_detach"}:
                    check(
                        canonical(old["prerequisites"]) == canonical(value["prerequisites"]),
                        "S1HostStopProofChanged",
                    )
                if phase.endswith("Intent"):
                    result = (
                        "AlreadyRecorded"
                        if old["response"] is not None
                        else "UnknownRequestOutcome"
                    )
                else:
                    check(old["operator"] == value["operator"], "S1HostStopOperatorChanged")
                    if phase.endswith("Job") and old["job"] is not None:
                        check(
                            value["response"] == {"job": old["job"]}, "S1HostStopResponseConflict"
                        )
                        result = "AlreadyRecorded"
                    elif phase.endswith("Result") and old["response"] is not None:
                        check(
                            canonical(value["response"]) == canonical(old["response"]),
                            "S1HostStopResponseConflict",
                        )
                        result = "AlreadyRecorded"
                    else:
                        result = None
            else:
                result = None
            if result is None:
                event(value, host, self.header)
                self._append(value, head)
                result = "IntentDurable" if phase.endswith("Intent") else "ResponseDurable"
            self._validate_full()
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def _host_event(self, plan, role, answer, *, known):
        from gpu_platform_agent.runtime_gpu_host_plan import ROLES, response, validate

        check(not self.read_only, "S1InstallJournalReadOnly")
        validate(plan, self.header)
        check(role in ROLES, "S1HostRoleInvalid")
        plan = json.loads(canonical(plan))
        if known:
            response(plan, role, answer)
            answer = json.loads(canonical(answer))
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, host, head = self._validate_full()
            if not known:
                # Same SQLite writer serialization as pre-native retirement:
                # either FIRST intent wins (retirement refuses), or the durable
                # marker wins (no new host intent/effect may start).
                self.require_host_launch_allowed()
            self._host_prerequisites(states)
            check(not host or all(s["plan"] == plan for s in host.values()), "S1HostPlanChanged")
            old = host.get(role)
            if known:
                check(old is not None, "S1HostIntentRequired")
                if old["response"] is not None:
                    check(old["response"] == answer, "S1HostResponseConflict")
                    result = "AlreadyRecorded"
                else:
                    self._append(
                        {"phase": "HostKnown", "operation": role, "plan": plan, "response": answer},
                        head,
                    )
                    result = "ResponseDurable"
            elif old is not None:
                result = (
                    "AlreadyRecorded" if old["response"] is not None else "UnknownRequestOutcome"
                )
            else:
                check(
                    role == ROLES[len(host)]
                    and all(s["response"] is not None for s in host.values()),
                    "S1HostOrderOrUnknown",
                )
                self._append(
                    {"phase": "HostIntent", "operation": role, "plan": plan, "response": None}, head
                )
                result = "IntentDurable"
            self._validate_full()
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def begin_host_install(self, plan, role):
        return self._host_event(plan, role, None, known=False)

    def record_host_response(self, plan, role, answer):
        return self._host_event(plan, role, answer, known=True)

    @staticmethod
    def _validate_response(candidate, response):
        check(
            type(response) is dict and len(canonical(response)) <= 131072,
            "S1InstallResponseInvalid",
        )
        metadata = response.get("metadata")
        check(
            response.get("apiVersion") == candidate["apiVersion"]
            and response.get("kind") == candidate["kind"]
            and type(metadata) is dict
            and metadata.get("name") == candidate["metadata"]["name"]
            and metadata.get("namespace") == candidate["metadata"].get("namespace")
            and metadata.get("deletionTimestamp") is None,
            "S1InstallResponseInvalid",
        )
        _uuid(metadata.get("uid"))

    def _append(self, event, previous):
        raw = canonical(event).decode()
        check(len(raw) <= 131072, "S1InstallEventTooLarge")
        head = digest({"previous_hash": previous, "body": event})
        self.c.execute(
            "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES (?,?,?,?)",
            (self.c.execute("SELECT count(*) FROM events").fetchone()[0] + 1, raw, previous, head),
        )
        return head

    def begin_create(self, row):
        """Persist an intent; a repeated call never authorizes another POST."""
        check(not self.read_only, "S1InstallJournalReadOnly")
        key = _identity(row)
        check(key in self.rows and row == self.rows[key], "S1InstallObjectMismatch")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            if key in states:
                result = (
                    "AlreadyRecorded"
                    if states[key]["response"] is not None
                    else "UnknownRequestOutcome"
                )
            else:
                check(
                    len(states) < len(self.items)
                    and key == _identity(self.items[len(states)])
                    and all(value["response"] is not None for value in states.values()),
                    "S1InstallCreateOrderOrUnknown",
                )
                self._append(
                    {
                        "phase": "Intent",
                        "kind": key[0],
                        "namespace": key[1],
                        "name": key[2],
                        "request_digest": digest(row),
                        "request": row,
                    },
                    head,
                )
                result = "IntentDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_response(self, row, response):
        """Persist only a matching returned CREATE object, or replay exactly."""
        check(not self.read_only, "S1InstallJournalReadOnly")
        key = _identity(row)
        check(key in self.rows and row == self.rows[key], "S1InstallObjectMismatch")
        self._validate_response(row, response)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            check(key in states, "S1InstallIntentRequired")
            old = states[key]["response"]
            if old is not None:
                check(old == response, "S1InstallResponseConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "Response",
                        "kind": key[0],
                        "namespace": key[1],
                        "name": key[2],
                        "request_digest": digest(row),
                        "response": response,
                    },
                    head,
                )
                result = "ResponseDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def snapshot(self):
        states, host, head = self._validate_full()
        return {
            "attempt_id": self.header["attempt_id"],
            "manifest_digest": self.header["manifest_digest"],
            "event_head": head,
            "created_responses": sum(value["response"] is not None for value in states.values()),
            "unknown_request_outcome": any(value["response"] is None for value in states.values())
            or self._host_unknown(host),
            "create_authorized": False,
            "rollback_authorized": False,
            **({"host_installation_pending": True} if host else {}),
        }

    def create_progress(self):
        """Expose retained response UIDs for an external, still-unapproved pilot port."""
        states, host, _ = self._validate_full()
        return {
            "created": [
                {
                    "kind": key[0],
                    "namespace": key[1],
                    "name": key[2],
                    "uid": states[key]["response"]["metadata"]["uid"],
                }
                for row in self.items
                if (key := _identity(row)) in states and states[key]["response"] is not None
            ],
            "unknown_request_outcome": any(value["response"] is None for value in states.values())
            or self._host_unknown(host),
            **({"host_installation_pending": True} if host else {}),
        }

    def durable_status(self):
        """Return one internally consistent event head, UID set and unknown state."""
        states, host, head = self._validate_full()
        created = [
            {
                "kind": key[0],
                "namespace": key[1],
                "name": key[2],
                "uid": states[key]["response"]["metadata"]["uid"],
            }
            for row in self.items
            if (key := _identity(row)) in states and states[key]["response"] is not None
        ]
        return {
            "event_head": head,
            "created": created,
            "created_responses": len(created),
            "unknown_request_outcome": any(value["response"] is None for value in states.values())
            or self._host_unknown(host),
            **({"host_installation_pending": True} if host else {}),
        }

    def rollback_review(self):
        """Feed retained responses to existing unapproved UID rollback reviewer."""
        check("host_bootstrap" not in self.header, "S1HostBootstrapNotObserverRollback")
        states, host, _ = self._validate_full()
        check(not host, "S1HostCleanupRequired")
        claim_keys = ("attempt_id", "manifest_digest", "cluster_uid", "node_uid", "boot_id")
        claim = {
            **{key: self.header[key] for key in claim_keys},
            "create_responses": [
                {
                    "kind": key[0],
                    "namespace": key[1],
                    "name": key[2],
                    "uid": states[key]["response"]["metadata"]["uid"],
                    "request_digest": digest(self.rows[key]),
                }
                for row in self.items
                if (key := _identity(row)) in states and states[key]["response"] is not None
            ],
        }
        if self.pilot_target is not None:
            claim.update(
                pilot_target_digest=self.header["pilot_target_digest"],
                preexisting_namespace_uids=self.header["preexisting_namespace_uids"],
            )
        return review_rollback(
            self.candidate_items, self.registered, claim, pilot_target=self.pilot_target
        )
