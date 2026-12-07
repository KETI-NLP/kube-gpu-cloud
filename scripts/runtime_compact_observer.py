"""Render a node-bound NRI observer and its keyless publisher in one Pod.

The existing source-stage Job must succeed before the Pod is created. Only the
publisher mounts its ingestion token. It sees the signed outbox through a
subPath, never the observer's signing key or the runtime socket.
"""

import hashlib
import os
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlencode

from gpu_platform_agent.observation_outbox import read_private_token

from scripts import render_live_observation_publisher as publisher
from scripts import render_nri_s1_live_session as nri
from scripts.exact_artifact_files import read_private
from scripts.runtime_support_capacity import KEYS, pod_usage, projection


def session_capacity_spec():
    spec = nri.capacity_specs()["session"]
    sender = publisher.capacity_spec()
    (observer,) = spec["containers"]
    initializer = dict(name="initialize-outbox", resources=deepcopy(observer["resources"]))
    spec["initContainers"][:0] = [initializer, *sender["initContainers"]]
    spec["containers"].extend(sender["containers"])
    for item in spec["containers"]:
        item["resources"]["limits"]["cpu"] = "250m"
    return spec


def compact_plan(options, destination):
    v = nri._inputs(**options)
    nri.check(v["identity_profile"] == nri.NODE_SCOPED_IDENTITY, "NodeScopedObserverRequired")
    nri.check(
        set(destination)
        == {"namespace", "namespace_uid", "api_selector", "ca_file", "ca_sha256", "token_file"},
        "CompactPublisherDestinationInvalid",
    )
    target = v["target"]
    reg = v["registered"]
    duration = nri.observation_duration(v["identity_profile"], v["capture_budget_seconds"])
    stage_objects = nri.validate_plan(nri._build(v), v)
    pod = stage_objects[-1]
    secret, egress, ingress, pub = publisher.render(
        dict(
            **reg["registration"]["scope"],
            node=target["node"],
            api_namespace=destination["namespace"],
            api_namespace_uid=destination["namespace_uid"],
            api_selector=destination["api_selector"],
            relay_namespace=target["system_namespace"],
            relay_namespace_uid=target["system_namespace_uid"],
        ),
        reg,
        read_private_token(destination["token_file"]),
        read_private(Path(destination["ca_file"]), maximum=32768),
        destination["ca_sha256"],
        v["attempt_id"],
        v["image_ref"],
        duration_seconds=duration,
    )["objects"]

    spec = pod["spec"]
    pub_spec = pub["spec"]
    pod["metadata"]["labels"].update(pub["metadata"]["labels"])
    journal = spec["volumes"][0]["hostPath"]["path"]
    private, inputs, outbox = pub_spec["volumes"]
    nri.check(outbox["hostPath"]["path"] == journal + "/outbox", "CompactOutboxScopeChanged")
    # The session uses per-container UIDs. Mount this projection only into the
    # publisher's non-root copier, which creates its owner-only credential file.
    inputs["secret"]["defaultMode"] = 0o444
    spec["volumes"].extend([private, inputs])
    (observer,) = spec["containers"]
    (init,) = pub_spec["initContainers"]
    (sender,) = pub_spec["containers"]
    # Populate the exact source DB before kubelet resolves the publisher subPath.
    # Exclusive mkdir prevents a new Pod from claiming a previous attempt's DB.
    initialize = dict(
        name="initialize-outbox",
        image=observer["image"],
        imagePullPolicy=observer["imagePullPolicy"],
        command=[
            "python",
            "-I",
            "-B",
            "-c",
            "import sys\n"
            "from pathlib import Path\n"
            "from gpu_platform_agent.observation_outbox import ObservationOutbox, read_registration\n"
            "root = Path(sys.argv[1])\n"
            "registered = read_registration(root / 'registration.json')\n"
            "if registered['registration']['source_id'] != root.name:\n"
            "    raise SystemExit('CompactOutboxScopeChanged')\n"
            "outbox = root / 'outbox'\n"
            "outbox.mkdir(mode=0o700)\n"
            "ObservationOutbox(outbox, registered).close()\n",
            journal,
        ],
        volumeMounts=[dict(name="journal", mountPath=journal)],
        resources=deepcopy(observer["resources"]),
        securityContext=deepcopy(observer["securityContext"]),
    )
    # Both regular initializers must finish before the long-lived socket lease.
    spec["initContainers"][0:0] = [initialize, init]
    sender["volumeMounts"] = [
        dict(name="private", mountPath="/private", readOnly=True),
        dict(name="journal", mountPath="/outbox", subPath="outbox"),
    ]
    sender["command"].append("--drain-terminal")
    for container in (sender, observer):
        container["resources"]["limits"]["cpu"] = "250m"
    spec["containers"].append(sender)
    nri.check(projection(spec) == session_capacity_spec(), "CompactResourcesChanged")
    return [*stage_objects[:-1], secret, egress, ingress, pod]


def assess_capacity(preparations, collector_spec, quota):
    """Model a terminal preparation followed by stage OR observer on each node.

    Quota usage must be the baseline before creating the preparations. Never
    deduct an observed Pod. The API remains responsible for actual admission.
    """
    from decimal import Decimal
    from itertools import product

    from gpu_platform.domain.serving_resource_budget import quantity

    nodes = tuple(preparations)
    nri.check(len(nodes) == 2, "CompactNodesChanged")
    for node, spec in preparations.items():
        nri.check(
            len(spec["containers"]) == 1
            and spec["containers"][0]["name"] == "report"
            and spec["restartPolicy"] == "Never"
            and spec["nodeName"] == node,
            "TerminalPreparationRequired",
        )
        nri.check(
            all(e["name"] != "GP_RETAIN_PREPARATION" for e in spec["containers"][0].get("env", [])),
            "TerminalPreparationRequired",
        )
    hard = quota["spec"]["hard"]
    used = quota["status"]["used"]
    nri.check(
        quota["kind"] == "ResourceQuota"
        and quota["apiVersion"] == "v1"
        and not quota["metadata"].get("deletionTimestamp")
        and not quota["spec"].get("scopes")
        and not quota["spec"].get("scopeSelector")
        and hard == quota["status"]["hard"]
        and set(hard) == set(used) == KEYS,
        "CompactQuotaChanged",
    )
    phases = [[pod_usage(preparations[n]) for n in nodes]]
    collector = pod_usage(collector_spec)
    stage = pod_usage(nri.capacity_specs()["stage"])
    session = pod_usage(session_capacity_spec())
    for pair in product((stage, session), repeat=2):
        phases.append([collector, *pair])
    required = {
        k: quantity(used[k]) + max(sum((p[k] for p in group), Decimal(0)) for group in phases)
        for k in KEYS
    }
    exceeded = sorted(k for k, v in required.items() if v > quantity(hard[k]))
    return dict(
        fits=not exceeded,
        exceeded=exceeded,
        required={k: format(v.normalize(), "f") for k, v in required.items()},
        snapshot_is_not_reservation=True,
    )


def helm_session_values(journal, items):
    """Export one public Pod only after the exact source-stage Job was accepted."""
    from scripts.nri_s1_live_session_lifecycle import LiveSessionLifecycleJournal

    nri.check(type(journal) is LiveSessionLifecycleJournal, "CompactStageJournalRequired")
    state = journal.snapshot()
    nri.check(
        items[:6] == journal.plan[:6]
        and len(state["created"]) == 6
        and state["stage_accepted"]
        and not state["unknown_create_outcome"]
        and not state["unknown_delete_outcome"]
        and not state["unconfirmed_create_current"]
        and all(not item["absent"] for item in state["created"]),
        "CompactStageIncomplete",
    )
    job = state["created"][-1]
    terminal = state["stage_terminal"]
    session = items[-1]
    nri.check(
        terminal["runtime_image_id"] == journal.header["image_id"]
        and session["metadata"]["annotations"] == journal.plan[-1]["metadata"]["annotations"],
        "CompactStageMismatch",
    )
    return dict(
        session=session,
        stage=dict(
            name=job["name"],
            uid=job["uid"],
            pod=terminal["pod_name"],
            podUID=terminal["pod_uid"],
            accountUID=state["created"][0]["uid"],
            node=journal.target["node"],
        ),
    )


class CompactScheduledSource:
    """The source registered for one real scheduled node and both workload Pod UIDs."""

    def __init__(self, registration, pod, management, node_name):
        self.registration = registration
        self.pod = pod
        self.management = management
        self.node_name = node_name
        self.identity = None

    def synchronized(self):
        from uuid import UUID

        from gpu_platform_evidence import digest
        from gpu_platform_evidence.observation import verify

        from scripts import nri_s1_live_session_lifecycle as lifecycle

        reg = self.registration
        if not reg.registration_confirmed():
            return False
        meta = self.pod["metadata"]
        path = f"/api/v1/namespaces/{meta['namespace']}/pods"
        query = urlencode({"fieldSelector": "metadata.name=" + meta["name"], "limit": 2})
        page = self.management.get(path + "?" + query)
        nri.check(
            page["apiVersion"] == "v1"
            and page["kind"] == "PodList"
            and not page.get("metadata", {}).get("continue"),
            "CompactObserverLookupChanged",
        )
        items = page["items"]
        if not items:
            return False
        (item,) = items
        pod = {"apiVersion": "v1", "kind": "Pod", **item}
        current = lifecycle._safe_response(self.pod, pod)
        nri.check(
            pod["spec"].get("nodeName") in (None, self.node_name), "CompactObserverNodeChanged"
        )
        image_id = self.pod["metadata"]["annotations"]["gpu-platform.dev/image-id"]
        statuses = pod.get("status", {}).get("containerStatuses", [])
        names = {c["name"] for c in self.pod["spec"]["containers"]}
        if not (
            pod.get("status", {}).get("phase") == "Running"
            and pod["spec"].get("nodeName") == self.node_name
            and len(statuses) == len(names)
            and {c["name"] for c in statuses} == names
            and all(
                c.get("ready") is True
                and c["restartCount"] == 0
                and c["state"].get("running")
                and c["imageID"] == image_id
                for c in statuses
            )
        ):
            return False
        binding = reg.registered["registration"]
        token = read_private(reg.directory / "source.token", maximum=16384).decode("ascii")
        headers = {"Authorization": "Bearer " + token}
        path = "/internal/v1/observation-sessions"
        request = reg.registration_api.client.request
        sessions = request("GET", path, headers=headers)["items"]
        if not sessions:
            return False
        nri.check(len(sessions) == 1, "CompactSourceSessionChanged")
        sid = str(UUID(sessions[0]["session_id"]))
        view = request("GET", path + "/" + sid, headers=headers)
        nri.check(
            view["session_id"] == sid
            and view["source_id"] == binding["source_id"]
            and view["epoch"] == binding["epoch"]
            and view["current_registration"] is True,
            "CompactSourceSessionChanged",
        )
        # Central ingestion verifies the signed Configure -> Synchronize sequence.
        # This is readiness to observe later callbacks, never a GPU or billing receipt.
        if view["state"] != "Observing" or not (
            2 <= view["head_sequence"] == view["maximum_sequence"]
        ):
            return False
        if self.identity is None:
            previous = "0" * 64
            for sequence, kind in ((1, "Configure"), (2, "Synchronize")):
                exported = reg.registration_api.raw(sid, sequence)
                batch = verify(exported["envelope"], reg.registered)
                nri.check(
                    batch["session_id"] == sid
                    and batch["sequence"] == sequence
                    and batch["kind"] == kind
                    and batch["previous_hash"] == previous,
                    "CompactSignedPrefixChanged",
                )
                previous = digest(batch)
        pin = (current["uid"], sid, tuple(sorted((c["name"], c["containerID"]) for c in statuses)))
        nri.check(self.identity in (None, pin), "CompactSourceSessionChanged")
        self.identity = pin
        return True


class CompactScheduledPair:
    def __init__(self, factory):
        self.factory = factory
        self.sources = {}
        self.graph = None
        self.published = False

    def advance(self, group, pods, boots, current):
        from gpu_platform_evidence import canonical

        from scripts.release_pilot_kubernetes_bundle import _write_new
        from scripts.runtime_serving_observation_barrier import _graph

        graph = _graph(group, pods, boots)
        if self.graph is None:
            self.graph = graph
            for uid in sorted(boots):
                current()
                self.sources[uid] = self.factory.build_compact(uid, group, pods, boots)
            current()
            for source in self.sources.values():
                current()
                source.registration.register_once()
            current()
            index = {
                "group_id": group["id"],
                "lws_uid": group["lws_uid"],
                "attempt_id": group["attempt_id"],
                "graph_sha256": hashlib.sha256(graph).hexdigest(),
                "sources": {
                    uid: source.registration.registered["registration"]["source_id"]
                    for uid, source in self.sources.items()
                },
            }
            root = self.factory.directory
            # Readers polling the final name must only see the complete fsynced index.
            pending = root / ".compact-pair.pending"
            _write_new(pending, canonical(index), 0o600)
            final = root / "compact-pair.json"
            nri.check(not final.exists(), "CompactPairAlreadyPublished")
            pending.rename(final)
            fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            self.published = True
        nri.check(
            self.published and self.graph == graph and self.sources.keys() == boots.keys(),
            "CompactPairChanged",
        )
        return self.ready()

    def ready(self):
        return (
            self.published
            and len(self.sources) == 2
            and all(s.synchronized() for s in self.sources.values())
        )
