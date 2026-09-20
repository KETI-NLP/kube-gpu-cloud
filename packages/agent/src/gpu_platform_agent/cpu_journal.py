"""CPU execution intent is durable before external I/O; observation commit follows reconciliation."""

import json
import math
import urllib.error

from gpu_platform_agent.cpu_jobs import CpuJobs
from gpu_platform_agent.journal import (
    Journal,
    ProtocolError,
    SpoolFull,
    canonical,
    digest,
    milliseconds,
)
from gpu_platform_agent.kubernetes_http import KubernetesError


class CpuJournal(Journal):
    def __init__(self, directory, backend: CpuJobs, *, inventory=False, **kwargs):
        super().__init__(directory, backend=backend.runtime, **kwargs)
        self.jobs = backend
        from gpu_platform_agent.inventory_control import InventoryControl

        self.inventory_control = InventoryControl(self)
        self.inventory_enabled = inventory or self.inventory_control.enabled
        for runtime in [backend, *getattr(backend, "ranks", [])]:
            runtime.clock = self.clock
            runtime.check_create = self.check_create
        try:
            config_hash = digest(backend.config.values)

            def bind():
                old = self.c.execute("SELECT value FROM meta WHERE key='cpu_config'").fetchone()
                if old and old[0] != config_hash:
                    raise ProtocolError("CPU backend configuration changed")
                self.c.execute("INSERT OR IGNORE INTO meta VALUES ('cpu_config',?)", (config_hash,))

            self._transaction(bind)
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def _emit(self, command_id, state):
        from gpu_platform_agent.ddp_jobs import DdpJobs

        if isinstance(self.jobs, DdpJobs):
            state["group"] = self.jobs.reference(state)
        else:
            state["execution"] = {
                "namespace_uid": self.jobs.config["namespace_uid"],
                "job_uid": state.get("job_uid"),
                "pod_uids": state.get("pod_uids", []),
            }
        return super()._emit(command_id, state)

    def store_state(self, attempt, command_id, state):
        self.c.execute(
            "INSERT INTO executions VALUES (?,?,?,?) ON CONFLICT(attempt_id) DO UPDATE SET command_id=excluded.command_id,state=excluded.state,active=excluded.active",
            (attempt, command_id, canonical(state), int(not state.get("release_verified", False))),
        )

    def reconcile(self, attempt):
        row = self.c.execute("SELECT * FROM executions WHERE attempt_id=?", (attempt,)).fetchone()
        state = json.loads(row["state"])

        def persist(updated):
            self._transaction(lambda: self.store_state(attempt, row["command_id"], updated))

        if not state.get("release_verified"):
            state = self.jobs.reconcile(state, self.clock(), persist)
            # Kubernetes may schedule/finish a Pod while the requests are in flight.
            # Timestamp the received snapshot, not the start of remote I/O. Never
            # synthesize this timestamp from a remote node's clock.
            state["observed_ms"] = max(state["observed_ms"], self.clock())

        def commit():
            self.store_state(attempt, row["command_id"], state)
            return self._emit(row["command_id"], state)

        return self._transaction(commit)

    def apply(self, command):
        return self.reconcile(self.record_intent(command))

    def record_intent(self, command):
        body, effect, effect_hash = self.validate_command(command)
        cfg = self.jobs.config
        if body["cluster_uid"] != cfg["cluster_uid"] or body["namespace"] != cfg["namespace"]:
            raise ProtocolError("command cluster/namespace mismatch")
        attempt = body["attempt_id"]

        def intent():
            old = self.c.execute(
                "SELECT body_hash FROM commands WHERE id=?", (body["command_id"],)
            ).fetchone()
            same = self.c.execute(
                "SELECT effect_hash FROM commands WHERE effect_key=? LIMIT 1", (effect,)
            ).fetchone()
            if old and old[0] != command["body_hash"] or same and same[0] != effect_hash:
                raise ProtocolError("command identity conflict")
            self.c.execute(
                "INSERT OR IGNORE INTO commands VALUES (?,?,?,?)",
                (body["command_id"], command["body_hash"], effect, effect_hash),
            )
            row = self.c.execute(
                "SELECT * FROM executions WHERE attempt_id=?", (attempt,)
            ).fetchone()
            if (
                row is None
                and body["action"] == "Authorize"
                and not hasattr(self.jobs, "prepare_user")
            ):
                raise ProtocolError("authorize requires prepare")
            state = (
                json.loads(row["state"])
                if row
                else {
                    "workload_id": body["workload_id"],
                    "generation": body["generation"],
                    "desired": "Run",
                    "observed_ms": self.clock(),
                    "allocations": [],
                    "create_intent": False,
                    "job_uid": None,
                    "pod_uids": [],
                    "release_verified": False,
                    "stop_reason": None,
                    "outcome": None,
                }
            )
            if state["workload_id"] != body["workload_id"]:
                raise ProtocolError("attempt owner changed")
            current = body["generation"] >= state["generation"] and state["desired"] != "Cancel"
            if current:
                state["generation"] = body["generation"]
                if body["action"] == "Stop":
                    state["desired"] = "Cancel"
                elif body["action"] == "Authorize" and not state.get("authorized"):
                    grant = body["payload"]
                    if (
                        type(grant["grant_revision"]) is not int
                        or grant["grant_revision"] != 1
                        or type(grant["remaining_ms"]) is not int
                        or not 0 < grant["remaining_ms"] <= 60000
                        or digest(grant["resources"]) != grant["resource_hash"]
                    ):
                        raise ProtocolError("invalid CPU grant")
                    state["authorized"] = True
                    if self.clock() >= milliseconds(grant["start_before"]):
                        state["stop_reason"] = "StartWindowExpired"
                    else:
                        state["start_before_ms"] = milliseconds(grant["start_before"])
                        state["deadline_ms"] = self.clock() + grant["remaining_ms"]
                        if hasattr(self.jobs, "prepare_user"):
                            state.update(
                                self.jobs.prepare_user(
                                    attempt,
                                    grant,
                                    state["deadline_ms"] - grant["remaining_ms"],
                                    state["deadline_ms"],
                                )
                            )
                        else:
                            extra = {}
                            if grant.get("report_profile"):
                                if grant["report_profile"] not in {
                                    "pod-log-v1",
                                    "pod-log-v2",
                                } or self.identity.get("report_profile") not in {
                                    grant["report_profile"],
                                    "pod-log-v2",
                                }:
                                    raise ProtocolError("unsupported reporting profile")
                                extra["reporting"] = grant["report_profile"]
                            if grant.get("volcano_checkpoint_profile"):
                                if (
                                    grant["volcano_checkpoint_profile"] != "rank-pvc-report-v1"
                                    or self.identity.get("volcano_checkpoint_profile")
                                    != "rank-pvc-report-v1"
                                ):
                                    raise ProtocolError("unsupported Volcano checkpoint profile")
                                extra["volcano_checkpoint_profile"] = grant[
                                    "volcano_checkpoint_profile"
                                ]
                            if grant.get("fault_probe_profile"):
                                if (
                                    grant["fault_probe_profile"] != "gpu-ready-delay-v1"
                                    or self.identity.get("fault_probe_profile")
                                    != "gpu-ready-delay-v1"
                                ):
                                    raise ProtocolError("unsupported fault probe profile")
                                extra["fault_probe_profile"] = grant["fault_probe_profile"]
                            if grant.get("rendezvous_profile"):
                                if (
                                    grant["rendezvous_profile"] != "cluster-ip-v1"
                                    or self.identity.get("rendezvous_profile") != "cluster-ip-v1"
                                ):
                                    raise ProtocolError("unsupported rendezvous profile")
                                extra["rendezvous_profile"] = grant["rendezvous_profile"]
                            if grant.get("checkpoint"):
                                if self.identity.get("checkpoint_profile") != "rank-pvc-v1":
                                    raise ProtocolError("unsupported checkpoint profile")
                                extra["checkpoint"] = grant["checkpoint"]
                            state["manifest"] = self.jobs.manifest(
                                attempt,
                                grant["resources"],
                                max(1, math.ceil(grant["remaining_ms"] / 1000)),
                                **extra,
                            )
                        state["create_intent"] = True
            controlling = body["command_id"] if current or row is None else row["command_id"]
            self.store_state(attempt, controlling, state)
            # Reserve a durable observation before permitting external effects.
            self._emit(body["command_id"], state)

        self._transaction(intent)
        return attempt

    def apply_batch(self, commands):
        # All validated intents, especially Stop tombstones, precede external I/O.
        attempts = dict.fromkeys(self.record_intent(command) for command in commands)
        for attempt in attempts:
            self.reconcile_safely(attempt)

    def reconcile_safely(self, attempt):
        try:
            result = self.reconcile(attempt)
        except SpoolFull:
            raise
        except (ProtocolError, OSError, urllib.error.URLError, KubernetesError) as error:
            code = (
                "EvidenceConflict"
                if isinstance(error, ProtocolError)
                else "KubernetesUnavailable"
                if isinstance(error, KubernetesError)
                else "TransportUnavailable"
            )
            # Never persist exception text, which may contain remote secrets.
            self._transaction(
                lambda: self.c.execute(
                    "INSERT INTO meta VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    ("fault:" + attempt, code),
                )
            )
            return None
        self._transaction(
            lambda: self.c.execute("DELETE FROM meta WHERE key=?", ("fault:" + attempt,))
        )
        return result

    def check_scope(self):
        self.inventory_control.cycle_permit = False
        if self.inventory_enabled:
            self.inventory()

    def inventory(self):
        from gpu_platform_agent.inventory import inspect_scope

        # Unknown is durable before remote I/O, including partial-list failure.
        previous = self.scope_status()
        self._save_scope({**previous, "scan_complete": False})
        states = [json.loads(r[0]) for r in self.c.execute("SELECT state FROM executions")]
        report = inspect_scope(self.jobs, states)
        report["quarantined"] = previous.get("quarantined", False) or bool(report["issues"])
        report["scan_complete"] = True
        report["observed_ms"] = self.clock()
        if previous.get("review"):
            report["review"] = previous["review"]
        if report["issues"]:
            report["quarantine_evidence"] = report["issues"]
        elif previous.get("quarantine_evidence"):
            report["quarantine_evidence"] = previous["quarantine_evidence"]
        self._save_scope(report)
        return report

    def _save_scope(self, value):
        self._transaction(
            lambda: self.c.execute(
                "INSERT INTO meta VALUES ('scope_inventory',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (canonical(value),),
            )
        )

    def scope_status(self):
        row = self.c.execute("SELECT value FROM meta WHERE key='scope_inventory'").fetchone()
        return json.loads(row[0]) if row else {}

    def check_create(self):
        if hasattr(self.jobs, "creation_guard"):
            self.jobs.creation_guard()
        if self.inventory_control.enabled and not self.inventory_control.cycle_permit:
            raise ProtocolError("central inventory permission required for new creation")
        scope = self.scope_status()
        if (
            scope.get("quarantined")
            or (scope or self.inventory_enabled)
            and not scope.get("scan_complete")
        ):
            raise ProtocolError("namespace inventory blocks new creation")

    def clear_quarantine(self, expected_digest, reason):
        if self.inventory_control.enabled:
            raise ProtocolError("central inventory review required; local clear is disabled")
        if not reason.strip() or len(reason) > 256:
            raise ProtocolError("bounded review reason required")
        previous = self.scope_status()
        if digest(previous) != expected_digest:
            raise ProtocolError("inventory review changed")
        report = self.inventory()
        if report["issues"]:
            raise ProtocolError("unresolved namespace inventory")
        report["quarantined"] = False
        report["review"] = {
            "previous_digest": expected_digest,
            "reason": reason,
            "at": self.clock(),
        }
        self._save_scope(report)
        return report

    def refresh(self, *, tolerate_errors=False):
        # No external I/O inside a SQLite transaction; keep cursor progress despite one failure.
        cursor = self.c.execute("SELECT value FROM meta WHERE key='refresh_cursor'").fetchone()[0]
        rows = self.c.execute(
            "SELECT attempt_id FROM executions WHERE active=1 AND attempt_id>? ORDER BY attempt_id LIMIT 50",
            (cursor,),
        ).fetchall()
        if not rows:
            rows = self.c.execute(
                "SELECT attempt_id FROM executions WHERE active=1 ORDER BY attempt_id LIMIT 50"
            ).fetchall()
        for row in rows:
            self._transaction(
                lambda row=row: self.c.execute(
                    "UPDATE meta SET value=? WHERE key='refresh_cursor'", (row[0],)
                )
            )
            if tolerate_errors:
                self.reconcile_safely(row[0])
            else:
                self.reconcile(row[0])

    def cleanup(self, attempt):
        row = self.c.execute(
            "SELECT state FROM executions WHERE attempt_id=?", (attempt,)
        ).fetchone()
        if row is None:
            raise ProtocolError("unknown attempt")
        self.jobs.cleanup(json.loads(row[0]))
