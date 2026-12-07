"""Actual scheduled graph -> existing source registration/NRI/publisher plans.

No fixture admission/physical authority, runtime restart, accountant or refund.
Local source material/registration intents are FIRST-only and retained on failure.
Known central registration response loss replays only the SAME existing operation;
Kubernetes creates keep their original lifecycle's no-rePOST/UID rules.
"""

import copy
import hashlib
import math
import os
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from gpu_platform_agent.nri_prospective_registration import (
    compact_install_ids,
    prepare_prospective_registration,
)
from gpu_platform_client.observations import ObservationClient
from gpu_platform_evidence import canonical, digest

from scripts import live_observation_publisher_lifecycle as publisher
from scripts import nri_s1_live_session_lifecycle as nri
from scripts import render_nri_s1_live_session as renderer
from scripts.exact_artifact_files import read_private
from scripts.observer_outbox_reader import ObserverOutboxReader
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.run_release_pilot_scope_operator import _unique_json
from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_first_kubelet import submitted_members
from scripts.runtime_live_publisher_link import LivePublisherLink
from scripts.runtime_observation_read_batch import OriginalObservationReadBatch
from scripts.runtime_observer_ready_files import RuntimeReadyFilesReader
from scripts.runtime_serving_observation_barrier import LiveObservationReads, _graph


def check(value):
    if not value:
        raise ValueError("ScheduledObservationFactoryRejected")


class ObserverServiceAccountConflict(ValueError):
    def __init__(self, node_uid):
        super().__init__("ObserverServiceAccountConflict")
        self.node_uid = node_uid


CAPTURE_DRAIN_SECONDS = 120


def capture_budget(group, observed_at):
    """Cover the immutable whole group deadline and bounded raw/ACK drain.

    This is only a capture lifetime, not permission to execute beyond the group
    deadline or to retry, infer release, refund Unknown or renew a source.
    Historical plans without this option keep their exact 100-second rendering.
    """
    check(type(observed_at) is datetime and observed_at.utcoffset() is not None)
    deadline = datetime.fromisoformat(group["deadline"])
    check(deadline.utcoffset() is not None and deadline > observed_at)
    seconds = math.ceil((deadline - observed_at).total_seconds()) + CAPTURE_DRAIN_SECONDS
    check(1 <= seconds <= renderer.MAX_CAPTURE_BUDGET_SECONDS)
    return seconds


def private_json(path):
    return _unique_json(
        read_private(path, maximum=1048576), "ScheduledObservationPrivateInputRejected"
    )


def admission_manifest(directory, group):
    route = private_json(Path(directory) / "bound-route.json")
    result = private_json(Path(directory) / "route-response.json")
    check(route["group_id"] == group["id"] and route["attempt_id"] == group["attempt_id"])
    check(route["project_id"] == group["project_id"])
    check(route["runtime_sha256"] == digest(group["binding"]["user_runtime"]))
    check(result["deployment_id"] == group["deployment_id"] and result["group_id"] == group["id"])
    check(result["generation"] == 1 and result["route_sha256"] == digest(route))
    return route["manifest_sha256"]


class RegistrationOperations:
    def __post_init__(self):
        self.pid = os.getpid()
        self.pin = canonical((self.values, self.key, self.registered))

    def _owner(self):
        # Before inherited clients, journal locks or private source reads.
        check(self.pid == os.getpid())

    def _current_registration_inputs(self):
        self._owner()
        check(canonical((self.values, self.key, self.registered)) == self.pin)
        check(private_json(self.directory / "registration-request.json") == self.values)
        check(private_json(self.directory / "registration-key.json") == {"key": self.key})
        check(private_json(self.directory / "source/registration.json") == self.registered)
        check(
            hashlib.sha256(read_private(self.directory / "source.token", maximum=16384)).hexdigest()
            == self.values["token_hash"]
        )

    def registration_confirmed(self):
        self._current_registration_inputs()
        path = self.directory / "registration-response.json"
        if not path.exists():
            return False
        response = private_json(path)
        reg = self.registered["registration"]
        check(
            canonical(response)
            == canonical(
                dict(
                    source_id=reg["source_id"],
                    epoch=reg["epoch"],
                    revision=1,
                    registration_digest=digest(self.registered),
                    revoked=False,
                )
            )
        )
        return True

    def _register(self):
        self._current_registration_inputs()
        response = self.registration_api.register(copy.deepcopy(self.values), 0, self.key)
        reg = self.registered["registration"]
        check(
            canonical(response)
            == canonical(
                dict(
                    source_id=reg["source_id"],
                    epoch=reg["epoch"],
                    revision=1,
                    registration_digest=digest(self.registered),
                    revoked=False,
                )
            )
        )
        self._current_registration_inputs()
        _write_new(self.directory / "registration-response.json", canonical(response), 0o600)
        self._sync()

    def _sync(self):
        self._owner()
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def register_once(self):
        check(not self.registration_confirmed())
        _write_new(
            self.directory / "registration-intent.json",
            canonical(dict(request_sha256=digest(self.values), key=self.key, expected_revision=0)),
            0o600,
        )
        self._sync()  # BEFORE the existing central mutation
        self._register()

    def current_source(self):
        check(self.registration_confirmed())
        token = read_private(self.directory / "source.token", maximum=16384).decode("ascii")
        result = self.registration_api.client.request(
            "GET", "/internal/v1/observation-sessions", headers={"Authorization": "Bearer " + token}
        )
        check(type(result) is dict and set(result) == {"items"} and type(result["items"]) is list)
        self._current_registration_inputs()
        return True  # authenticated CURRENT token; NOT prefix/physical authority

    def reconcile_registration(self):
        check(not self.registration_confirmed())
        check(
            private_json(self.directory / "registration-intent.json")
            == dict(request_sha256=digest(self.values), key=self.key, expected_revision=0)
        )
        # Existing central operation replay rechecks current admin/tenant and
        # preserves CAS/audit/history. NOT a new source/epoch/key or cluster retry.
        self._register()


@dataclass
class ScheduledRegistration(RegistrationOperations):
    registered: dict
    registration_api: ObservationClient
    directory: Path
    values: dict
    key: str


@dataclass
class PreparedObservationNode(RegistrationOperations):
    api: object
    journal: object
    registered: dict
    publisher: object
    reads: LiveObservationReads
    registration_api: ObservationClient
    directory: Path
    values: dict
    key: str


class ScheduledObserverFactory:
    def __init__(
        self,
        directory,
        owner,
        read_pods,
        read_lws,
        operator,
        kubernetes,
        nodes,
        admission_directory,
        product,
        ca,
        ca_sha256,
        *,
        support_capacity=None,
        observer_relay=None,
        s1_request_uid=None,
    ):
        from scripts.runtime_support_capacity import OriginalSupportCapacity

        check(support_capacity is None or type(support_capacity) is OriginalSupportCapacity)
        check(type(nodes) is dict and len(nodes) == 2)
        if support_capacity is not None:
            check(set(nodes) == set(support_capacity.plan["holders"]))
        check(type(ca) is bytes and hashlib.sha256(ca).hexdigest() == ca_sha256)
        self.directory = create_directory(Path(directory))
        self.evidence_pin = directory_pin(self.directory)
        self.owner, self.read_pods, self.read_lws = owner, read_pods, read_lws
        self.registration_api = ObservationClient(operator)
        self.kubernetes = kubernetes
        self.nodes = nodes
        self.admission_directory = Path(admission_directory)
        self.product = copy.deepcopy(product)
        self.ca, self.ca_sha256 = ca, ca_sha256
        self.support_capacity = support_capacity
        self.observer_relay = observer_relay
        self.s1_request_uid = s1_request_uid
        self.pid = os.getpid()
        self.built = set()
        self.retained = {}
        self.pin = self._fingerprint()

    def _fingerprint(self):
        cfg = {
            uid: {
                k: (str(v) if isinstance(v, Path) else v)
                for k, v in node.items()
                if k not in {"api", "publisher_api"}
            }
            for uid, node in self.nodes.items()
        }
        return (
            id(self.owner),
            id(self.read_pods),
            id(self.read_lws),
            id(self.registration_api),
            id(self.kubernetes),
            id(self.support_capacity),
            id(self.observer_relay),
            self.s1_request_uid,
            canonical(cfg),
            canonical(self.product),
            hashlib.sha256(self.ca).hexdigest(),
            self.ca_sha256,
            str(self.admission_directory),
            tuple((uid, id(n["api"]), id(n["publisher_api"])) for uid, n in self.nodes.items()),
            str(self.directory),
            self.evidence_pin,
        )

    def _current(self):
        check(self.pid == os.getpid())  # Before fingerprint/provider/file/journal access.
        check(self._fingerprint() == self.pin)
        current_directory(self.directory, self.evidence_pin)

    def preflight(self):
        self._current()
        # These exact destinations become NetworkPolicy ipBlocks in the NRI
        # renderer. Reject an incompatible endpoint on EITHER node before any
        # prerequisite IO, central reserve, or FIRST-only source/key creation.
        for cfg in self.nodes.values():
            renderer._api_endpoint(cfg["api_server"])
        if self.support_capacity is not None:
            self.support_capacity.preflight()
        for uid, cfg in self.nodes.items():
            target = renderer.load_target(cfg["target_file"])
            check(target["node_uid"] == uid)
            if self.support_capacity is not None:
                check(
                    target["system_namespace"] == self.support_capacity.plan["namespace"]
                    and target["system_namespace_uid"] == self.support_capacity.namespace_uid
                    and self.support_capacity.plan["holders"][uid]["spec"]["nodeName"]
                    == target["node"]
                )
            renderer.verify_host_impact_receipt(
                cfg["host_impact_file"],
                target_file=cfg["target_file"],
                **({"host_inputs_sha": cfg["host_inputs_sha"]} if "host_inputs_sha" in cfg else {}),
            )
            if getattr(cfg["api"], "scope_verified", False) is True:
                before = nri._target_snapshot(cfg["api"], target, cfg["runtime"])
                check(nri._target_snapshot(cfg["api"], target, cfg["runtime"]) == before)
            else:
                nri.verify_transport_target(cfg["api"], target, cfg["runtime"])
            account = dict(
                kind="ServiceAccount",
                metadata=dict(
                    name=renderer.observer_service_account(target, renderer.NODE_SCOPED_IDENTITY),
                    namespace=target["system_namespace"],
                ),
            )
            if nri._get_optional(cfg["api"], account) is not None:
                raise ObserverServiceAccountConflict(uid)
            check(cfg["helper"]["node"] == target["node"])
            check(cfg["helper"]["host_root_mount_read_only"] is True)
        if self.support_capacity is not None:
            self.support_capacity.preflight()
        self._current()

    def build(self, uid, group, pods, boots):
        return self._build(uid, group, pods, boots, compact=False)

    def build_compact(self, uid, group, pods, boots):
        return self._build(uid, group, pods, boots, compact=True)

    def _build(self, uid, group, pods, boots, *, compact):
        self._current()
        check(uid in self.nodes and uid not in self.built)
        budget = capture_budget(group, datetime.now(UTC))  # Before any FIRST/key/IO effect.
        self.built.add(uid)  # FIRST-only before key/file effects; no reconstruction
        cfg = self.nodes[uid]
        target = renderer.load_target(cfg["target_file"])
        check(target["boot_id"] == boots[uid])
        expected = _graph(group, pods, boots)
        current = self.owner.serving_group(group["deployment_id"])
        current_pods = self.read_pods(group["binding"]["namespace"])
        check(_graph(current, current_pods, boots) == expected)
        check(
            current["project_id"] == group["project_id"]
            and current.get("tenant_id") == group.get("tenant_id")
        )
        selected = submitted_members(current, current_pods, boots)
        central = group["binding"]
        ns = central["namespace"]
        from gpu_platform.domain.serving_execution import group_name

        lws_name = group_name(group["id"])
        lws = self.read_lws(ns, lws_name)
        node = cfg["api"].request("GET", "/api/v1/nodes/" + target["node"])
        namespace = cfg["api"].request("GET", "/api/v1/namespaces/" + ns)
        manifest = admission_manifest(self.admission_directory, group)
        declared = [
            dict(
                rank=m["member_selector"]["rank"],
                name=m["pod_name"],
                uid=m["member_selector"]["pod_uid"],
                node=central["ranks"][m["member_selector"]["rank"]]["node_name"],
            )
            for m in selected
        ]
        root = create_directory(self.directory / uid)
        self.retained[uid] = {"directory": root}
        source = root / "source"
        ticket = self.s1_request_uid if compact else None
        prepare_prospective_registration(
            source,
            s1_request_uid=ticket,
            cluster_uid=central["cluster_uid"],
            build_digest=cfg["image_id"].removeprefix("sha256:"),
            principal=f"system:serviceaccount:{target['system_namespace']}:{renderer.observer_service_account(target, renderer.NODE_SCOPED_IDENTITY)}",
            group_state=current["state"],
            expected_namespace=dict(name=ns, uid=central["namespace_uid"]),
            expected_group=dict(
                group_id=group["id"],
                attempt_id=group["attempt_id"],
                lws_name=lws_name,
                lws_uid=group["lws_uid"],
            ),
            expected_pods=declared,
            expected_manifest_sha256=manifest,
            expected_node=dict(
                name=target["node"], uid=uid, boot_id=boots[uid], runtime=cfg["runtime"]
            ),
            namespace=namespace,
            lws=lws,
            pods=[
                p
                for p in current_pods
                if p.get("metadata", {}).get("labels", {}).get("gpu-platform.dev/group-attempt")
                == group["id"]
            ],
            node=node,
        )
        registered = private_json(source / "registration.json")
        binding = private_json(source / "binding.json")
        token = secrets.token_urlsafe(32)
        _write_new(root / "source.token", token.encode(), 0o600)
        options = dict(
            source_directory=source,
            target_file=cfg["target_file"],
            host_impact_file=cfg["host_impact_file"],
            attempt_id=compact_install_ids(ticket, uid)["publisher"] if ticket else str(uuid4()),
            image_ref=cfg["image_ref"],
            image_id=cfg["image_id"],
            api_server=cfg["api_server"],
            api_ca_sha256=cfg["api_ca_sha256"],
            identity_profile=renderer.NODE_SCOPED_IDENTITY,
            capture_budget_seconds=budget,
        )
        if "host_inputs_sha" in cfg:
            options["host_inputs_sha"] = cfg["host_inputs_sha"]
        if compact:
            options["stage_termination_receipt"] = True
        plan = root / "nri-plan"
        renderer.render_plan(plan, **options)
        journal_dir = root / "nri-journal"
        journal_dir.mkdir(mode=0o700)
        journal = nri.LiveSessionLifecycleJournal(
            journal_dir, plan, options, self.kubernetes.subject
        )
        self.retained[uid]["nri_journal"] = journal
        values = dict(
            project_id=group["project_id"],
            registration=registered,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            reason="Original current scheduled user member; prospective NRI observations only",
        )
        key = "scheduled-observer-" + registered["registration"]["source_id"]
        _write_new(root / "registration-request.json", canonical(values), 0o600)
        _write_new(root / "registration-key.json", canonical(dict(key=key)), 0o600)
        current = self.owner.serving_group(group["deployment_id"])
        check(_graph(current, self.read_pods(ns), boots) == expected)
        check(
            current["project_id"] == group["project_id"]
            and current.get("tenant_id") == group.get("tenant_id")
        )
        self._current()
        registration = dict(
            registered=registered,
            registration_api=self.registration_api,
            directory=root,
            values=values,
            key=key,
        )
        if compact:
            from scripts.runtime_compact_observer import CompactScheduledSource, compact_plan

            ca_file = root / "product-ca.pem"
            _write_new(ca_file, self.ca, 0o600)
            destination = dict(
                **self.product,
                ca_file=str(ca_file),
                ca_sha256=self.ca_sha256,
                token_file=str(root / "source.token"),
            )
            items = compact_plan(options, destination)
            check(items[:6] == journal.plan[:6])
            # Private stage input includes the source key and the publisher's ingest token.
            # Publish the pair index only after both node directories have been built.
            stage = dict(apiVersion="v1", kind="List", items=items[:-1])
            _write_new(root / "compact-stage.json", canonical(stage), 0o600)
            _write_new(
                root / "compact-options.json",
                canonical({k: str(v) if isinstance(v, Path) else v for k, v in options.items()}),
                0o600,
            )
            _write_new(root / "compact-destination.json", canonical(destination), 0o600)
            return CompactScheduledSource(
                ScheduledRegistration(**registration), items[-1], self.kubernetes, target["node"]
            )
        pub_target = dict(
            **registered["registration"]["scope"],
            node=target["node"],
            api_namespace=self.product["namespace"],
            api_namespace_uid=self.product["namespace_uid"],
            api_selector=self.product["api_selector"],
            relay_namespace=target["system_namespace"],
            relay_namespace_uid=target["system_namespace_uid"],
        )
        pub_plan = publisher.prepare(
            root / "publisher",
            pub_target,
            registered,
            token,
            self.ca,
            self.ca_sha256,
            str(uuid4()),
            cfg["image_ref"],
            cfg["image_id"],
            self.kubernetes.subject,
            duration_seconds=budget,
        )
        pub_journal = publisher.PublisherJournal(root / "publisher", pub_plan["plan_sha256"])
        self.retained[uid]["publisher_journal"] = pub_journal
        files = RuntimeReadyFilesReader(
            self.kubernetes,
            cfg["api"],
            journal,
            registered,
            cfg["helper"],
            cfg["prefix"],
            cfg["manifest_sha256"],
            relay=None
            if self.observer_relay is None
            else lambda request: self.observer_relay(uid, request),
        )
        url = "https://gpu-platform-api." + self.product["namespace"] + ".svc.cluster.local:8443"
        outbox = ObserverOutboxReader(
            self.kubernetes,
            cfg["api"],
            journal,
            registered,
            url,
            token,
            self.ca,
            self.ca_sha256,
            relay_files=files if self.observer_relay is not None else None,
        )
        link = LivePublisherLink(cfg["publisher_api"], pub_journal, outbox, files)
        link.dry_run()
        reads = LiveObservationReads(
            binding,
            registered,
            cfg["api"],
            journal,
            files,
            link.read_published_prefix,
            read_current_batch=OriginalObservationReadBatch(files, link),
        )
        return PreparedObservationNode(
            **registration, api=cfg["api"], journal=journal, publisher=link, reads=reads
        )
