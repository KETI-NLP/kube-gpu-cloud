"""Run the original pre-reservation pair in one operator process."""

import hashlib
import json
import os
import tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from gpu_platform_agent.runtime_first_bootstrap_journal import reviewed_start_binding
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.workload_bindings import ObjectRef
from gpu_platform_evidence import canonical, digest

from scripts import prepare_original_native_inputs as preparation
from scripts import runtime_host_relay_transport as relay
from scripts import runtime_original_native_frame as native
from scripts import runtime_reviewed_host_preparation as host_preparation
from scripts.exact_artifact_files import read_private
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_first_pilot_driver import FirstPilotDriver
from scripts.runtime_operator_native_pair import OriginalOperatorNativePair
from scripts.runtime_original_installer_startup import verify_ready_report
from scripts.runtime_original_operating_tls import create as create_tls
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, terminal_password


@dataclass(frozen=True, repr=False)
class BootstrapCredentials:
    bootstrap_ca: bytes
    bootstrap_token: str
    operator_token: str
    native_ca: bytes
    native_token: str
    expires_at: datetime


def check(condition):
    if not condition:
        raise ValueError("OriginalNativeOperatorSessionRejected")


class NodeSessionExecutionUnavailable(ValueError):
    """The prepared node stream has no installed workload execution operations."""


def _utc_now():
    return datetime.now(UTC)


class OriginalNativeOperatorSession:
    """Compose trusted current/credential providers with the existing SSH owner.

    check_execution receives the pinned placement and explicit executor account
    and must confirm current Draft, scope, policy, gateway and executor UID.
    issue_credentials supplies fresh credentials for the same pins. The native
    frame still authenticates the token subject and performs access reviews.
    """

    def __init__(
        self,
        declaration,
        directory,
        *,
        management,
        check_execution,
        issue_credentials,
        fresh_identity,
        observer,
        password_reader=terminal_password,
        clock=_utc_now,
        host_relays=None,
        starter_subject=None,
        read_node_starts=None,
    ):
        check(all(callable(cb) for cb in (check_execution, issue_credentials, clock)))
        declaration = json.loads(canonical(declaration))
        observed_at = clock()
        prepared = preparation.assemble_pair(
            declaration,
            observed_at=observed_at,
            remote_root=True,
            host_relay=host_relays is not None,
            starter_subject=starter_subject,
        )
        node = next(iter(declaration["nodes"].values()))
        self._placement = ServingPlacementProfile.model_validate(node["placement"])
        runtime_class = self._placement.runtime.runtime_class
        if runtime_class is not None and runtime_class.handler == "nvidia":
            check(read_node_starts is not None and host_relays and starter_subject)
        self._executor = ObjectRef.model_validate(node["executor_service_account"])
        self._inputs = canonical(prepared["inputs"])
        self._clock = clock
        self._issue = issue_credentials
        self._check_execution = check_execution
        self._credential_deadline = None
        self._bootstrap_attempted = False
        self._driver: FirstPilotDriver | None = None
        self._s1_observed = False
        self._archived_nodes = set()
        self._s1_inodes = {}
        self._rows = canonical(prepared["rows"])
        check(
            read_node_starts is None
            or (callable(read_node_starts) and host_relays and starter_subject)
        )
        self._read_node_starts = read_node_starts
        self._replay_policies = (
            {
                row["name"]: relay.command(row["plan"], host_relays[row["name"]])
                for row in prepared["rows"]
            }
            if read_node_starts is not None
            else {}
        )
        self._node_start_pin = None
        self._prepared_hosts = {}
        self._preparation_terminals = {}
        self._handoff = None

        def current(row):
            check(management.native_current(row) is True)
            if not self._s1_observed:
                self._execution_current()
            return True

        self._execution_current()
        self._pair = OriginalOperatorNativePair(
            prepared["rows"],
            current,
            fresh_identity,
            observer,
            directory,
            password_reader=password_reader,
            host_relays=host_relays,
        )

    def _execution_current(self):
        runtime = self._placement.runtime
        check(runtime.issued_at <= self._clock() < runtime.expires_at)
        check(
            self._check_execution(
                self._placement.model_copy(deep=True), self._executor.model_copy(deep=True)
            )
            is True
        )
        now = self._clock()
        check(runtime.issued_at <= now < runtime.expires_at)
        if self._credential_deadline is not None:
            check(now < self._credential_deadline)

    def _authorized_node_starts(self):
        """Bind both original launch rows to the live Pod-bound start requests."""
        starts = self._read_node_starts()
        rows = [row["expected"] for row in json.loads(self._rows)]
        check(len(rows) == len(starts) == 2 and set(starts) == {r["node_uid"] for r in rows})
        check(len({s["sender_pod_uid"] for s in starts.values()}) == 2)
        check(len({(s["request_uid"], s["review_uid"]) for s in starts.values()}) == 1)
        runtime = self._placement.runtime
        for row in rows:
            start = starts[row["node_uid"]]
            reviewed_start_binding(
                start,
                {
                    "deployment_id": str(self._placement.deployment_id),
                    "cluster_uid": str(runtime.cluster_uid),
                    "scope_id": str(runtime.scope_id),
                    "namespace_uid": str(runtime.namespace.uid),
                    **{k: row[k] for k in ("node_uid", "boot_id", "attempt_id")},
                },
            )
        deadline = min(datetime.fromisoformat(s["valid_until"]) for s in starts.values())
        check(self._clock() < deadline)
        pin = canonical(starts)
        check(self._node_start_pin is None or self._node_start_pin == pin)
        self._node_start_pin = pin
        return json.loads(pin)

    def prepare_reviewed_hosts(self, executor_access):
        """Check both reviewed requests before sending either host its public input."""
        self._pair._owner()
        check(self.node_owned_start)
        self._execution_current()
        starts = self._authorized_node_starts()
        inputs = json.loads(self._inputs)
        rows = json.loads(self._rows)

        def current_executor():
            result = executor_access()
            namespaces = {v["target"]["system_namespace"] for v in inputs.values()}
            check(set(result) == namespaces)
            for value in inputs.values():
                review = result[value["target"]["system_namespace"]]
                base = "gp-s1-" + str(self._placement.deployment_id)
                check(
                    review["s1_name"] in (base, base + "." + str(self._placement.runtime.scope_id))
                )
                check(
                    review
                    == {
                        "subject": value["executor_subject"],
                        "uid": str(self._executor.uid),
                        "s1_name": review["s1_name"],
                        "system_pod_create": False,
                    }
                )
            return result

        reviewed = current_executor()
        packets = {}
        for row in rows:
            uid, name = row["expected"]["node_uid"], row["name"]
            value = inputs[name]
            request = starts[uid]
            packet = host_preparation.preparation_packet(
                request,
                value["original_kubelet"],
                native.selected_primary_socket(value),
                images=native.first_image_inputs(value),
                journal_inputs=host_preparation.public_journal_inputs(value),
                host_inputs={
                    "init": value["original_manager"],
                    "route_expected": value["route_expected"],
                },
                execution_input={
                    "template_sha256": digest(value["template"]),
                    "executor": reviewed[value["target"]["system_namespace"]],
                },
            )
            host_preparation.check_start(json.loads(packet), row["expected"], self._clock())
            self._pair._current_row(row)
            packets[uid] = packet
        try:
            for row in rows:
                uid, name = row["expected"]["node_uid"], row["name"]
                self._pair._current_row(row)
                check(starts == self._authorized_node_starts())
                if uid not in self._prepared_hosts:
                    self._prepared_hosts[uid] = None  # Never reopen after an uncertain first send.
                    self._prepared_hosts[uid] = relay.ReviewedHostSession(
                        row["plan"],
                        self._pair.host_relays[name],
                        self._replay_policies[name],
                        packets[uid],
                        kubelet_binary=inputs[name]["files"]["original_kubelet_binary"],
                    )
            receipts = {}
            for uid, session in self._prepared_hosts.items():
                check(session is not None)
                receipts[uid] = session.read()
            check(starts == self._authorized_node_starts())
            self._execution_current()
            check(current_executor() == reviewed)
            bindings = {}
            for row in rows:
                name, uid = row["name"], row["expected"]["node_uid"]
                self._pair._current_row(row)
                check(starts == self._authorized_node_starts())
                value = inputs[name]
                bindings[uid] = self._prepared_hosts[uid].retain_execution(
                    value["template"], reviewed[value["target"]["system_namespace"]]
                )
            self._execution_current()
            check(starts == self._authorized_node_starts() and current_executor() == reviewed)
            for row in rows:
                uid = row["expected"]["node_uid"]
                self._pair._current_row(row)
                check(starts == self._authorized_node_starts())
                self._prepared_hosts[uid].read_owner_s1()
            return {
                "state": "ReviewedHostsPrepared",
                "receipts": receipts,
                "execution_inputs": bindings,
            }
        except BaseException:
            self.disconnect_prepared_hosts()
            raise

    def disconnect_prepared_hosts(self):
        for uid, session in self._prepared_hosts.items():
            if session is not None:
                session.resources.close()
                self._prepared_hosts[uid] = None

    def close_prepared_hosts(self):
        self._pair._owner()
        check(self.node_owned_start and self._driver is None)
        if (
            self._preparation_terminals.keys() == self._prepared_hosts.keys()
            and self._prepared_hosts
        ):
            return self._observed_preparation_terminals()
        check(self._prepared_hosts and all(self._prepared_hosts.values()))

        def close(uid, session):
            # The original child may already have exited before the close ACK.
            # Preserve its verified footer, including a nonzero exit status.
            try:
                record = session.close()
            except relay.HostPreparationEnded as error:
                record = error.record
            wire = canonical(record)
            path = self._pair.directory / ("preparation-terminal-" + uid + ".json")
            _write_new(path, wire, 0o600)
            fd = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            self._preparation_terminals[uid] = wire

        try:
            with ExitStack() as cleanup:
                for uid, session in self._prepared_hosts.items():
                    cleanup.callback(close, uid, session)
            return self._observed_preparation_terminals()
        finally:
            self.disconnect_prepared_hosts()

    def _observed_preparation_terminals(self):
        self._pair._owner()
        check(len(self._preparation_terminals) == 2)
        result = {}
        for uid, wire in self._preparation_terminals.items():
            path = self._pair.directory / ("preparation-terminal-" + uid + ".json")
            check(read_private(path, maximum=4096) == wire)
            result[uid] = json.loads(wire)
        return result

    def authenticate_next(self, *, timeout=30):
        check(not self.node_owned_start)
        return self._pair.authenticate_next(timeout=timeout)

    @property
    def node_owned_start(self):
        return self._read_node_starts is not None

    @property
    def bootstrap_may_have_sent(self):
        return bool(self._prepared_hosts) or (
            self._driver is not None and self._driver.pair_bootstrap_attempted
        )

    def bootstrap_once(self):
        """Issue one credential set and validate both packets before any send."""
        self._pair._owner()
        check(not self.node_owned_start)
        check(self._pair.index == 2 and not self._bootstrap_attempted)
        self._bootstrap_attempted = True
        self._driver = self._pair.create_driver_once()
        self._execution_current()
        inputs = json.loads(self._inputs)
        rows = json.loads(self._rows)
        try:
            credentials = self._issue(
                self._placement.model_copy(deep=True), self._executor.model_copy(deep=True)
            )
            check(type(credentials) is BootstrapCredentials)
            deadline = credentials.expires_at
            now = self._clock()
            check(
                type(deadline) is datetime and deadline.utcoffset() is not None and now < deadline
            )
            self._credential_deadline = deadline
            for token in (
                credentials.bootstrap_token,
                credentials.operator_token,
                credentials.native_token,
            ):
                check(type(token) is str and 0 < len(token) <= 65536)
                check(all(33 <= ord(char) <= 126 for char in token))
            for ca in (credentials.bootstrap_ca, credentials.native_ca):
                check(type(ca) is bytes and 0 < len(ca) <= 65536)
            bootstrap_sha = hashlib.sha256(credentials.bootstrap_ca).hexdigest()
            native_sha = hashlib.sha256(credentials.native_ca).hexdigest()
            check(all(v["target"]["ca_sha256"] == bootstrap_sha for v in inputs.values()))
            check(all(v["native"]["ca_sha256"] == native_sha for v in inputs.values()))
            private = {}
            for row in rows:

                def current(row=row):
                    self._pair._current_row(row)

                name = row["name"]
                expiry = min(self._placement.runtime.expires_at, deadline, now + timedelta(hours=4))
                tls, _ = create_tls(name, expiry, current=current, clock=self._clock)
                private[row["expected"]["node_uid"]] = inputs[name] | dict(
                    bootstrap_ca_hex=credentials.bootstrap_ca.hex(),
                    bootstrap_token=credentials.bootstrap_token,
                    operator_token=credentials.operator_token,
                    native_ca_hex=credentials.native_ca.hex(),
                    native_token=credentials.native_token,
                    operating_tls=tls,
                )
            self._driver.bootstrap_pair_once(private)
        except Exception:
            # The provider can raise a client error containing confidential text.
            raise ValueError("OriginalNativeBootstrapRejectedOrUncertain") from None

    def observe_s1_once(self):
        """Read pending startup replies from the same pair and return public state."""
        self._pair._owner()
        self._s1_observed = False
        if self.node_owned_start:
            frames = self._read_node_frames(allow_pending=True)
            pending = [
                row["expected"]["node_uid"]
                for row in json.loads(self._rows)
                if row["expected"]["node_uid"] not in frames
            ]
            self._s1_observed = not pending
            return dict(ready=list(frames), pending=pending, unsent=[], uncertain=[])
        driver = self._driver
        if driver is None or not driver.pair_bootstrap_attempted:
            raise ValueError("OriginalNativeBootstrapNotSent")
        ready, pending, unsent, uncertain = [], [], [], []
        for uid, startup in driver.startups.items():
            if startup.ready is None and startup.sent:
                try:
                    driver.observe_bootstrap(uid)
                except TimeoutError:
                    pass
            if startup.ready is not None:
                check(startup.ready["event"] == "NativeExecutionBootstrapRetained")
                self._retain_s1(uid, startup, first=uid not in self._archived_nodes)
                self._archived_nodes.add(uid)
                ready.append(uid)
            elif startup.sent:
                pending.append(uid)
            elif startup.write_attempted:
                uncertain.append(uid)
            else:
                unsent.append(uid)
        self._s1_observed = len(ready) == 2
        return dict(ready=ready, pending=pending, unsent=unsent, uncertain=uncertain)

    def _retain_s1(self, uid, startup, *, first=False, replay=False):
        """Store the checked inbound frame on the controller's private evidence volume."""
        driver = self._driver
        driver._owner()
        startup.port._owner()
        check(startup.port.child.poll() is None and canonical(startup.expected) == startup.pin)
        check(driver.startups[uid] is startup and uid == startup.expected["node_uid"])
        wire = startup.s1_wire
        check(isinstance(wire, bytes) and canonical(startup.ready) == startup.ready_pin)
        check(canonical(json.loads(wire)) == startup.ready_pin)
        self._keep_wire(driver.directory, uid, wire, first)
        if replay:
            wire = startup.port.replay_s1(wire)
        driver._owner()
        return wire

    def _keep_wire(self, directory, uid, wire, first):
        path = directory / ("s1-" + uid + ".json")
        if first and uid not in self._s1_inodes:
            with tempfile.NamedTemporaryFile(dir=directory) as staging:
                staging.write(wire)
                staging.flush()
                os.fsync(staging.fileno())
                info = os.fstat(staging.fileno())
                # The attempt directory has one controller owner. Never replace an original.
                os.link(staging.name, path)
                self._s1_inodes[uid] = (info.st_dev, info.st_ino)
        if first:
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        check(
            read_private(path, maximum=2 * 1024**2 + 1, expected_inode=self._s1_inodes[uid]) == wire
        )

    def _read_node_frames(self, *, allow_pending=False):
        self._pair._owner()
        self._execution_current()
        inputs = json.loads(self._inputs)
        frames = {}
        for row in json.loads(self._rows):
            uid = row["expected"]["node_uid"]
            name = row["name"]
            self._pair._current_row(row)
            starts = self._authorized_node_starts()
            try:
                wire = relay.read_s1(
                    row["plan"], self._pair.host_relays[name], self._replay_policies[name]
                )
            except relay.OriginalHostS1Pending:
                if allow_pending and uid not in self._s1_inodes:
                    continue
                raise
            report = decode_json(wire, "retained node S1")
            binding = {
                "request_sha256": digest(starts[uid]),
                "images_sha256": starts[uid]["prepared_images_sha256"],
            }
            selection = native.first_image_inputs(inputs[name])
            check(report["event"] == "NativeExecutionBootstrapRetained")
            verify_ready_report(
                report,
                row["expected"],
                canonical(selection),
                canonical(binding),
                primary_socket=native.selected_primary_socket(inputs[name]),
            )
            if self._prepared_hosts:
                check("controller_execution_input" in report["originals"])
            if "controller_execution_input" in report["originals"]:
                original = report["originals"]
                binding = original["controller_execution_input"]
                check(binding["template_sha256"] == digest(inputs[name]["template"]))
                check(original["prepared_template_sha256"] == binding["template_sha256"])
                check(binding["executor"]["uid"] == str(self._executor.uid))
                check(binding["executor"]["subject"] == row["expected"]["executor_subject"])
                check(
                    binding["executor"]["s1_name"]
                    in (
                        "gp-s1-" + str(self._placement.deployment_id),
                        "gp-s1-"
                        + str(self._placement.deployment_id)
                        + "."
                        + str(self._placement.runtime.scope_id),
                    )
                )
                check(binding["executor"]["system_pod_create"] is False)
                if self._prepared_hosts:
                    host = self._prepared_hosts[uid]
                    check(host is not None and host.read_owner_s1() == wire)
            self._pair._current_row(row)
            self._keep_wire(self._pair.directory, uid, wire, uid not in self._s1_inodes)
            frames[uid] = wire
        self._authorized_node_starts()
        self._execution_current()
        return frames

    def original_s1_frames(self):
        """Return exact inbound bytes for a repeat request to the same live, pre-admission pair."""
        self._pair._owner()
        if self.node_owned_start:
            check(self._s1_observed)
            return self._read_node_frames()
        check(
            self._s1_observed and self._driver is not None and not self._driver.admission_attempted
        )
        self._execution_current()
        frames = {
            uid: self._retain_s1(uid, startup, replay=True)
            for uid, startup in self._driver.startups.items()
        }
        return frames

    def original_s1_reports(self):
        return {uid: json.loads(wire) for uid, wire in self.original_s1_frames().items()}

    def handoff_prepared_pair(self, publication, verify):
        """Keep the two original open streams and match their S1s to the sealed API result."""
        self._pair._owner()
        check(self.node_owned_start and self._s1_observed and self._driver is None)
        hosts = tuple(sorted(self._prepared_hosts.items()))
        check(len(hosts) == 2 and all(host is not None for _, host in hosts))
        check(hosts[0][1] is not hosts[1][1])
        if self._handoff is not None:
            prior, receipt = self._handoff
            check(receipt == canonical(publication))
            check(
                all(
                    a == b and left is right
                    for (a, left), (b, right) in zip(prior, hosts, strict=True)
                )
            )
        reports = self.original_s1_reports()
        check(set(reports) == dict(hosts).keys())
        check(verify() == {"state": "OriginalPairPublished", **publication})
        # The API read can block. Recheck the same owner streams after it returns.
        for uid, host in hosts:
            check(self._prepared_hosts.get(uid) is host)
            wire = host.read_owner_s1()
            self._keep_wire(self._pair.directory, uid, wire, False)
        self._authorized_node_starts()
        self._execution_current()
        self._handoff = hosts, canonical(publication)
        return {"state": "OriginalPairRetained", **publication, "nodes": sorted(reports)}

    def nvidia_driver(self, placement, verify, read_lws, *, dra_kube=None):
        from scripts.runtime_nvidia_serving import KubernetesNvidiaServing

        self._pair._owner()
        check(self._handoff is not None and self._driver is None)
        check(canonical(self._placement.model_dump(mode="json")) == canonical(placement))
        self._execution_current()
        hosts, receipt = self._handoff

        def verify_pair():
            self._pair._owner()
            check(verify() == {"state": "OriginalPairPublished", **json.loads(receipt)})
            check(
                self._placement.runtime.issued_at
                <= self._clock()
                < self._placement.runtime.expires_at
            )
            for uid, host in hosts:
                check(self._prepared_hosts.get(uid) is host)
                self._keep_wire(self._pair.directory, uid, host.read_owner_s1(), False)

        boots = {
            row["expected"]["node_uid"]: row["expected"]["boot_id"]
            for row in json.loads(self._rows)
        }
        compact_pair = None
        if dra_kube is not None:
            from scripts.runtime_compact_observer import CompactScheduledPair

            compact_pair = CompactScheduledPair(self._pair.observer.factory)
        return KubernetesNvidiaServing(
            placement,
            boots,
            self._pair.directory / "nvidia-admission",
            verify_pair,
            read_lws,
            dra_kube=dra_kube,
            compact_pair=compact_pair,
        )

    def driver_for_admission(self):
        """Hand the same driver back to the trusted caller after both S1 replies."""
        self._pair._owner()
        if self.node_owned_start and self._driver is None and self._handoff is not None:
            raise NodeSessionExecutionUnavailable("PreparedSessionHasNoExecutionControl")
        check(self._s1_observed and self._driver is not None)
        self._execution_current()
        for uid, startup in self._driver.startups.items():
            self._retain_s1(uid, startup, replay=True)
        self._execution_current()
        return self._driver

    def read_observer(self, uid, request):
        self._pair._owner()
        check(self._s1_observed and self._driver is not None)
        startup = self._driver.startups[uid]
        check(startup.ready is not None)
        return startup.port.read_observer(request)

    def terminal_step(self, action):
        """Dispatch a fixed operator action on the retained caller."""
        if action == "authenticate":
            try:
                return dict(authenticated_node=self.authenticate_next())
            except SudoAuthenticationPending:
                return dict(authentication_pending=True)
        if action == "bootstrap":
            self.bootstrap_once()
            return dict(bootstrap_packets_sent=2)
        if action == "observe-s1":
            return self.observe_s1_once()
        if action == "close":
            if self.node_owned_start and self._driver is None:
                self.close_prepared_hosts()
                return dict(close_requested=True)
            self._pair._owner()
            if not self._s1_observed or self._driver is None:
                raise ValueError("OriginalNativeBootstrapNotObserved")
            self._driver.close()
            return dict(close_requested=True)
        if action == "observe-closed":
            if self.node_owned_start and self._driver is None:
                return {
                    uid: dict(
                        record=record,
                        terminal_exit_code=record["exit_code"],
                        GPU_return_or_settlement=False,
                    )
                    for uid, record in self._observed_preparation_terminals().items()
                }
            self._pair._owner()
            if self._driver is None:
                raise ValueError("OriginalNativeBootstrapNotStarted")
            return self._driver.observe_closed()
        raise ValueError("OriginalNativeOperatorActionRejected")
