"""Two fixed rank Jobs with durable group intent and all-rank release proof."""

import copy
import ipaddress
import urllib.error

from gpu_platform_agent.cpu_jobs import HASH, LABEL, CpuJobs, subset
from gpu_platform_agent.ddp_training import command
from gpu_platform_agent.gpu_jobs import GpuJobs
from gpu_platform_agent.journal import ProtocolError, digest
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesError

RANK = "gpu-platform.dev/rank"


class DdpConfig(CpuConfig):
    def __init__(self, values):
        common = {
            "server",
            "ca_file",
            "ca_sha256",
            "token_file",
            "cluster_uid",
            "namespace",
            "namespace_uid",
        }
        if set(values) - {"hold_seconds", "checkpoint_storage"} != common | {"ranks"}:
            raise ProtocolError("DDP configuration fields mismatch")
        ranks = values["ranks"]
        if not isinstance(ranks, list) or len(ranks) != 2:
            raise ProtocolError("DDP requires exactly two pinned ranks")
        if type(values.get("hold_seconds", 0)) is not int or values.get("hold_seconds", 0) not in {
            0,
            20,
        }:
            raise ProtocolError("DDP hold must be 0 or 20 seconds")
        if values.get("checkpoint_storage"):
            from gpu_platform_agent.checkpoint_jobs import validate_storage

            validate_storage(values["checkpoint_storage"])
        self.rank_configs = []
        for rank in ranks:
            if set(rank) != {"node_name", "node_uid", "architecture", "image"} or rank[
                "architecture"
            ] not in {"amd64", "arm64"}:
                raise ProtocolError("invalid pinned rank")
            self.rank_configs.append(
                CpuConfig(
                    {
                        **{k: values[k] for k in common},
                        **{k: v for k, v in rank.items() if k != "architecture"},
                    }
                )
            )
        for key in ("node_name", "node_uid"):
            if len({r[key] for r in ranks}) != 2:
                raise ProtocolError("ranks must use distinct nodes")
        self.values = values


class DdpRank(GpuJobs):
    cpu_millicores = 2000
    memory_bytes = 4294967296

    def __init__(self, api, config, rank, architecture, hold):
        super().__init__(api, config)
        self.rank, self.architecture, self.hold = rank, architecture, hold

    def preflight(self):
        super().preflight()
        node = self.api.request("GET", "/api/v1/nodes/" + self.config["node_name"])
        if node.get("status", {}).get("nodeInfo", {}).get("architecture") != self.architecture:
            raise ProtocolError("rank node architecture changed")
        if node.get("spec", {}).get("taints"):
            raise ProtocolError("DDP profile does not tolerate node taints")

    def manifest(self, attempt, resources, deadline_seconds, *, reporting=False):
        body = super().manifest(attempt, resources, deadline_seconds)
        body["metadata"]["name"] += f"-r{self.rank}"
        pod = body["spec"]["template"]
        pod["metadata"]["labels"][RANK] = str(self.rank)
        spec = pod["spec"]
        spec["securityContext"]["fsGroup"] = 65532
        spec["volumes"] = [{"name": "tmp", "emptyDir": {"medium": "Memory", "sizeLimit": "128Mi"}}]
        spec["containers"][0]["volumeMounts"] = [{"name": "tmp", "mountPath": "/tmp"}]
        spec["containers"][0]["command"][-1] = command(
            self.rank, f"tcp://gp-{attempt}-rdzv.{self.config['namespace']}.svc:29500", self.hold
        )
        if reporting:
            from gpu_platform_agent.ddp_reporting import reporting_command

            spec["containers"][0]["env"] = [
                {
                    "name": "GPU_PLATFORM_POD_UID",
                    "valueFrom": {"fieldRef": {"apiVersion": "v1", "fieldPath": "metadata.uid"}},
                }
            ]
            spec["containers"][0]["command"][-1] = reporting_command(
                attempt,
                self.rank,
                f"tcp://gp-{attempt}-rdzv.{self.config['namespace']}.svc:29500",
                self.hold,
            )
        del body["metadata"]["annotations"]
        body["metadata"]["annotations"] = {HASH: digest(body)}
        return body

    def valid_pod_spec(self, expected, spec):
        # Permit only these bounded scratch mounts; base validation rejects all other additions.
        if spec.get("volumes") != expected["volumes"] or any(
            c.get("volumeMounts") != expected["containers"][0]["volumeMounts"]
            for c in spec.get("containers", [])
        ):
            return False
        wanted, actual = copy.deepcopy(expected), copy.deepcopy(spec)
        if expected["containers"][0].get("env"):
            if any(
                c.get("env") != expected["containers"][0]["env"] for c in spec.get("containers", [])
            ):
                return False
            for item in (wanted, actual):
                for c in item["containers"]:
                    c.pop("env", None)
        for item in (wanted, actual):
            item.pop("volumes", None)
            for c in item.get("containers", []):
                c.pop("volumeMounts", None)
        return super().valid_pod_spec(wanted, actual)


class DdpJobs(CpuJobs):
    runtime = "kubernetes-ddp-experimental"

    def __init__(self, api, config: DdpConfig):
        self.api, self.config = api, config
        self.ranks = [
            DdpRank(
                api, c, i, config["ranks"][i]["architecture"], config.values.get("hold_seconds", 0)
            )
            for i, c in enumerate(config.rank_configs)
        ]
        self.services = f"/api/v1/namespaces/{config['namespace']}/services"

    def reference(self, state):
        if "ranks" not in state:
            return None
        return {
            "scope": {
                "namespace_uid": self.config["namespace_uid"],
                "ranks": self.config["ranks"],
                "hold_seconds": self.config.values.get("hold_seconds", 0),
                **(
                    {"rendezvous_profile": state["manifest"]["rendezvous_profile"]}
                    if state.get("manifest", {}).get("rendezvous_profile")
                    else {}
                ),
                **(
                    {
                        "checkpoint_storage": self.config["checkpoint_storage"],
                        "checkpoint_execution": state["manifest"]["checkpoint"],
                    }
                    if state.get("manifest", {}).get("checkpoint")
                    else {}
                ),
                **(
                    {"report_profile": state["manifest"]["report_profile"]}
                    if state.get("manifest", {}).get("report_profile")
                    else {}
                ),
            },
            "service_uid": state.get("service_uid"),
            "ranks": [
                {"job_uid": r.get("job_uid"), "pod_uids": r["pod_uids"]} for r in state["ranks"]
            ],
        }

    def preflight(self):
        for rank in self.ranks:
            rank.preflight()

    def manifest(
        self,
        attempt,
        resources,
        deadline_seconds,
        *,
        reporting=False,
        checkpoint=None,
        rendezvous_profile=None,
    ):
        if rendezvous_profile not in {None, "cluster-ip-v1"}:
            raise ProtocolError("unsupported rendezvous profile")
        if rendezvous_profile and (reporting != "pod-log-v2" or not checkpoint):
            raise ProtocolError("ClusterIP rendezvous requires checkpoint reporting")
        report_profile = "pod-log-v1" if reporting is True else reporting
        if report_profile and report_profile not in {"pod-log-v1", "pod-log-v2"}:
            raise ProtocolError("unsupported report profile")
        if report_profile == "pod-log-v2" and not checkpoint:
            raise ProtocolError("v4 requires checkpoint context")
        if checkpoint:
            from gpu_platform_agent.checkpoint_jobs import validate_execution, verify_storage

            if report_profile == "pod-log-v1":
                raise ProtocolError("checkpoint and v2 reporting profiles cannot be mixed")
            validate_execution(checkpoint, self.config)
            verify_storage(self.api, self.config)
        if resources.get("nodes") != 2 or not 1 <= deadline_seconds <= 60:
            raise ProtocolError("DDP requires two ranks and a bounded deadline")
        result = {
            **({"rendezvous_profile": rendezvous_profile} if rendezvous_profile else {}),
            **({"report_profile": report_profile} if reporting else {}),
            "ranks": [
                r.manifest(
                    attempt, {**resources, "nodes": 1}, deadline_seconds, reporting=reporting
                )
                for r in self.ranks
            ],
            "service": {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {
                    "name": "gp-" + attempt + "-rdzv",
                    "namespace": self.config["namespace"],
                    "labels": {LABEL: attempt},
                },
                "spec": {
                    **({"type": "ClusterIP"} if rendezvous_profile else {"clusterIP": "None"}),
                    "publishNotReadyAddresses": True,
                    "selector": {LABEL: attempt, RANK: "0"},
                    "ports": [
                        {"name": "rdzv", "port": 29500, "targetPort": 29500, "protocol": "TCP"}
                    ],
                },
            },
        }

        if checkpoint:
            from gpu_platform_agent.checkpoint_jobs import binding
            from gpu_platform_agent.checkpoint_training import command as checkpoint_command

            if report_profile == "pod-log-v2":
                from gpu_platform_agent.checkpoint_reporting import reporting_command

                checkpoint_command = reporting_command
            result["checkpoint"] = checkpoint
            for rank, job in enumerate(result["ranks"]):
                pod = job["spec"]["template"]["spec"]
                volume: dict = {
                    "name": "checkpoint",
                    "persistentVolumeClaim": {
                        "claimName": self.config["checkpoint_storage"]["ranks"][rank]["claim_name"]
                    },
                }
                mount: dict = {"name": "checkpoint", "mountPath": "/checkpoint"}
                if checkpoint["mode"] == "restore":
                    volume["persistentVolumeClaim"]["readOnly"] = True
                    mount["readOnly"] = True
                pod["volumes"].append(volume)
                pod["containers"][0]["volumeMounts"].append(mount)
                pod["containers"][0]["env"] = [
                    {
                        "name": "GPU_PLATFORM_POD_UID",
                        "valueFrom": {
                            "fieldRef": {"apiVersion": "v1", "fieldPath": "metadata.uid"}
                        },
                    }
                ]
                pod["containers"][0]["command"][-1] = checkpoint_command(
                    {
                        **checkpoint,
                        "attempt": attempt,
                        "rank": rank,
                        "binding_digest": binding(self.config),
                        "rendezvous": f"tcp://gp-{attempt}-rdzv.{self.config['namespace']}.svc:29500",
                    }
                )
                del job["metadata"]["annotations"]
                job["metadata"]["annotations"] = {HASH: digest(job)}
        return result

    @staticmethod
    def valid_service(manifest, obj):
        if not obj or not subset(manifest, obj):
            return False
        if manifest["spec"].get("type") == "ClusterIP":
            try:
                address = ipaddress.ip_address(obj["spec"].get("clusterIP", ""))
                return not (
                    address.is_unspecified
                    or address.is_loopback
                    or address.is_multicast
                    or address.is_link_local
                )
            except ValueError:
                return False
        return True

    def service(self, state, persist):
        manifest = state["manifest"]["service"]
        path = self.services + "/" + manifest["metadata"]["name"]
        obj = self.get(path)
        if obj is None:
            if state.get("service_attempted"):
                raise ProtocolError("rendezvous missing after create intent")
            self.check_create()
            state["service_attempted"] = True
            persist(state)
            try:
                obj = self.api.request("POST", self.services, manifest)
            except KubernetesError as error:
                if error.status != 409:
                    raise
                obj = self.get(path)
        if (
            obj is None
            or (state.get("service_uid") and obj["metadata"]["uid"] != state["service_uid"])
            or not self.valid_service(manifest, obj)
        ):
            raise ProtocolError("rendezvous ownership/spec conflict")
        state["service_uid"] = obj["metadata"]["uid"]
        persist(state)

    @staticmethod
    def aggregate(state, *, verified=False):
        state["allocations"] = [a for r in state["ranks"] for a in r["allocations"]]
        state["pod_uids"] = [uid for r in state["ranks"] for uid in r["pod_uids"]]
        # Partial commits must never publish group release before every rank was checked.
        state["release_verified"] = verified and all(r["release_verified"] for r in state["ranks"])
        if state["release_verified"]:
            state["stop_reason"] = next(
                (r["stop_reason"] for r in state["ranks"] if r["stop_reason"]), None
            )
            state["outcome"] = (
                "Failed"
                if state.get("group_failed")
                else "Succeeded"
                if all(r.get("outcome") == "Succeeded" for r in state["ranks"])
                else None
            )

    def reconcile(self, saved, now, persist=lambda state: None):
        state = copy.deepcopy(saved)
        state["observed_ms"] = max(now, state["observed_ms"])
        state["release_verified"] = False
        if not state.get("create_intent"):
            state["release_verified"] = state["desired"] == "Cancel"
            return state
        if "ranks" not in state:
            # Validate both before any external create; never request partial quota grants.
            self.preflight()
            state["ranks"] = [
                {**copy.deepcopy(state), "manifest": m} for m in state["manifest"]["ranks"]
            ]
            persist(state)
        errors = []
        if (
            not state.get("service_uid")
            and not state.get("service_attempted")
            and (state["desired"] == "Cancel" or self.current_time(now) >= state["start_before_ms"])
        ):
            # No rank can have started without the durable rendezvous identity.
            state["release_verified"] = True
            state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
            persist(state)
            return state
        try:
            self.service(state, persist)
        except (ProtocolError, OSError, urllib.error.URLError, KubernetesError) as error:
            errors.append(error)
            state["group_failed"] = True
        for index, rank in enumerate(self.ranks):
            part = state["ranks"][index]
            part["desired"] = (
                "Cancel" if state["desired"] == "Cancel" or state.get("group_failed") else "Run"
            )
            part["generation"] = state["generation"]

            def save(updated, index=index):
                state["ranks"][index] = updated
                self.aggregate(state)
                persist(state)

            try:
                updated = rank.reconcile(part, now, save)
                if updated.get("outcome") == "Failed" or updated.get("stop_reason"):
                    state["group_failed"] = True
                save(updated)
            except (ProtocolError, OSError, urllib.error.URLError, KubernetesError) as error:
                errors.append(error)
                state["group_failed"] = True
                persist(state)
        # On rank1 failure, rank0 must also receive Stop during this same cycle.
        if state.get("group_failed"):
            for index, rank in enumerate(self.ranks):
                part = state["ranks"][index]
                if part["release_verified"] or part["desired"] == "Cancel":
                    continue
                part["desired"] = "Cancel"
                try:
                    state["ranks"][index] = rank.reconcile(
                        part,
                        now,
                        lambda updated, index=index: self.save_rank(state, index, updated, persist),
                    )
                except (ProtocolError, OSError, urllib.error.URLError, KubernetesError) as error:
                    errors.append(error)
        self.aggregate(state, verified=not errors)
        persist(state)
        if errors:
            raise errors[0]
        return state

    def save_rank(self, state, index, updated, persist):
        state["ranks"][index] = updated
        self.aggregate(state)
        persist(state)

    def cleanup(self, saved):
        if not saved.get("release_verified"):
            raise ProtocolError("DDP cleanup requires all-rank terminal evidence")
        for rank, part in zip(self.ranks, saved.get("ranks", []), strict=True):
            if part.get("job_uid"):
                rank.cleanup(part)
        if saved.get("service_uid"):
            path = self.services + "/" + saved["manifest"]["service"]["metadata"]["name"]
            current = self.get(path)
            if current is None:
                return
            if current["metadata"]["uid"] != saved["service_uid"]:
                raise ProtocolError("refuse cleanup of replacement rendezvous")
            self.api.request(
                "DELETE",
                path,
                {
                    "apiVersion": "v1",
                    "kind": "DeleteOptions",
                    "preconditions": {"uid": saved["service_uid"]},
                },
            )
