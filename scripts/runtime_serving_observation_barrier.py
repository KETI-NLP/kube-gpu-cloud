"""Pair current admitted members, original live NRI and published raw/ACK prefix.

Read adapters use the existing authenticated API, original lifecycle and on-node
outbox; they must not cache booleans or recreate source/session/observer owners.
This operational barrier is NOT native, allocation, fence or settlement authority.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpu_platform_agent.nri_prospective_registration import validate_prospective_binding
from gpu_platform_agent.nri_s1_socket_lease import S1_POLICY, S1_SOCKET
from gpu_platform_agent.nri_s1_socket_lease_session import _validate_plan, _validate_ready
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import registration

from scripts.nri_s1_live_session_lifecycle import (
    JOURNAL_ROOT,
    LiveSessionLifecycleJournal,
    ObserverExitedBeforeReady,
    observe_session_ready,
)
from scripts.render_nri_s1_live_session import NODE_SCOPED_IDENTITY, observer_service_account
from scripts.runtime_first_kubelet import submitted_members
from scripts.runtime_observation_read_batch import OriginalObservationReadBatch


def check(value):
    if not value:
        raise ValueError("ServingObservationBarrierRejected")


@dataclass(frozen=True)
class LiveObservationReads:
    binding: dict
    registered: dict
    api: Any
    journal: LiveSessionLifecycleJournal
    read_runtime_ready: Callable[[], tuple[dict, dict]]
    read_published_prefix: Callable[[str, int, str], dict]
    read_current_batch: OriginalObservationReadBatch | None = None


def _graph(group, pods, boots):
    members = submitted_members(group, pods, boots)
    return canonical(
        dict(
            group={
                key: group[key]
                for key in ("id", "deployment_id", "attempt_id", "lws_uid", "binding", "deadline")
            },
            members=members,
        )
    )


def serving_observation_ready(
    owner, read_pods, read_lws, group, pods, boots, sources, *, clock=None
):
    """Fresh paired read, allowing Pending→Running/status/RV churn of SAME members.

    `read_published_prefix` calls the existing source-local outbox checker with
    the EXACT receipt's session/sequence/head, never flushes or writes ACKs here.
    Both source prefixes and original live observers are checked twice around
    the other node's reads. No timer releases Unknown or closes original actors.
    """
    sessions: dict[str, Any] = {}
    try:
        return _serving_observation_ready(
            owner,
            read_pods,
            read_lws,
            group,
            pods,
            boots,
            sources,
            clock=clock,
            sessions=sessions,
        )
    finally:
        for session in sessions.values():
            session.close()  # Read contexts only, never observer/native close.


def _serving_observation_ready(
    owner, read_pods, read_lws, group, pods, boots, sources, *, clock, sessions
):
    clock = clock or (lambda: datetime.now(UTC))
    group, pods, boots = json.loads(canonical((group, pods, boots)))
    check(type(sources) is dict and len(sources) == 2 and set(sources) == set(boots))
    check(len({id(value.journal) for value in sources.values()}) == 2)
    expected = _graph(group, pods, boots)
    source_pins = {}
    for uid, reads in sources.items():
        check(type(reads) is LiveObservationReads)
        validate_prospective_binding(reads.binding)
        registration(reads.registered)
        source = reads.registered["registration"]
        binding = reads.binding
        node = binding["node"]
        header, target = reads.journal.header, reads.journal.target
        check(reads.journal.options["identity_profile"] == NODE_SCOPED_IDENTITY)
        check(
            source["principal"]
            == f"system:serviceaccount:{target['system_namespace']}:{observer_service_account(target, NODE_SCOPED_IDENTITY)}"
        )
        check(node["name"] == target["node"])
        check(node["uid"] == uid and node["boot_id"] == boots[uid])
        check(source["authority_binding"] == digest(binding))
        check(
            source["scope"]
            == dict(cluster_uid=binding["cluster_uid"], node_uid=uid, boot_id=boots[uid])
        )
        check(reads.registered["pod_uids"] == sorted(p["uid"] for p in binding["pods"]))
        check(
            reads.registered["runtime_name"] + "://" + reads.registered["runtime_version"]
            == node["runtime"]
        )
        check(
            header["source_id"] == source["source_id"]
            and header["registration_digest"] == digest(reads.registered)
        )
        check(
            target["cluster_uid"] == binding["cluster_uid"]
            and target["node_uid"] == uid
            and target["boot_id"] == boots[uid]
        )
        check(callable(reads.read_runtime_ready) and callable(reads.read_published_prefix))
        source_pins[uid] = (
            canonical((binding, reads.registered)),
            reads.journal.snapshot()["event_head"],
        )
    check(len({reads.registered["registration"]["source_id"] for reads in sources.values()}) == 2)
    check(len({reads.registered["registration"]["principal"] for reads in sources.values()}) == 2)
    shared = [
        canonical(
            {
                key: reads.binding[key]
                for key in ("cluster_uid", "namespace", "group", "manifest_sha256", "pods")
            }
        )
        for reads in sources.values()
    ]
    check(shared[0] == shared[1])
    binding = next(iter(sources.values())).binding
    central = group["binding"]
    check(binding["cluster_uid"] == central["cluster_uid"])
    check(binding["namespace"] == dict(name=central["namespace"], uid=central["namespace_uid"]))
    check(
        all(
            binding["group"][key] == group[field]
            for key, field in (
                ("group_id", "id"),
                ("attempt_id", "attempt_id"),
                ("lws_uid", "lws_uid"),
            )
        )
    )
    selected = submitted_members(group, pods, boots)
    for member, declared in zip(selected, binding["pods"], strict=True):
        selector = member["member_selector"]
        rank = selector["rank"]
        check(
            declared
            == dict(
                rank=rank,
                name=member["pod_name"],
                uid=selector["pod_uid"],
                node=central["ranks"][rank]["node_name"],
            )
        )

    def current_graph():
        current = owner.serving_group(group["deployment_id"])
        current_pods = read_pods(central["namespace"])
        check(_graph(current, current_pods, boots) == expected)
        check(datetime.fromisoformat(current["deadline"]) > clock())
        lws = read_lws(central["namespace"], binding["group"]["lws_name"])
        meta = lws.get("metadata", {})
        check(
            lws.get("apiVersion") == "leaderworkerset.x-k8s.io/v1"
            and lws.get("kind") == "LeaderWorkerSet"
        )
        check(
            all(
                meta.get(key) == value
                for key, value in dict(
                    name=binding["group"]["lws_name"],
                    uid=group["lws_uid"],
                    namespace=central["namespace"],
                ).items()
            )
        )
        check(not meta.get("deletionTimestamp"))
        annotations = meta.get("annotations", {})
        check(
            annotations.get("gpu-platform.dev/group-attempt") == group["id"]
            and annotations.get("gpu-platform.dev/manifest-sha256") == binding["manifest_sha256"]
        )
        for pod in current_pods:
            meta = pod.get("metadata", {})
            if meta.get("labels", {}).get("gpu-platform.dev/group-attempt") != group["id"]:
                continue
            labels = meta["labels"]
            check(labels.get("leaderworkerset.sigs.k8s.io/name") == binding["group"]["lws_name"])
            declared = next(p for p in binding["pods"] if p["uid"] == meta["uid"])
            check(labels.get("leaderworkerset.sigs.k8s.io/worker-index") == str(declared["rank"]))

    current_graph()
    snapshots: dict[str, bytes] = {}
    ready = True
    for uid, reads in sources.items():
        batch = reads.read_current_batch
        if batch is None:
            continue
        check(type(batch) is OriginalObservationReadBatch)
        check(batch.api is reads.api and batch.journal is reads.journal)
        check(canonical(batch.files.registered) == canonical(reads.registered))
        try:
            sessions[uid] = batch.begin()
        except ObserverExitedBeforeReady:
            ready = False
    for _round in range(2):
        for uid, reads in sources.items():
            pin, head = source_pins[uid]
            check(canonical((reads.binding, reads.registered)) == pin)
            batch = reads.read_current_batch
            combined = None
            try:
                if batch is None:
                    report = observe_session_ready(
                        reads.api,
                        reads.journal,
                        expected_subject=reads.journal.header["expected_subject"],
                        expected_event_head=head,
                    )
                else:
                    if uid not in sessions:
                        check(reads.journal.snapshot()["event_head"] == head)
                        ready = False
                        continue
                    combined = sessions[uid].read()
                    check(
                        type(combined) is dict
                        and set(combined) == {"report", "ready", "plan", "prefix"}
                    )
                    report = combined["report"]
            except ObserverExitedBeforeReady:
                # The boolean barrier remains deny-only, while the explicit
                # preparation driver surfaces the precise terminal diagnostic.
                # Still inspect the other node and recheck the graph below;
                # do not hide permission, target, head or transport failures.
                ready = False
                continue
            if not report["observer_ready"]:
                ready = False
                continue
            try:
                if combined is None:
                    receipt, plan = reads.read_runtime_ready()
                else:
                    receipt, plan = combined["ready"], combined["plan"]
            except ObserverExitedBeforeReady:
                # The original may terminate DURING a nested checked read,
                # not just at the first readiness observation above.
                check(canonical((reads.binding, reads.registered)) == pin)
                check(reads.journal.snapshot()["event_head"] == head)
                ready = False
                continue
            _validate_plan(
                plan,
                reads.registered,
                directory=Path(JOURNAL_ROOT) / report["source_id"],
                attempt_id=reads.journal.header["attempt_id"],
            )
            check(plan["socket_path"] == str(S1_SOCKET) and plan["policy"] == S1_POLICY)
            check(digest(plan) == report["socket_plan_sha256"])
            _validate_ready(receipt, reads.registered, plan)
            check(digest(receipt) == report["ready_receipt_sha256"])
            check(
                plan["source_id"] == report["source_id"]
                and plan["registration_digest"] == report["registration_digest"]
            )
            try:
                if combined is None:
                    prefix = reads.read_published_prefix(
                        receipt["session_id"], receipt["sequence"], receipt["head"]
                    )
                else:
                    prefix = combined["prefix"]
            except ObserverExitedBeforeReady:
                check(canonical((reads.binding, reads.registered)) == pin)
                check(reads.journal.snapshot()["event_head"] == head)
                ready = False
                continue
            check(type(prefix) is dict)
            check(
                all(
                    prefix.get(key) == value
                    for key, value in dict(
                        source_id=report["source_id"],
                        epoch=reads.registered["registration"]["epoch"],
                        session_id=receipt["session_id"],
                        sequence=receipt["sequence"],
                        head_hash=receipt["head"],
                    ).items()
                )
            )
            check(
                type(prefix.get("sequence")) is int
                and type(prefix.get("synchronized_prefix_current")) is bool
            )
            check(
                prefix.get("uploaded") == 0
                and type(prefix["uploaded"]) is int
                and prefix.get("local_ACK_writes") == 0
                and type(prefix["local_ACK_writes"]) is int
            )
            check(
                prefix.get("accounting_eligible") is False
                and prefix.get("execution_enabled") is False
            )
            ready = ready and prefix["synchronized_prefix_current"]
            snapshot = canonical((report, receipt, plan))
            if uid in snapshots:
                check(snapshot == snapshots[uid])
            snapshots[uid] = snapshot
            check(
                canonical((reads.binding, reads.registered)) == pin
                and reads.journal.snapshot()["event_head"] == head
            )
        current_graph()
    for session in sessions.values():
        try:
            session.finish()
        except ObserverExitedBeforeReady:
            ready = False
    for uid, reads in sources.items():
        pin, head = source_pins[uid]
        check(canonical((reads.binding, reads.registered)) == pin)
        check(reads.journal.snapshot()["event_head"] == head)
    current_graph()
    return bool(ready)
