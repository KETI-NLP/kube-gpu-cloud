"""Controller-side execution through an installed NVIDIA RuntimeClass."""

import json
import re
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5

from gpu_platform.domain.serving_execution import group_name
from gpu_platform.domain.serving_metering import invocation_metering_blocker
from gpu_platform_evidence import canonical, digest

from scripts.admit_user_serving import admit
from scripts.runtime_first_kubelet import submitted_members


def check(value):
    if not value:
        raise ValueError("NvidiaServingIdentityChanged")


def installer_standby(get, namespace, publication, review_uid, *, now=None):
    """Read the Helm-pinned installer and Kubernetes Job readiness immediately before reserve."""
    check(publication["state"] == "OriginalPairPublished")
    ticket = str(UUID(publication["request_uid"]))
    sha = publication["result_sha256"]
    review_name = "gp-installer-review-" + ticket
    review = get(f"/api/v1/namespaces/{namespace}/configmaps/{review_name}")
    metadata = review["metadata"]
    check(review["kind"] == "ConfigMap" and review.get("immutable") is True)
    check(metadata["namespace"] == namespace and metadata["name"] == review_name)
    check(metadata["uid"] == str(UUID(review_uid)))
    check(
        not metadata.get("deletionTimestamp")
        and set(review["data"]) == {"standby.json", "request.json"}
    )
    pin = json.loads(review["data"]["standby.json"])
    request = json.loads(review["data"]["request.json"])
    check(request["s1_uid"] == ticket and request["image"] == pin["image"])
    check(pin["s1_uid"] == ticket and pin["s1_digest"] == sha)
    name = "gp-observer-install-" + ticket
    job = get(f"/apis/batch/v1/namespaces/{namespace}/jobs/{name}")
    meta, spec, status = job["metadata"], job["spec"], job.get("status", {})
    check(job["kind"] == "Job" and meta["name"] == name and meta["namespace"] == namespace)
    check(meta["uid"] == str(UUID(pin["job_uid"])) and not meta.get("deletionTimestamp"))
    a = meta["annotations"]
    check(a["gpu-platform.dev/s1-uid"] == ticket and a["gpu-platform.dev/s1-digest"] == sha)
    check(pin["expires_at"] == a["gpu-platform.dev/installer-expires"])
    pod = spec["template"]["spec"]
    check(not spec.get("suspend") and spec["backoffLimit"] == 0)
    check(pod["serviceAccountName"] == pin["installer_account"] and pod["restartPolicy"] == "Never")
    initial, probe = pod["initContainers"]
    (main,) = pod["containers"]
    check(initial["name"] == "reviewed-inputs" and probe["name"] == "verify-standby")
    check(main["name"] == "installer" and re.fullmatch(r".+@sha256:[0-9a-f]{64}", pin["image"]))
    check(all(c["image"] == pin["image"] for c in (initial, probe, main)))
    check(
        probe["command"]
        == main["command"]
        == ["python", "-B", "-m", "scripts.install_scheduled_compact_observers"]
    )
    check(probe["args"] == ["--pre-reservation-check", *main["args"]])
    check(status.get("ready") == status.get("active") == 1)
    check(not any(status.get(k) for k in ("failed", "succeeded", "completionTime", "terminating")))
    now = now or datetime.now(UTC)
    started = datetime.fromisoformat(status["startTime"])
    check(
        started
        <= now
        < min(
            datetime.fromisoformat(pin["expires_at"]),
            started + timedelta(seconds=spec["activeDeadlineSeconds"]),
        )
    )
    return {"job_uid": meta["uid"], "review_uid": str(UUID(metadata["uid"])), "s1_digest": sha}


def running_engine_id(pod):
    statuses = pod.get("status", {}).get("containerStatuses", [])
    if len(statuses) != 1:
        return None
    status = statuses[0]
    cid = re.fullmatch(r"containerd://([a-f0-9]{64})", status.get("containerID", ""))
    if (
        cid
        and status.get("name") == "engine"
        and status.get("ready") is True
        and status.get("restartCount") == 0
        and "running" in status.get("state", {})
    ):
        return cid[1]
    return None


class KubernetesNvidiaServing:
    def __init__(
        self,
        placement,
        boots,
        directory,
        verify_pair,
        read_lws,
        *,
        dra_kube=None,
        compact_pair=None,
    ):
        self.placement = canonical(placement)
        self.runtime = placement["runtime"]["runtime_class"]
        check(self.runtime["object"]["name"] == self.runtime["handler"] == "nvidia")
        self.claim_template = (placement["runtime"].get("scope_resource_budget") or {}).get(
            "claim_template"
        )
        self.compact_pair = compact_pair
        self.claims_selected = False
        self.dra_kube = dra_kube
        check(not self.claim_template or self.dra_kube is not None)
        self.boots = dict(boots)
        self.directory = directory
        self.verify_pair = verify_pair
        self.read_lws = read_lws
        self.attempted = False
        self.stop_attempted = False
        self.observer_operator = None
        self.meter_publishers = None
        self.target = None
        self.members = None

    def configure_meter_publishers(self, deployment_id, publishers):
        """The approved input carries only the independent publishers' public identities."""
        check(set(publishers) == {"deployment_id", "usage", "release"})
        check(publishers["deployment_id"] == deployment_id)
        identities = {}
        for kind in ("usage", "release"):
            identity = publishers[kind]
            check(set(identity) == {"owner_id", "public_key"})
            check(str(UUID(identity["owner_id"])) == identity["owner_id"])
            check(re.fullmatch(r"[a-f0-9]{64}", identity["public_key"]))
            identities[kind] = dict(identity)
        for field in ("owner_id", "public_key"):
            check(identities["usage"][field] != identities["release"][field])
        self.meter_publishers = identities

    def register_meter_publishers(self, group, meter):
        check(meter["group_id"] == group["id"])
        check(self.meter_publishers is not None)
        current = {source["kind"]: source for source in meter["sources"]}
        missing = []
        # Compare every existing identity before registering either missing one.
        for kind, identity in self.meter_publishers.items():
            values = dict(
                **identity,
                kind=kind,
                contract="serving-node-journal-v1",
                id=str(uuid5(UUID(group["id"]), "serving-meter:" + kind)),
            )
            if kind in current:
                source = current[kind]
                check(not source["disabled"] and all(source[k] == v for k, v in values.items()))
            else:
                missing.append(values)
        for values in missing:
            key = "nvidia-meter-" + digest([group["id"], values])
            registered = self.observer_operator.serving_meter_source(
                group["deployment_id"],
                dict(**values, reason="Register the approved NVIDIA serving meter publisher"),
                key,
            )
            check(
                registered["group_id"] == group["id"]
                and not registered["disabled"]
                and all(registered[k] == v for k, v in values.items())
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
        observation_operator=None,
        meter_publishers=None,
        installer_ready=None,
    ):
        check(not self.attempted)
        if meter_publishers is None:
            raise ValueError("MeterPublishersRequired")
        self.configure_meter_publishers(deployment_id, meter_publishers)
        if self.claim_template and not callable(installer_ready):
            raise ValueError("MeterInstallerStandbyRequired")

        def current():
            self.verify_pair()
            record = operator.user_serving_placement(deployment_id, profile_id)
            check(record["active"] and canonical(record["profile"]) == self.placement)

        def retain(target):
            check(self.target is None and target["deployment_id"] == deployment_id)
            UUID(target["group_id"])
            self.target = dict(target)
            # Retain stop authority even if registering one of the sources fails.
            group = {"id": target["group_id"], "deployment_id": deployment_id}
            self.register_meter_publishers(group, owner.serving_metering(deployment_id))

        current()
        self.attempted = True
        self.observer_operator = operator if observation_operator is None else observation_operator
        return admit(
            owner,
            operator,
            deployment_id,
            profile_id,
            revision,
            keys,
            draft,
            policy,
            route_pins,
            str(self.directory),
            network=network,
            policy_hashes=policy_hashes,
            before_effect=current,
            on_group_prepared=retain,
            before_reserve=installer_ready,
        )

    def group(self, owner):
        check(self.target is not None)
        group = owner.serving_group(self.target["deployment_id"])
        check(
            group["id"] == self.target["group_id"]
            and group["deployment_id"] == self.target["deployment_id"]
        )
        return group

    def link_running_members(self, group, pods, members, assessment):
        seen = {item["rank"] for item in assessment["provenance"]}
        by_uid = {p["metadata"]["uid"]: p for p in pods}
        changed = False
        for member in members:
            selector = member["member_selector"]
            rank = selector["rank"]
            if rank in seen:
                continue
            cid = running_engine_id(by_uid[selector["pod_uid"]])
            if cid is None:
                continue
            target = dict(rank=rank, pod_uid=selector["pod_uid"], container_id=cid)
            path = (
                f"/api/v1/serving-deployments/{group['deployment_id']}/observation-links:candidate"
            )
            response = self.observer_operator.request(
                "GET",
                path,
                params=dict(
                    **target,
                    group_id=group["id"],
                    lws_uid=group["lws_uid"],
                    boot_id=selector["boot_id"],
                ),
            )
            candidate = response["candidate"]
            if candidate is None:
                continue
            check(all(candidate[k] == v for k, v in target.items()))
            values = dict(**candidate, reason="Link signed observation for the running NVIDIA rank")
            key = "nvidia-link-" + digest(
                [group["id"], group["lws_uid"], response["revision"], values]
            )
            self.observer_operator.create_serving_observation_link(
                group["deployment_id"], values, response["revision"], key
            )
            changed = True
        return changed

    def progress_prepared(self, owner, read_pods, *, max_rounds):
        group = self.group(owner)
        result = dict(
            group_id=group["id"], observation_pending=True, physical_or_accounting_authority=False
        )
        if group["state"] == "Pending":
            return dict(result, phase="awaiting-dispatch")
        check(group["state"] == "Submitted" and group["lws_uid"])
        if self.meter_publishers is not None:
            self.register_meter_publishers(group, owner.serving_metering(group["deployment_id"]))
        binding = group["binding"]
        check(binding["user_runtime"]["runtime_class"] == self.runtime)
        namespace = binding["namespace"]
        name = group_name(group["id"])
        lws = self.read_lws(namespace, name)
        meta = lws["metadata"]
        check(
            lws["kind"] == "LeaderWorkerSet"
            and meta["namespace"] == namespace
            and meta["name"] == name
            and meta["uid"] == group["lws_uid"]
            and not meta.get("deletionTimestamp")
        )
        templates = lws["spec"]["leaderWorkerTemplate"]
        check(templates["size"] == 2 and lws["spec"]["replicas"] == 1)
        for key in ("leaderTemplate", "workerTemplate"):
            check(templates[key]["spec"]["runtimeClassName"] == "nvidia")
        result["lws_uid"] = meta["uid"]
        pods = [
            pod
            for pod in read_pods(namespace)
            if pod["metadata"].get("labels", {}).get("gpu-platform.dev/group-attempt")
            == group["id"]
        ]
        check(len(pods) <= 2)
        if len(pods) < 2 or any(not p["spec"].get("nodeName") for p in pods):
            return dict(result, phase="awaiting-members")
        members = submitted_members(group, pods, self.boots)
        pin = canonical((group["lws_uid"], members))
        check(self.members in (None, pin))
        self.members = pin
        for pod in pods:
            check(pod["spec"]["runtimeClassName"] == "nvidia")
            if not self.claim_template:
                containers = pod["spec"]["containers"]
                check(
                    len(containers) == 1
                    and str(containers[0]["resources"]["limits"]["nvidia.com/gpu"]) == "1"
                )
        budget = binding["user_runtime"].get("scope_resource_budget") or {}
        check(budget.get("claim_template") == self.claim_template)
        if self.claim_template:
            from scripts.runtime_dra_selection import select_claims

            def current():
                self.verify_pair()
                latest = self.group(owner)
                check(
                    latest["state"] == "Submitted"
                    and latest["attempt_id"] == group["attempt_id"]
                    and latest["lws_uid"] == group["lws_uid"]
                    and latest["binding"] == group["binding"]
                    and latest.get("deadline") == group.get("deadline")
                    and not self.stop_attempted
                )

            if self.compact_pair is not None and not self.claims_selected:
                from scripts.runtime_dra_selection import verify_ancestry

                def current_graph():
                    current()
                    observed_lws = self.read_lws(namespace, name)
                    check(
                        observed_lws["metadata"]["uid"] == group["lws_uid"]
                        and not observed_lws["metadata"].get("deletionTimestamp")
                    )
                    latest_pods = read_pods(namespace)
                    check(submitted_members(group, latest_pods, self.boots) == members)
                    for p in latest_pods:
                        if (
                            p["metadata"].get("labels", {}).get("gpu-platform.dev/group-attempt")
                            == group["id"]
                        ):
                            verify_ancestry(self.dra_kube.get, p, namespace, observed_lws)

                current_graph()
                if not self.compact_pair.advance(group, pods, self.boots, current_graph):
                    return dict(result, phase="awaiting-observer-synchronization")

            def before_selection():
                check(not self.claims_selected)
                if self.compact_pair is not None:
                    current_graph()
                    check(self.compact_pair.ready())
                else:
                    current()

            if not select_claims(self.dra_kube, group, pods, lws, before_selection):
                return dict(result, phase="awaiting-claim-allocation")
            self.claims_selected = True
        ready = all(
            any(
                c["type"] == "Ready" and c["status"] == "True"
                for c in p.get("status", {}).get("conditions", [])
            )
            for p in pods
        )
        result.update(members=members, members_ready=ready)
        if not ready:
            return dict(result, phase="awaiting-ready")
        assessment = owner.serving_observation_assessment(group["deployment_id"])
        check(
            assessment["group_id"] == group["id"]
            and assessment["attempt_id"] == group["attempt_id"]
        )
        if self.link_running_members(group, pods, members, assessment):
            assessment = owner.serving_observation_assessment(group["deployment_id"])
        reason = invocation_metering_blocker(
            group,
            {m["member_selector"]["rank"]: m["member_selector"]["pod_uid"] for m in members},
            assessment,
            owner.serving_metering(group["deployment_id"]),
        )
        if reason:
            return dict(result, phase="awaiting-metering", reason=reason)
        engines = {p["metadata"]["uid"]: running_engine_id(p) for p in pods}
        for link in assessment["provenance"]:
            if engines[link["pod_uid"]] != link["container_id"]:
                return dict(result, phase="awaiting-metering", reason="RunningContainerChanged")
        return dict(result, phase="members-ready", observation_pending=False)

    def stop_group_once(self, owner, revision, key):
        check(not self.stop_attempted)
        group = self.group(owner)
        self.stop_attempted = True
        return owner.stop_serving(group["deployment_id"], revision, "OperatorRequestedStop", key)

    def observe_stop_once(self, owner):
        check(self.stop_attempted)
        group = self.group(owner)
        result = dict(
            deployment_id=group["deployment_id"],
            group_id=group["id"],
            group_state=group["state"],
            physical_or_accounting_authority=False,
        )
        meter = owner.serving_metering(group["deployment_id"])
        check(meter["group_id"] == group["id"])
        report = meter["latest_report"]
        if report is not None:
            body = report["body"]
            check(
                body["group_id"] == group["id"]
                and body["context_hash"] == meter["context_hash"]
                and digest(body) == report["body_hash"]
            )
        # The group and ledger are separate reads. A settlement can commit
        # between them. Only publish the final charge from a consistent pair.
        current = self.group(owner)
        check(current["lws_uid"] == group["lws_uid"])
        result.update(
            lws_uid=current["lws_uid"],
            group_state=current["state"],
            usage_report_sha256=report["body_hash"] if report else None,
            settlement_verified=False,
        )
        if current["state"] == "Settled" and meter["release_verified"]:
            hold = meter["hold"]
            check(report is not None and current["lws_uid"] and hold["state"] == "Released")
            result.update(
                settlement_verified=True,
                finalized_microcredits=hold["finalized_microcredits"],
            )
        return result
