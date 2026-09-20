"""User torchrun kernel: stage all ranks, then activate; ambiguous effects never refund.

Public dispatch requires an immutable dedicated training route and atomic admission.
"""

import copy
from datetime import UTC, datetime
from uuid import UUID

from gpu_platform_contracts.planning import DraftError, plan_workload
from gpu_platform_contracts.training_references import UserTrainingReferences
from gpu_platform_contracts.training_routes import TrainingAgentRoute
from gpu_platform_contracts.user_training import RUNTIME, require_training_execution
from pydantic import ValidationError

from gpu_platform_agent.cpu_jobs import HASH, CpuJobs, subset
from gpu_platform_agent.ddp_jobs import DdpJobs
from gpu_platform_agent.journal import ProtocolError, digest
from gpu_platform_agent.quantities import same_resources
from gpu_platform_agent.user_training_config import UserTrainingConfig
from gpu_platform_agent.user_training_rank import TrainingRank
from gpu_platform_agent.user_workloads import compile_workload, policy_digest
from gpu_platform_agent.volcano_jobs import ERRORS
from gpu_platform_agent.workload_dependencies import check_dependencies


class UserTrainingJobs(CpuJobs):
    runtime = RUNTIME
    supports_suspended = True

    @staticmethod
    def note_stop(state, *, rank=None):
        # Persist the first observed cause before stopping peers. Their resulting
        # native DeadlineExceeded must not turn a real rank failure into a timeout.
        cause = (rank.get("stop_reason") or rank.get("outcome")) if rank else "Failed"
        if cause in {"Failed", "TimedOut", "StartWindowExpired"}:
            state.setdefault("training_stop_cause", cause)

    @staticmethod
    def aggregate(state, *, verified=False):
        state["outcome"] = None
        DdpJobs.aggregate(state, verified=verified)
        cause = state.get("training_stop_cause")
        if not state["release_verified"]:
            return
        if cause in {"TimedOut", "StartWindowExpired"}:
            # Require the central Stop generation/fence rather than publishing
            # a natural Failed outcome that bypasses timeout classification.
            state["stop_reason"], state["outcome"] = cause, None
        elif cause == "Failed":
            state["stop_reason"], state["outcome"] = None, "Failed"
        if state["desired"] == "Cancel":
            state["outcome"] = None

    def save_rank(self, state, index, updated, persist):
        state["ranks"][index] = updated
        self.aggregate(state)
        persist(state)

    def preflight(self):
        for rank in self.ranks:
            rank.preflight()

    def __init__(self, api, config: UserTrainingConfig):
        self.api, self.config = api, config
        self.ranks = [TrainingRank(self, cfg) for cfg in config.rank_configs]
        ns = config["namespace"]
        self.paths = {
            "network": f"/apis/networking.k8s.io/v1/namespaces/{ns}/networkpolicies",
            "podgroup": f"/apis/scheduling.volcano.sh/v1beta1/namespaces/{ns}/podgroups",
            "service": f"/api/v1/namespaces/{ns}/services",
        }
        self.services = self.paths["service"]
        self.current = None
        self.activating = False

    def prepare_user(self, attempt, grant, now, deadline):
        try:
            context, cfg = grant["user_workload"], self.config
            spec = require_training_execution(context["spec"])
            route = TrainingAgentRoute.model_validate(context["route"])
            if (
                not route.accepts(spec, datetime.fromtimestamp(now / 1000, UTC))
                or route.configuration_sha256 != digest(cfg.values)
                or str(route.scope_id) != cfg["scope_id"]
                or str(route.namespace_uid) != cfg["namespace_uid"]
                or route.queue.model_dump(mode="json") != cfg["queue"]
                or [n.model_dump(mode="json") for n in route.nodes] != cfg["ranks"]
                or route.gpu_class != cfg["gpu_class"]
                or route.report_profile != cfg.values.get("report_profile")
                or route.checkpoint_profile != cfg.values.get("checkpoint_profile")
                or route.gpu_resource != cfg["gpu_resource"]
                or route.valid_until < datetime.fromisoformat(grant["start_before"])
            ):
                raise ProtocolError("registered user training route/configuration mismatch")
            if (
                context.get("configuration_sha256") != digest(cfg.values)
                or str(spec.project_id) != cfg["project_id"]
                or str(spec.resources.pool_id) != cfg["pool_id"]
                or spec.resources.model_dump(mode="json") != grant["resources"]
                or spec.resources.gpu_class != cfg["gpu_class"]
            ):
                raise ProtocolError("user training authorization/configuration mismatch")
            if context.get("checkpoint_restore") and context["checkpoint_restore"].get(
                "configuration_sha256"
            ) != digest(cfg.values):
                raise ProtocolError("checkpoint restore configuration mismatch")
            issued = datetime.fromtimestamp(now / 1000, UTC)
            binding = {
                "contract": "user-workload-binding-v1",
                **(
                    {"report_profile": route.report_profile}
                    if spec.reporting.mode == "sdk-v1"
                    else {}
                ),
                **(
                    {"checkpoint_profile": route.checkpoint_profile}
                    if spec.checkpoint.mode == "sdk-v1"
                    else {}
                ),
                **(
                    {"checkpoint_restore": context["checkpoint_restore"]}
                    if context.get("checkpoint_restore")
                    else {}
                ),
                "revision_sha256": plan_workload(spec)["revision_sha256"],
                "policy_sha256": policy_digest(context["policy"]),
                "attempt_id": attempt,
                "cluster_uid": cfg["cluster_uid"],
                "namespace": {"name": cfg["namespace"], "uid": cfg["namespace_uid"]},
                "scope_id": cfg["scope_id"],
                "service_account": cfg["service_account"],
                "nodes": cfg["ranks"],
                "queue": cfg["queue"],
                "network": cfg["network"],
                **UserTrainingReferences.model_validate(cfg.values.get("references", {})).resolve(
                    spec
                ),
                "gpu_class": cfg["gpu_class"],
                "gpu_resource": cfg["gpu_resource"],
                "issued_at": issued,
                "expires_at": min(
                    datetime.fromisoformat(grant["start_before"]),
                    datetime.fromtimestamp(deadline / 1000, UTC),
                ),
                "deadline": datetime.fromtimestamp(deadline / 1000, UTC),
            }
            compiled = compile_workload(spec, context["policy"], binding, now=issued)
            objects = compiled.body["objects"]
            jobs = [o for o in objects if o["kind"] == "Job"]
            for job in jobs:
                container = job["spec"]["template"]["spec"]["containers"][0]
                container["imagePullPolicy"] = cfg.values.get("image_pull_policy", "IfNotPresent")
                if not spec.resources.gpu_per_node:
                    container["env"].extend(
                        [
                            {"name": "NVIDIA_VISIBLE_DEVICES", "value": "void"},
                            {"name": "NVIDIA_DRIVER_CAPABILITIES", "value": ""},
                        ]
                    )
                self.seal(job)
            return {
                "manifest": {
                    "ranks": jobs,
                    "service": next(o for o in objects if o["kind"] == "Service"),
                    "podgroup": next(o for o in objects if o["kind"] == "PodGroup"),
                },
                "network_policy": next(o for o in objects if o["kind"] == "NetworkPolicy"),
                "binding": compiled.body["binding"],
                "compiled_sha256": compiled.sha256,
                "user_spec": spec.model_dump(mode="json"),
            }
        except (DraftError, ValidationError, KeyError, TypeError, ValueError):
            raise ProtocolError("user training authorization compilation rejected") from None

    @staticmethod
    def seal(obj):
        obj["metadata"].setdefault("annotations", {}).pop(HASH, None)
        obj["metadata"]["annotations"][HASH] = digest(obj)

    def reference(self, state):
        ranks = state.get("ranks")
        if ranks is None:
            if not state.get("release_verified") or "binding" not in state:
                return None
            # Jobs can only be created after bind_group persists both rank states.
            # Publish explicit two-rank nonexecution even when preflight failed
            # before any shared object or Job creation intent existed.
            ranks = [{"pod_uids": [], "release_verified": True} for _ in range(2)]
        return {
            **(
                {
                    "checkpoint_storage": [
                        r
                        for r in state["binding"]["storage"]
                        if r["storage_id"] == state["user_spec"]["checkpoint"]["storage_id"]
                    ]
                }
                if state["binding"].get("checkpoint_profile")
                else {}
            ),
            "contract": "user-training-group-v1",
            "attempt_id": state["binding"]["attempt_id"],
            "revision_sha256": state["binding"]["revision_sha256"],
            "policy_sha256": state["binding"]["policy_sha256"],
            "namespace_uid": self.config["namespace_uid"],
            "configuration_sha256": digest(self.config.values),
            "compiled_sha256": state["compiled_sha256"],
            "podgroup_uid": state.get("podgroup_uid"),
            "service_uid": state.get("service_uid"),
            "network_uid": state.get("network_uid"),
            "ranks": [
                {
                    "job_uid": r.get("job_uid"),
                    "pod_uids": r["pod_uids"],
                    "release_verified": bool(r.get("release_verified")),
                    "never_started": bool(
                        r.get("release_verified")
                        and not r.get("activation_attempted")
                        and not r["pod_uids"]
                    ),
                    "nonexecution_pod_uids": sorted(r.get("nonexecution_proofs", {})),
                }
                for r in ranks
            ],
        }

    def dependencies(self, state):
        cfg = self.config
        paths = [
            ("v1", "Namespace", "/api/v1/namespaces/kube-system"),
            ("v1", "Namespace", "/api/v1/namespaces/" + cfg["namespace"]),
            (
                "v1",
                "ServiceAccount",
                f"/api/v1/namespaces/{cfg['namespace']}/serviceaccounts/{cfg['service_account']['name']}",
            ),
            (
                "scheduling.volcano.sh/v1beta1",
                "Queue",
                "/apis/scheduling.volcano.sh/v1beta1/queues/" + cfg["queue"]["name"],
            ),
            *[("v1", "Node", "/api/v1/nodes/" + r["name"]) for r in cfg["ranks"]],
        ]
        for ref in state["binding"]["storage"]:
            paths.extend(
                [
                    (
                        "v1",
                        "PersistentVolumeClaim",
                        f"/api/v1/namespaces/{cfg['namespace']}/persistentvolumeclaims/{ref['claim']['name']}",
                    ),
                    (
                        "v1",
                        "PersistentVolume",
                        "/api/v1/persistentvolumes/" + ref["volume"]["name"],
                    ),
                ]
            )
        for ref in state["binding"]["secrets"]:
            paths.append(
                (
                    "v1",
                    "Secret",
                    f"/api/v1/namespaces/{cfg['namespace']}/secrets/{ref['object']['name']}",
                )
            )
        objects = [
            {"apiVersion": api, "kind": kind, **self.api.request("GET", path)}
            for api, kind, path in dict.fromkeys(paths)
        ]
        try:
            check_dependencies(state["user_spec"], state["binding"], objects)
            gpu = state["user_spec"]["resources"]["gpu_per_node"]
            if gpu and any(
                int(o.get("status", {}).get("allocatable", {}).get(cfg["gpu_resource"], "0")) < gpu
                for o in objects
                if o["kind"] == "Node"
            ):
                raise ValueError()
        except (DraftError, ValidationError, KeyError, TypeError, ValueError):
            raise ProtocolError("live training dependencies rejected") from None

    def creation_guard(self):
        state = self.current
        if state is None or state["desired"] != "Run" or state.get("group_failed"):
            raise ProtocolError("training creation gate closed")
        self.dependencies(state)
        if self.current_time(state["observed_ms"]) >= min(
            state["start_before_ms"], state["deadline_ms"]
        ):
            raise ProtocolError("training creation window expired")

    @staticmethod
    def object_manifest(state, key):
        return state["network_policy"] if key == "network" else state["manifest"][key]

    @staticmethod
    def valid_object(expected, obj, uid=None):
        if not obj:
            return False
        meta = obj.get("metadata", {})
        try:
            UUID(meta["uid"])
        except (KeyError, ValueError, TypeError):
            return False
        if (
            uid not in (None, meta["uid"])
            or obj.get("kind", expected["kind"]) != expected["kind"]
            or obj.get("apiVersion", expected["apiVersion"]) != expected["apiVersion"]
            or meta.get("deletionTimestamp")
            or meta.get("ownerReferences", []) != expected["metadata"].get("ownerReferences", [])
            or not subset(expected["metadata"], meta)
        ):
            return False
        actual, wanted = copy.deepcopy(obj.get("spec", {})), expected["spec"]
        if expected["kind"] == "PodGroup":
            if not same_resources(wanted["minResources"], actual.get("minResources")):
                return False
            actual["minResources"] = wanted["minResources"]
        if expected["kind"] == "Service":
            if wanted.get("type") == "ClusterIP" and not DdpJobs.valid_service(expected, obj):
                return False
            return (
                subset(wanted, actual)
                and actual.get("type", "ClusterIP") == "ClusterIP"
                and actual.get("selector") == wanted["selector"]
                and actual.get("ports") == wanted["ports"]
                and not any(
                    actual.get(k) for k in ("externalIPs", "externalName", "loadBalancerIP")
                )
            )
        return actual == wanted

    @staticmethod
    def valid_service(manifest, obj):
        return UserTrainingJobs.valid_object(manifest, obj)

    def ensure_object(self, state, key, persist):
        expected = self.object_manifest(state, key)
        path = self.paths[key] + "/" + expected["metadata"]["name"]
        obj = self.get(path)
        if obj is None:
            if state.get(key + "_attempted"):
                raise ProtocolError(key + " missing after creation attempt")
            self.check_create()
            state[key + "_attempted"] = True
            persist(state)
            # Even a rejected/ambiguous POST is recovered by GET, never re-created.
            from gpu_platform_agent.kubernetes_http import KubernetesError

            try:
                obj = self.api.request("POST", self.paths[key], expected)
            except KubernetesError as error:
                if error.status != 409:
                    raise
                obj = self.get(path)
        elif not state.get(key + "_attempted"):
            raise ProtocolError(key + " exists without creation intent")
        if not self.valid_object(expected, obj, state.get(key + "_uid")):
            raise ProtocolError(key + " identity/spec conflict")
        if key == "service" and expected["spec"].get("type") == "ClusterIP":
            address = obj["spec"]["clusterIP"]
            if state.get("service_cluster_ip", address) != address:
                raise ProtocolError("rendezvous ClusterIP changed")
            state["service_cluster_ip"] = address
        state[key + "_uid"] = obj["metadata"]["uid"]
        persist(state)

    def validate_controls(self, state):
        for key in self.paths:
            expected = self.object_manifest(state, key)
            obj = self.get(self.paths[key] + "/" + expected["metadata"]["name"])
            if not state.get(key + "_uid") or not self.valid_object(
                expected, obj, state[key + "_uid"]
            ):
                raise ProtocolError(key + " identity/spec conflict")
            if key == "service" and state.get("service_cluster_ip") != (
                obj["spec"].get("clusterIP")
                if expected["spec"].get("type") == "ClusterIP"
                else None
            ):
                raise ProtocolError("rendezvous ClusterIP changed")

    def bind_group(self, state, persist):
        group = state["manifest"]["podgroup"]
        owner = [
            {
                "apiVersion": group["apiVersion"],
                "kind": "PodGroup",
                "name": group["metadata"]["name"],
                "uid": state["podgroup_uid"],
                "controller": False,
                "blockOwnerDeletion": True,
            }
        ]
        for obj in [state["manifest"]["service"], *state["manifest"]["ranks"]]:
            old = obj["metadata"].get("ownerReferences")
            if old is not None and old != owner:
                raise ProtocolError("saved PodGroup owner changed")
            obj["metadata"]["ownerReferences"] = owner
            self.seal(obj)
        if "ranks" not in state:
            state["ranks"] = [
                {**copy.deepcopy(state), "manifest": copy.deepcopy(job)}
                for job in state["manifest"]["ranks"]
            ]
        persist(state)

    def reconcile(self, saved, now, persist=lambda state: None):
        state = copy.deepcopy(saved)
        self.current, self.activating = state, False
        state["release_verified"] = False
        state["observed_ms"] = max(now, state["observed_ms"])
        if not state.get("create_intent"):
            state["release_verified"] = state["desired"] == "Cancel"
            return state
        stopped = (
            state["desired"] == "Cancel"
            or state.get("group_failed")
            or self.current_time(now) >= state["deadline_ms"]
            or (
                self.current_time(now) >= state["start_before_ms"]
                and not all(r.get("activation_observed") for r in state.get("ranks", [{}]))
            )
        )
        if (
            "ranks" not in state
            and stopped
            and not any(state.get(k + "_attempted") for k in self.paths)
        ):
            state["release_verified"] = True
            if state.get("group_failed"):
                state["outcome"] = "Failed"
            else:
                state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
            return state
        errors = []
        try:
            if not stopped:
                self.preflight()
                self.dependencies(state)
            for key in self.paths:
                if stopped and not state.get(key + "_attempted"):
                    continue
                self.ensure_object(state, key, persist)
                if key == "podgroup":
                    self.bind_group(state, persist)
        except ERRORS as error:
            errors.append(error)
            self.note_stop(state)
            state["group_failed"] = True
            persist(state)
        if "ranks" not in state:
            # No rank intent exists, but an unresolved shared create still needs recovery.
            if errors:
                raise errors[0]
            state["release_verified"] = True
            if state.get("group_failed"):
                state["outcome"] = "Failed"
            else:
                state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
            return state

        def sweep():
            for index, rank in enumerate(self.ranks):
                part = state["ranks"][index]
                part["desired"] = "Cancel" if stopped or state.get("group_failed") else "Run"
                part["generation"] = state["generation"]
                try:
                    updated = rank.reconcile(
                        part,
                        now,
                        lambda value, index=index: self.save_rank(state, index, value, persist),
                    )
                    self.save_rank(state, index, updated, persist)
                    if updated.get("outcome") == "Failed" or updated.get("stop_reason"):
                        self.note_stop(state, rank=updated)
                        state["group_failed"] = True
                        persist(state)
                except ERRORS as error:
                    errors.append(error)
                    self.note_stop(state)
                    state["group_failed"] = True
                    persist(state)

        # First pass creates both suspended Jobs. Restarted active ranks are observed too.
        sweep()
        if not stopped and not state.get("group_failed") and not errors:
            state["all_ranks_staged"] = True
            persist(state)
            self.activating = True
            sweep()
        if state.get("group_failed"):
            # A later-rank failure stops earlier ranks during this same reconciliation.
            self.activating = False
            for index, rank in enumerate(self.ranks):
                part = state["ranks"][index]
                if part["desired"] == "Cancel":
                    continue
                part["desired"] = "Cancel"
                try:
                    updated = rank.reconcile(
                        part,
                        now,
                        lambda value, index=index: self.save_rank(state, index, value, persist),
                    )
                    self.save_rank(state, index, updated, persist)
                except ERRORS as error:
                    errors.append(error)
        self.aggregate(state, verified=not errors)
        persist(state)
        if errors:
            raise errors[0]
        return state

    def extend_inventory(self, states, report):
        from gpu_platform_agent.inventory import list_objects

        for key in ("network", "podgroup"):
            objects = list_objects(self.api, self.paths[key])
            expected = {
                self.object_manifest(s, key)["metadata"]["name"]: s
                for s in states
                if s.get(key + "_attempted")
            }
            seen = set()
            for obj in objects:
                meta = obj["metadata"]
                seen.add(meta["name"])
                state = expected.get(meta["name"])
                reason = None
                if state is None:
                    reason = "UnjournaledObject"
                elif state.get(key + "_uid") not in (None, meta["uid"]):
                    reason = "UIDConflict"
                elif not self.valid_object(
                    self.object_manifest(state, key), obj, state.get(key + "_uid")
                ):
                    reason = "SpecConflict"
                if reason:
                    report["issues"].append(
                        {
                            "kind": "NetworkPolicy" if key == "network" else "PodGroup",
                            "name": meta["name"],
                            "uid": meta["uid"],
                            "reason": reason,
                        }
                    )
            for name, state in expected.items():
                if name not in seen and not state.get("release_verified"):
                    report["issues"].append(
                        {
                            "kind": "NetworkPolicy" if key == "network" else "PodGroup",
                            "name": name,
                            "uid": state.get(key + "_uid"),
                            "reason": "MissingEvidence",
                        }
                    )
            report["counts"]["networkpolicies" if key == "network" else "podgroups"] = len(objects)
            report["objects_digest"] = digest(
                [
                    report["objects_digest"],
                    [(o["metadata"]["uid"], o["metadata"].get("resourceVersion")) for o in objects],
                ]
            )
        report["issues"].sort(
            key=lambda i: (i["kind"], i["name"] or "", i["uid"] or "", i["reason"])
        )

    def cleanup(self, saved):
        if not saved.get("release_verified"):
            raise ProtocolError("training cleanup requires all-rank evidence")
        parts = saved.get("ranks", [])
        if parts and len(parts) != len(self.ranks):
            raise ProtocolError("incomplete rank evidence")
        for rank, part in zip(self.ranks, parts, strict=False):
            rank.cleanup(part)
        for rank, part in zip(self.ranks, parts, strict=False):
            if rank.get(rank.jobs + "/" + part["manifest"]["metadata"]["name"]) is not None or any(
                o.get("uid") == part.get("job_uid")
                for p in rank.list_pods()
                for o in p["metadata"].get("ownerReferences", [])
            ):
                raise ProtocolError("rank cleanup pending; retain group and network")
        for key in ("service", "podgroup", "network"):
            if not saved.get(key + "_attempted"):
                continue
            expected = self.object_manifest(saved, key)
            path = self.paths[key] + "/" + expected["metadata"]["name"]
            obj = self.get(path)
            if obj is None:
                continue
            current = copy.deepcopy(obj)
            current["metadata"].pop("deletionTimestamp", None)
            if not saved.get(key + "_uid") or not self.valid_object(
                expected, current, saved[key + "_uid"]
            ):
                raise ProtocolError("refuse cleanup of replaced or unbound " + key)
            self.api.request(
                "DELETE",
                path,
                {
                    "apiVersion": "v1",
                    "kind": "DeleteOptions",
                    "preconditions": {"uid": saved[key + "_uid"]},
                    "propagationPolicy": "Foreground",
                },
            )
            if self.get(path) is not None:
                raise ProtocolError(key + " cleanup pending")
