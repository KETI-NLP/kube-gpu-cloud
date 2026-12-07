"""Trusted installer sequencing across already-held original node lifetimes.

Ports wrap the EXISTING original-node driver and NRI lifecycle, not a new
permission/ownership provider. No FD/PID discovery, background retries, restart,
allocation/fence/usage/settlement or automatic cancellation/refund. The caller
keeps both original frames alive through explicit rollback and close.
"""

import json
import os
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

from scripts.admit_user_serving import admit
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_first_kubelet import submitted_members


def check(value):
    if not value:
        raise ValueError("OriginalServingSequenceRejected")


class OriginalServingSequence:
    """One caller-local orchestration, never persisted owner reconstruction.

    Node ports: current(), bind(member), activate(), observe_activation(),
    start(), stop(), restore(), restored_ready(), close(). start/restore use
    their SAME original driver plus independently held fresh kubelet pidfds.
    Observer: preflight(), prepare(group,pods,boots), ready(group,pods,boots).
    ready() must freshly recheck the exact live group/Pod/node identities and
    publisher synchronization, not return a cached Pod Ready/receipt alone.
    These are reviewed trusted installer adapters. Ready is only an operational
    barrier, NOT allocation/fence authority; existing native checks still run.
    """

    def __init__(self, originals, observer, boot_ids, output, *, clock=None, frontend_ready=None):
        check(type(originals) is dict and type(boot_ids) is dict)
        check(frontend_ready is None or callable(frontend_ready))
        check(len(originals) == 2 and set(originals) == set(boot_ids))
        for node, boot in boot_ids.items():
            uuid(node)
            uuid(boot)
        check(len({id(port) for port in originals.values()}) == 2)
        for port in originals.values():
            check(
                all(
                    callable(getattr(port, name, None))
                    for name in (
                        "current",
                        "bind",
                        "activate",
                        "observe_activation",
                        "start",
                        "stop",
                        "restore",
                        "restored_ready",
                        "close",
                    )
                )
            )
        check(
            all(
                callable(getattr(observer, name, None))
                for name in ("preflight", "prepare", "ready")
            )
        )
        self.originals = dict(originals)
        self.observer = observer
        self.boot_ids = json.loads(canonical(boot_ids))
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.clock = clock or (lambda: datetime.now(UTC))
        self.frontend_ready = frontend_ready
        self.root = create_directory(Path(output))
        self.evidence_pin = directory_pin(self.root)
        self.policy = self._policy()
        self.index, self.phase = 0, "prepared"
        self.closed = False
        self.group: dict[str, Any] | None = None
        self.pods: list[dict[str, Any]] | None = None
        self.admission: dict[str, Any] | None = None
        self.admission_pin = None
        self.recovery_target: dict[str, Any] | None = None
        self.recovery_target_pin = None
        self.stop_attempted = False
        self.graph = None
        self.activated, self.started, self.restored = set(), set(), set()
        self.rollback_attempted = self.close_attempted = False
        self.close_confirmed = set()
        self.pending_close_node = None
        self._save("prepared", dict(node_uids=sorted(originals), same_originals_required=True))

    def _policy(self):
        return (
            self.pid,
            self.tid,
            tuple((node, id(port)) for node, port in self.originals.items()),
            id(self.observer),
            canonical(self.boot_ids),
            id(self.clock),
            id(self.frontend_ready),
            str(self.root),
            self.evidence_pin,
        )

    def _owner(self):
        check(not self.closed and os.getpid() == self.pid and threading.get_native_id() == self.tid)
        check(self._policy() == self.policy)
        current_directory(self.root, self.evidence_pin)

    def _current(self):
        self._owner()
        for port in self.originals.values():
            port.current()
            self._owner()

    def _save(self, event, value):
        self._owner()
        self.index += 1
        _write_new(
            self.root / (str(self.index).zfill(5) + "-" + event + ".json"), canonical(value), 0o600
        )
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _failure(self, stage, error=None):
        from scripts.runtime_original_installer_port import OriginalInstallerOperationRejected

        self.phase = "uncertain"
        self._save(
            "stopped",
            dict(
                stage=stage,
                same_originals_must_remain_alive=True,
                automatic_retry=False,
                automatic_release=False,
                automatic_close=False,
                authority=False,
                **(
                    dict(failed_operation=error.operation, failure_diagnostic=error.diagnostic)
                    if type(error) is OriginalInstallerOperationRejected
                    and error.diagnostic is not None
                    else {}
                ),
            ),
        )

    def request_admission(
        self,
        owner,
        operator,
        deployment_id,
        profile_id,
        revision,
        keys,
        draft,
        policy,
        route_pins,
        *,
        network,
        policy_hashes,
    ):
        self._owner()
        check(self.phase == "prepared")
        self.phase = "admission-attempted"  # BEFORE any callback/remote effect

        def retain_group(target):
            self._owner()
            check(self.phase == "admission-attempted" and self.recovery_target is None)
            check(type(target) is dict and set(target) == {"deployment_id", "group_id"})
            check(target["deployment_id"] == deployment_id)
            uuid(target["deployment_id"])
            uuid(target["group_id"])
            retained = json.loads(canonical(target))
            self._save(
                "recovery-target",
                dict(
                    **retained,
                    purpose="central-stop-only",
                    physical_or_accounting_authority=False,
                ),
            )
            # Publish only after the original receipt is durably retained.
            # This is NOT a completed admission/Start receipt or a new owner.
            self.recovery_target = retained
            self.recovery_target_pin = canonical(retained)

        try:
            self._current()
            self.observer.preflight()  # real image/target/transport prerequisites BEFORE reserve
            self._current()
            self.admission = admit(
                owner,
                operator,
                deployment_id,
                profile_id,
                revision,
                keys,
                draft,
                policy,
                route_pins,
                str(self.root / "admission"),
                network=network,
                policy_hashes=policy_hashes,
                clock=self.clock,
                before_effect=self._current,
                on_group_prepared=retain_group,
            )
            self._owner()
            check(
                self.admission["deployment_id"] == deployment_id
                and self.admission["start_requested"] is True
                and self.admission["dispatch_confirmed"] is False
            )
            uuid(self.admission["group_id"])
            target = {name: self.admission[name] for name in ("deployment_id", "group_id")}
            if self.recovery_target is None:
                retain_group(target)
            check(canonical(target) == self.recovery_target_pin)
            self.admission_pin = canonical(self.admission)
            self.phase = "awaiting-members"
            self._save("admission-returned", self.admission)
            return dict(self.admission)
        except BaseException:
            self._failure("admission")
            raise

    def observe_originals_once(self):
        """Deny-only supervision, never death/physical proof or automatic stop.

        An observation timeout preserves the SAME ports. No process restart,
        automatic reservation/refund/close, or loss-derived fence authority.
        """
        self._owner()
        check(self.admission is not None and canonical(self.admission) == self.admission_pin)
        check(
            self.phase in {"awaiting-members", "awaiting-observer", "frontend-started", "uncertain"}
        )
        try:
            self._current()
        except Exception:
            self._failure("originals-unverified")
            return False
        self._save("originals-observed", dict(current=True, authority=False))
        return True

    def _central_target(self, owner):
        self._owner()
        check(
            self.recovery_target is not None
            and canonical(self.recovery_target) == self.recovery_target_pin
        )
        if self.admission is not None:
            check(canonical(self.admission) == self.admission_pin)
        target = self.recovery_target
        assert target is not None
        group = owner.serving_group(target["deployment_id"])
        self._owner()
        check(
            group["id"] == target["group_id"] and group["deployment_id"] == target["deployment_id"]
        )
        deployment = owner.serving_deployment(target["deployment_id"])
        self._owner()
        check(deployment["id"] == target["deployment_id"])
        fresh = owner.serving_group(target["deployment_id"])
        self._owner()
        check(fresh["id"] == group["id"] and fresh["deployment_id"] == target["deployment_id"])
        return deployment, fresh

    def stop_group_once(self, owner, revision, key):
        """Explicit existing central stop; no live-host prerequisite or physical claim.

        Recovery authority is the API's current actor/CAS/idempotency, not a
        failed original poll. Lost response is read-only observable, no resend.
        A retained actual prepared-group receipt suffices for cancellation
        after a later admission response loss. Missing receipts are never guessed
        or loaded into a new owner, and cannot enable observation/native launch.
        """
        self._owner()
        check(not self.stop_attempted and type(revision) is int and revision > 0)
        check(
            self.phase in {"awaiting-members", "awaiting-observer", "frontend-started", "uncertain"}
        )
        uuid(key)
        deployment, group = self._central_target(owner)
        check(deployment["revision"] == revision)
        self._save(
            "central-stop-intent",
            dict(
                deployment_id=deployment["id"],
                group_id=group["id"],
                revision=revision,
                key=key,
                reason="OriginalExecutionUnverified",
                automatic_retry=False,
                physical_or_accounting_authority=False,
            ),
        )
        self.stop_attempted = True
        self.phase = "central-stop-attempted"
        try:
            result = owner.stop_serving(
                deployment["id"], revision, "OriginalExecutionUnverified", key
            )
            self._owner()
            check(result["id"] == deployment["id"])
            self._save(
                "central-stop-returned",
                dict(
                    deployment_id=result["id"],
                    revision=result["revision"],
                    state=result["state"],
                    native_cleanup_performed=False,
                    physical_or_accounting_authority=False,
                ),
            )
            return dict(result)
        except BaseException:
            self.phase = "central-stop-uncertain"
            self._save(
                "central-stop-uncertain",
                dict(
                    automatic_retry=False,
                    same_originals_retained=True,
                    physical_or_accounting_authority=False,
                ),
            )
            raise

    def observe_stop_once(self, owner):
        self._owner()
        check(self.stop_attempted)
        deployment, group = self._central_target(owner)
        result = dict(
            deployment_id=deployment["id"],
            revision=deployment["revision"],
            state=deployment["state"],
            group_id=group["id"],
            group_state=group["state"],
            stop_reissued=False,
            physical_or_accounting_authority=False,
        )
        self._save("central-stop-observed", result)
        return result

    def observe_members_once(self, owner, read_pods):
        """One actual read; Pending is NOT terminal, no mutation resend/poll loop."""
        self._owner()
        check(self.phase == "awaiting-members" and self.admission is not None)
        assert self.admission is not None
        try:
            self._current()
            group = owner.serving_group(self.admission["deployment_id"])
            check(group["id"] == self.admission["group_id"])
            check(group["deployment_id"] == self.admission["deployment_id"])
            if group["state"] == "Pending":
                self._save(
                    "members-pending",
                    dict(
                        group_id=group["id"],
                        observation_pending=True,
                        authority=False,
                        reservation_reissued=False,
                    ),
                )
                return False
            check(group["state"] == "Submitted" and group["lws_uid"])
            pods = read_pods(group["binding"]["namespace"])
            check(type(pods) is list)
            members = [
                p
                for p in pods
                if p.get("metadata", {}).get("labels", {}).get("gpu-platform.dev/group-attempt")
                == group["id"]
            ]
            if len(members) < 2 or any(not p.get("spec", {}).get("nodeName") for p in members):
                self._save(
                    "members-pending",
                    dict(
                        group_id=group["id"],
                        observation_pending=True,
                        authority=False,
                        reservation_reissued=False,
                    ),
                )
                return False
            selected = submitted_members(group, pods, self.boot_ids)
            deadline = datetime.fromisoformat(group["deadline"])
            check(deadline > self.clock())
            self.group, self.pods = json.loads(canonical((group, members)))
            self.members = {m["member_selector"]["node_uid"]: m for m in selected}
            check(set(self.members) == set(self.originals))
            self.graph = canonical((self.group, self.pods, self.members))
            self._current()
            self._save(
                "actual-members",
                dict(
                    group_id=group["id"],
                    lws_uid=group["lws_uid"],
                    members=selected,
                    graph_sha256=digest((group, members)),
                    authority=False,
                ),
            )
            self.phase = "observer-attempted"
            self._save("observer-intent", dict(group_id=group["id"], automatic_retry=False))
            self.observer.prepare(*json.loads(canonical((self.group, self.pods, self.boot_ids))))
            self._owner()
            self.phase = "awaiting-observer"
            return True
        except BaseException:
            if self.phase == "awaiting-members":
                self._save(
                    "observation-error",
                    dict(
                        read_only=True,
                        same_originals_retained=True,
                        automatic_reservation_or_restart=False,
                    ),
                )
            else:
                self._failure("members-or-observer-prepare")
            raise

    def _ready(self):
        self._current()
        check(self.group is not None and self.pods is not None)
        assert self.group is not None and self.pods is not None
        check(canonical((self.group, self.pods, self.members)) == self.graph)
        check(datetime.fromisoformat(self.group["deadline"]) > self.clock())
        ready = self.observer.ready(*json.loads(canonical((self.group, self.pods, self.boot_ids))))
        self._owner()
        check(type(ready) is bool)
        check(datetime.fromisoformat(self.group["deadline"]) > self.clock())
        return ready

    def launch_once(self):
        """Recheck observers for each bind and activation, then finish its CRI handoff."""
        self._owner()
        check(self.phase == "awaiting-observer")
        assert self.group is not None
        stage = "observer-ready"
        try:
            for index, (node, port) in enumerate(self.originals.items()):
                # The first full Ready is already immediately before the first
                # bind. Do not repeat that whole read without an intervening
                # effect. Every subsequent effect still obtains a NEW Ready.
                if index == 0:
                    if not self._ready():
                        self._save(
                            "observer-pending",
                            dict(observation_pending=True, native_effects=0, authority=False),
                        )
                        return False
                    self.phase = "launch-attempted"
                else:
                    check(self._ready())
                stage = "bind"
                self._save(
                    "bind-intent",
                    dict(node_uid=node, member=self.members[node], automatic_retry=False),
                )
                port.bind(json.loads(canonical(self.members[node])))
                self._owner()
            for node, port in self.originals.items():
                stage = "activate"
                check(self._ready())
                self._save("activate-intent", dict(node_uid=node, automatic_retry=False))
                self.activated.add(node)  # BEFORE attempted transition/signal, AFTER durable intent
                port.activate()
                self._owner()
                port.observe_activation()
                self._owner()
                # The replacement may be waiting for its first CRI response.
                # Finish its original FD handoff before rechecking observer
                # readiness or transitioning the other node.
                stage = "start"
                port.current()
                self._owner()
                self._save("start-intent", dict(node_uid=node, automatic_retry=False))
                self.started.add(node)  # BEFORE attempted frontend, AFTER durable intent
                port.start()
                self._owner()
                if self.frontend_ready is not None:
                    stage = "frontend-ready"
                    check(self.frontend_ready(node) is True)
                    self._save("frontend-ready-observed", dict(node_uid=node, authority=False))
            self.phase = "frontend-started"
            self._save(
                "frontend-returned",
                dict(
                    group_id=self.group["id"],
                    native_ready=False,
                    GPU_verified=False,
                    accounting_authority=False,
                ),
            )
            return True
        except BaseException as error:
            if self.phase == "awaiting-observer":
                self._save(
                    "observation-error",
                    dict(
                        read_only=True,
                        same_originals_retained=True,
                        automatic_restart=False,
                        native_effects=0,
                    ),
                )
            else:
                self._failure(stage, error)
            raise

    def rollback(self):
        """One explicit SAME-original rollback, no new-admission prerequisite.

        If an effect's response is lost, reconcile through the original native
        driver's existing journal; do not replay this orchestration or signals.
        """
        self._owner()
        check(
            self.phase
            in {"uncertain", "frontend-started", "central-stop-attempted", "central-stop-uncertain"}
            and not self.rollback_attempted
        )
        self.rollback_attempted = True
        failure = None
        try:
            for node, port in reversed(tuple(self.originals.items())):
                if node not in self.activated:
                    continue
                try:
                    if node in self.started:
                        self._save("stop-intent", dict(node_uid=node, automatic_retry=False))
                        port.stop()
                        self._owner()
                    self._save("restore-intent", dict(node_uid=node, automatic_retry=False))
                    port.restore()
                    self._owner()
                    port.restored_ready()
                    self._owner()
                    self.restored.add(node)
                except Exception as error:
                    self._save(
                        "rollback-node-unresolved",
                        dict(node_uid=node, automatic_retry=False, originals_retained=True),
                    )
                    if failure is None:
                        failure = error
            if failure is not None:
                raise failure
            self.phase = "restored"
        except BaseException as error:
            self._failure("rollback", error)
            raise

    def retire_unstarted_route(self, node):
        self._owner()
        check(self.stop_attempted and node in self.activated)
        check(node not in self.restored)
        self._save("retire-route-intent", dict(node_uid=node, automatic_retry=False))
        answer = self.originals[node].retire_unstarted_route()
        self._owner()
        self._save("retire-route-returned", dict(node_uid=node, route=answer["route"]))
        return answer

    def close(self):
        """Close each original once and reconcile a late reply on its original port."""
        self._owner()
        check(self.activated <= self.restored)
        pending_node = self.pending_close_node
        check(not self.close_attempted or pending_node is not None)
        check(
            all(
                getattr(port, "pending", None) == ("close" if node == pending_node else None)
                for node, port in self.originals.items()
            )
        )
        self.close_attempted = True
        for node, port in self.originals.items():
            if node in self.close_confirmed:
                continue
            self.pending_close_node = None
            try:
                if node == pending_node:
                    port.receive_pending()
                else:
                    port.close()  # existing driver refuses a live/uncertain child
            except TimeoutError:
                if getattr(port, "pending", None) == "close":
                    self.pending_close_node = node
                raise
            self._owner()
            self.close_confirmed.add(node)
        self._save(
            "closed",
            dict(
                same_original_frames_closed=True,
                GPU_return_or_release=False,
                accounting_authority=False,
            ),
        )
        self.closed = True
