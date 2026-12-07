"""Explicit existing NRI/publisher preparation, then read-only paired Ready.

Trusted factory builds original actual-member-bound node resources. This driver
never reserves/restarts a workload, adopts an old owner, signs usage/return or
refunds Unknown. Each advance is explicit; ready() has NO CREATE side effects.
"""

import copy
import os
import threading
from datetime import UTC, datetime

from gpu_platform_evidence import canonical

from scripts import nri_s1_live_session_lifecycle as nri
from scripts.runtime_observer_ready_files import RuntimeReadyPending
from scripts.runtime_serving_observation_barrier import _graph, serving_observation_ready


def check(value):
    if not value:
        raise ValueError("PairedObservationPreparationRejected")


class PreparationDeadlineExceeded(ValueError):
    """A failed current-time check, never permission to retry, close or refund."""

    def __init__(self, deadline, observed_at):
        super().__init__("PairedObservationPreparationDeadlineExceeded")
        self.deadline, self.observed_at = deadline, observed_at


class PairedObservationPreparation:
    def __init__(self, owner, read_pods, read_lws, factory, boot_ids, *, clock=None):
        check(type(boot_ids) is dict and len(boot_ids) == 2)
        check(all(callable(getattr(factory, k, None)) for k in ("preflight", "build")))
        self.owner, self.read_pods, self.read_lws, self.factory = (
            owner,
            read_pods,
            read_lws,
            factory,
        )
        self.boots = copy.deepcopy(boot_ids)
        self.clock = clock or (lambda: datetime.now(UTC))
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.pin = (
            id(owner),
            id(read_pods),
            id(read_lws),
            id(factory),
            canonical(self.boots),
            id(self.clock),
        )
        self.phase = "new"
        self.group = self.pods = self.graph = None
        self.nodes = {}
        self.cleanup_started = False

    def _owner(self):
        check(self.pid == os.getpid() and self.tid == threading.get_native_id())
        check(
            self.pin
            == (
                id(self.owner),
                id(self.read_pods),
                id(self.read_lws),
                id(self.factory),
                canonical(self.boots),
                id(self.clock),
            )
        )

    def preflight(self):
        self._owner()
        check(self.phase == "new")
        self.factory.preflight()
        self._owner()

    def _current_graph(self):
        self._owner()
        check(self.group is not None and not self.cleanup_started)
        assert self.group is not None  # Already enforced above; narrow for static checking.
        current = self.owner.serving_group(self.group["deployment_id"])
        pods = self.read_pods(self.group["binding"]["namespace"])
        check(_graph(current, pods, self.boots) == self.graph)
        check(
            current["project_id"] == self.group["project_id"]
            and current.get("tenant_id") == self.group.get("tenant_id")
        )
        deadline, observed_at = datetime.fromisoformat(current["deadline"]), self.clock()
        if deadline <= observed_at:
            raise PreparationDeadlineExceeded(deadline, observed_at)
        self._owner()

    def prepare(self, group, pods, boots):
        self._owner()
        check(self.phase == "new" and canonical(boots) == canonical(self.boots))
        graph = _graph(group, pods, boots)
        self.phase = "prepare-attempted"  # FIRST-only BEFORE key/remote/local effects
        self.group, self.pods = copy.deepcopy((group, pods))
        self.graph = graph
        self._current_graph()
        for uid in self.boots:
            self._current_graph()
            node = self.factory.build(
                uid, copy.deepcopy(group), copy.deepcopy(pods), copy.deepcopy(boots)
            )
            check(
                node.journal.target["node_uid"] == uid
                and node.journal.target["boot_id"] == boots[uid]
            )
            check(node.reads.journal is node.journal and node.reads.registered == node.registered)
            self.nodes[uid] = node  # retain earlier resources if the next build fails
            self._owner()
        self._current_graph()
        check(len(self.nodes) == 2 and len({id(n.journal) for n in self.nodes.values()}) == 2)
        self.phase = "prepared"

    def advance_once(self, uid):
        self._owner()
        check(self.phase == "prepared" and uid in self.nodes and not self.cleanup_started)
        self._current_graph()
        node = self.nodes[uid]
        if not node.registration_confirmed():
            node.register_once()
            self._current_graph()
            return "RegistrationConfirmed"
        check(node.current_source() is True)
        state = node.journal.snapshot()
        check(not state["unknown_create_outcome"] and not state["unconfirmed_create_current"])
        check(not state["unknown_delete_outcome"])
        if state["created_count"] <= nri.STAGE_INDEX:
            nri.create_next_object(
                node.api,
                node.journal,
                expected_subject=node.journal.header["expected_subject"],
                expected_event_head=state["event_head"],
            )
            result = "NRIObjectCreated"
        elif not state["stage_accepted"]:
            if state["stage_terminal"] is not None:
                check(False)  # Failed stage is not a retry/new stage grant
            value = nri.observe_stage(
                node.api,
                node.journal,
                expected_subject=node.journal.header["expected_subject"],
                expected_event_head=state["event_head"],
            )
            result = "StageAccepted" if value.get("stage_accepted") is True else "StagePending"
        elif state["created_count"] == nri.SESSION_INDEX:
            nri.create_next_object(
                node.api,
                node.journal,
                expected_subject=node.journal.header["expected_subject"],
                expected_event_head=state["event_head"],
            )
            result = "ObserverCreated"
        else:
            if getattr(self.factory, "observer_relay", None) is None:
                value = nri.observe_session_ready(
                    node.api,
                    node.journal,
                    expected_subject=node.journal.header["expected_subject"],
                    expected_event_head=state["event_head"],
                )
            else:
                value = node.publisher.read_runtime_ready.observe_ready(state["event_head"])
            if not value["observer_ready"]:
                return "ObserverPending"
            publisher = node.publisher.journal.snapshot()
            if publisher["publisher_objects_current"]:
                result = "PublisherObjectsCurrent"
            else:
                try:
                    node.publisher.create_next()
                except RuntimeReadyPending:
                    # The original initializer runs BEFORE relay.create_next
                    # writes its intent/POST. A changed journal is not Pending.
                    check(node.publisher.journal.snapshot() == publisher)
                    result = "ObserverPending"
                else:
                    result = "PublisherObjectCreated"
        self._current_graph()
        return result

    def reconcile_creation(self, uid, *, publisher=False):
        self._owner()
        check(self.phase == "prepared" and type(publisher) is bool and not self.cleanup_started)
        self._current_graph()
        node = self.nodes[uid]
        if publisher:
            result = node.publisher.recover_creation()
        else:
            result = nri.reconcile_create_response(
                node.api,
                node.journal,
                expected_subject=node.journal.header["expected_subject"],
                expected_event_head=node.journal.snapshot()["event_head"],
            )
        self._current_graph()
        return result

    def reconcile_registration(self, uid):
        self._owner()
        check(self.phase == "prepared" and not self.cleanup_started)
        self._current_graph()
        result = self.nodes[uid].reconcile_registration()
        self._current_graph()
        return result

    def ready(self, group, pods, boots):
        self._owner()
        check(self.phase == "prepared" and not self.cleanup_started)
        check(
            _graph(group, pods, boots) == self.graph and canonical(boots) == canonical(self.boots)
        )
        self._current_graph()
        for node in self.nodes.values():
            state = node.journal.snapshot()
            check(not state["unknown_create_outcome"] and not state["unconfirmed_create_current"])
            if (
                not node.registration_confirmed()
                or not state["plan_fully_created"]
                or not node.publisher.journal.snapshot()["publisher_objects_current"]
            ):
                return False
        result = serving_observation_ready(
            self.owner,
            self.read_pods,
            self.read_lws,
            self.group,
            self.pods,
            self.boots,
            {uid: n.reads for uid, n in self.nodes.items()},
            clock=self.clock,
        )
        self._owner()
        return result

    def cleanup_once(self, uid):
        """Original known UID only; no healthy member/source/admission dependency.

        Caller first completes native rollback and actual NRI socket recovery
        according to the original lifecycle. No raw/key removal or source revoke.
        """
        self._owner()
        check(uid in self.nodes)
        self.cleanup_started = True
        node = self.nodes[uid]
        publisher = node.publisher.journal.snapshot()
        if not publisher["cleanup_api_absence_verified"] and any(
            s["intent"] for s in publisher["objects"]
        ):
            return node.publisher.delete_next()
        return nri.delete_next_object(
            node.api,
            node.journal,
            expected_subject=node.journal.header["expected_subject"],
            expected_event_head=node.journal.snapshot()["event_head"],
        )
