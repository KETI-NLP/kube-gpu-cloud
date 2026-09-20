"""Durable suspended-to-active execution of the bounded user CPU capability."""

import copy
import math
from datetime import UTC, datetime
from uuid import UUID

from gpu_platform_contracts.planning import DraftError, plan_workload
from gpu_platform_contracts.user_cpu import RUNTIME, UserCpuReferences, require_cpu_execution
from gpu_platform_contracts.workload_bindings import NetworkBinding, ObjectRef
from pydantic import ValidationError

from gpu_platform_agent.cpu_jobs import HASH, CpuJobs, subset
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesError
from gpu_platform_agent.user_workloads import SCOPE, compile_workload, policy_digest
from gpu_platform_agent.workload_dependencies import check_dependencies


class UserCpuConfig(CpuConfig):
    def __init__(self, values):
        extra = {
            "project_id",
            "pool_id",
            "scope_id",
            "architecture",
            "service_account",
            "agent_service_account_uid",
            "network",
        }
        base = {
            k: v for k, v in values.items() if k not in extra | {"image_pull_policy", "references"}
        }
        # The image is resolved from the immutable user revision, never this placeholder.
        if "image" in base or "gpu_smoke_hold_seconds" in base or not extra <= values.keys():
            raise ProtocolError("user CPU configuration fields mismatch")
        base["image"] = "invalid.example/unused@sha256:" + "0" * 64
        super().__init__(base)
        try:
            for key in ("project_id", "pool_id", "scope_id", "agent_service_account_uid"):
                UUID(values[key])
            ObjectRef.model_validate(values["service_account"])
            NetworkBinding.model_validate(values["network"])
            UserCpuReferences.model_validate(values.get("references", {}))
            if values["architecture"] not in {"amd64", "arm64"}:
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            raise ProtocolError("invalid user CPU binding configuration") from None
        if values.get("image_pull_policy", "IfNotPresent") not in {"Never", "IfNotPresent"}:
            raise ProtocolError("unsupported image pull policy")
        self.values = copy.deepcopy(values)


class UserCpuJobs(CpuJobs):
    runtime = RUNTIME
    container_name = "workload"
    supports_suspended = True

    def activation_allowed(self, state):
        """Group adapters may stage every suspended rank before allowing activation."""
        return True

    def prepare_user(self, attempt, grant, now, deadline):
        try:
            spec = require_cpu_execution(grant["user_workload"]["spec"])
            policy = grant["user_workload"]["policy"]
            cfg = self.config
            if grant["user_workload"].get("route"):
                from gpu_platform_contracts.agent_routes import AgentRoute

                from gpu_platform_agent.journal import digest

                route = AgentRoute.model_validate(grant["user_workload"]["route"])
                if (
                    not route.accepts(spec, datetime.fromtimestamp(now / 1000, UTC))
                    or route.configuration_sha256 != digest(cfg.values)
                    or str(route.scope_id) != cfg["scope_id"]
                    or str(route.namespace_uid) != cfg["namespace_uid"]
                    or route.architecture != cfg["architecture"]
                    or route.valid_until < datetime.fromisoformat(grant["start_before"])
                ):
                    raise ProtocolError("registered user CPU route/configuration mismatch")
            if (
                str(spec.project_id) != cfg["project_id"]
                or str(spec.resources.pool_id) != cfg["pool_id"]
                or spec.resources.model_dump(mode="json") != grant["resources"]
            ):
                raise ProtocolError("user workload resource/project binding mismatch")
            binding = {
                "contract": "user-workload-binding-v1",
                "revision_sha256": plan_workload(spec)["revision_sha256"],
                "policy_sha256": policy_digest(policy),
                "attempt_id": attempt,
                "cluster_uid": cfg["cluster_uid"],
                "namespace": {"name": cfg["namespace"], "uid": cfg["namespace_uid"]},
                "scope_id": cfg["scope_id"],
                "service_account": cfg["service_account"],
                "nodes": [
                    {
                        "name": cfg["node_name"],
                        "uid": cfg["node_uid"],
                        "architecture": cfg["architecture"],
                        "rank": 0,
                    }
                ],
                "network": cfg["network"],
                **UserCpuReferences.model_validate(cfg.values.get("references", {})).resolve(spec),
                "issued_at": datetime.fromtimestamp(now / 1000, UTC),
                "expires_at": min(
                    datetime.fromisoformat(grant["start_before"]),
                    datetime.fromtimestamp(deadline / 1000, UTC),
                ),
                "deadline": datetime.fromtimestamp(deadline / 1000, UTC),
            }
            compiled = compile_workload(spec, policy, binding, now=binding["issued_at"])
            objects = compiled.body["objects"]
            # CUDA images must not activate the NVIDIA runtime's image-level default.
            from gpu_platform_agent.journal import digest

            for obj in objects:
                if obj["kind"] == "Job":
                    obj["spec"]["template"]["spec"]["containers"][0]["imagePullPolicy"] = (
                        cfg.values.get("image_pull_policy", "IfNotPresent")
                    )
                    obj["spec"]["template"]["spec"]["containers"][0]["env"].extend(
                        [
                            {"name": "NVIDIA_VISIBLE_DEVICES", "value": "void"},
                            {"name": "NVIDIA_DRIVER_CAPABILITIES", "value": ""},
                        ]
                    )
                    del obj["metadata"]["annotations"][HASH]
                    obj["metadata"]["annotations"][HASH] = digest(obj)
            return {
                "manifest": next(o for o in objects if o["kind"] == "Job"),
                "network_policy": next(o for o in objects if o["kind"] == "NetworkPolicy"),
                "user_spec": spec.model_dump(mode="json"),
                "binding": compiled.body["binding"],
                "compiled_sha256": compiled.sha256,
            }
        except (DraftError, ValidationError, KeyError, TypeError, ValueError):
            raise ProtocolError("user CPU authorization compilation rejected") from None

    def preflight(self):
        super().preflight()
        cfg = self.config
        who = self.api.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
        )
        if who["status"]["userInfo"].get("uid") != cfg["agent_service_account_uid"]:
            raise ProtocolError("agent service account UID mismatch")
        ns = self.api.request("GET", "/api/v1/namespaces/" + cfg["namespace"])
        if ns["metadata"].get("annotations", {}).get(SCOPE) != cfg["scope_id"]:
            raise ProtocolError("namespace scope mismatch")

    def dependencies(self, state):
        cfg = self.config
        paths = [
            ("Namespace", "/api/v1/namespaces/kube-system"),
            ("Namespace", "/api/v1/namespaces/" + cfg["namespace"]),
            ("Node", "/api/v1/nodes/" + cfg["node_name"]),
            (
                "ServiceAccount",
                f"/api/v1/namespaces/{cfg['namespace']}/serviceaccounts/{cfg['service_account']['name']}",
            ),
        ]
        for ref in state["binding"]["storage"]:
            paths.extend(
                [
                    (
                        "PersistentVolumeClaim",
                        f"/api/v1/namespaces/{cfg['namespace']}/persistentvolumeclaims/{ref['claim']['name']}",
                    ),
                    ("PersistentVolume", "/api/v1/persistentvolumes/" + ref["volume"]["name"]),
                ]
            )
        for ref in state["binding"]["secrets"]:
            paths.append(
                ("Secret", f"/api/v1/namespaces/{cfg['namespace']}/secrets/{ref['object']['name']}")
            )
        objects = [
            {"apiVersion": "v1", "kind": kind, **self.api.request("GET", path)}
            for kind, path in paths
        ]
        try:
            check_dependencies(state["user_spec"], state["binding"], objects)
        except (DraftError, ValidationError, KeyError, TypeError, ValueError):
            raise ProtocolError("live user workload dependencies rejected") from None

    def ensure_network(self, state, persist):
        expected = state["network_policy"]
        collection = (
            f"/apis/networking.k8s.io/v1/namespaces/{self.config['namespace']}/networkpolicies"
        )
        obj = self.get(collection + "/" + expected["metadata"]["name"])
        if obj is None:
            if state.get("network_attempted"):
                raise ProtocolError("NetworkPolicy missing after creation attempt")
            self.check_create()
            state["network_attempted"] = True
            persist(state)
            try:
                obj = self.api.request("POST", collection, expected)
            except KubernetesError as error:
                if error.status != 409:
                    raise
                obj = self.get(collection + "/" + expected["metadata"]["name"])
        if (
            not obj
            or obj["metadata"].get("deletionTimestamp")
            or state.get("network_uid") not in (None, obj["metadata"]["uid"])
            or obj["metadata"].get("annotations", {}).get(HASH)
            != expected["metadata"]["annotations"][HASH]
            or obj.get("spec") != expected["spec"]
        ):
            raise ProtocolError("NetworkPolicy ownership/spec conflict")
        state["network_uid"] = obj["metadata"]["uid"]
        persist(state)

    def reconcile(self, saved, now, persist=lambda state: None):
        state = copy.deepcopy(saved)
        state["observed_ms"] = max(now, state["observed_ms"])
        if not state.get("create_intent"):
            return super().reconcile(state, now, persist)
        self.preflight()
        now = self.current_time(now)
        if not state.get("create_attempted") and (
            state["desired"] == "Cancel"
            or now >= min(state["deadline_ms"], state["start_before_ms"])
        ):
            state["release_verified"] = True
            state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
            return state
        manifest = state["manifest"]
        path = self.jobs + "/" + manifest["metadata"]["name"]
        job = self.get(path)
        if job is None:
            if state.get("create_attempted"):
                raise ProtocolError("Job absent after creation attempt")
            self.dependencies(state)
            self.ensure_network(state, persist)
            if self.current_time(now) >= min(state["deadline_ms"], state["start_before_ms"]):
                state["release_verified"] = True
                state["stop_reason"] = "StartWindowExpired"
                return state
            self.check_create()
            state["create_attempted"] = True
            persist(state)
            try:
                job = self.api.request("POST", self.jobs, manifest)
            except KubernetesError as error:
                if error.status != 409:
                    raise
                job = self.get(path)
        if (
            not job
            or state.get("job_uid") not in (None, job["metadata"]["uid"])
            or job["metadata"].get("deletionTimestamp")
            or job["metadata"].get("annotations", {}).get(HASH)
            != manifest["metadata"]["annotations"][HASH]
            or not subset(manifest["spec"]["template"], job["spec"]["template"])
            or not self.valid_pod_spec(
                manifest["spec"]["template"]["spec"], job["spec"]["template"]["spec"]
            )
            or any(
                job["spec"].get(k) != manifest["spec"][k]
                for k in ("parallelism", "completions", "backoffLimit", "podReplacementPolicy")
            )
            or job["spec"].get("managedBy", "kubernetes.io/job-controller")
            != "kubernetes.io/job-controller"
        ):
            raise ProtocolError("user Job ownership/spec conflict")
        state["job_uid"] = job["metadata"]["uid"]
        persist(state)
        if job["spec"].get("suspend") is True:
            if state.get("activation_attempted"):
                # A late patch could still activate: never refund or refresh the deadline.
                raise ProtocolError("activation result unresolved")
            if job.get("status", {}).get("startTime") or any(
                o.get("uid") == state["job_uid"]
                for p in self.list_pods()
                for o in p["metadata"].get("ownerReferences", [])
            ):
                raise ProtocolError("suspended Job has execution evidence")
            now = self.current_time(now)
            if state["desired"] == "Cancel" or now >= min(
                state["deadline_ms"], state["start_before_ms"]
            ):
                state["release_verified"] = True
                state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
                return state
            if not self.activation_allowed(state):
                state["release_verified"] = False
                return state
            self.dependencies(state)
            self.ensure_network(state, persist)
            self.check_create()
            now = self.current_time(now)
            if now >= min(state["deadline_ms"], state["start_before_ms"]):
                state["release_verified"] = True
                state["stop_reason"] = "StartWindowExpired"
                return state
            seconds = math.floor((state["deadline_ms"] - now) / 1000)
            if seconds < 1:
                state["release_verified"] = True
                state["stop_reason"] = "StartWindowExpired"
                return state
            state["activation_attempted"] = True
            previous_seconds = manifest["spec"]["activeDeadlineSeconds"]
            manifest["spec"]["activeDeadlineSeconds"] = seconds
            persist(state)
            try:
                self.api.request(
                    "PATCH",
                    path,
                    [
                        {"op": "test", "path": "/metadata/uid", "value": state["job_uid"]},
                        {
                            "op": "test",
                            "path": "/metadata/resourceVersion",
                            "value": job["metadata"]["resourceVersion"],
                        },
                        {"op": "test", "path": "/spec/suspend", "value": True},
                        {"op": "replace", "path": "/spec/activeDeadlineSeconds", "value": seconds},
                        {"op": "replace", "path": "/spec/suspend", "value": False},
                    ],
                    patch=True,
                )
            except KubernetesError as error:
                if error.status in {409, 422}:
                    # Authoritative rejection of this atomic JSON patch means no activation.
                    # Transport/5xx ambiguity must retain the durable attempted marker.
                    state["activation_attempted"] = False
                    state["activation_rejections"] = state.get("activation_rejections", 0) + 1
                    manifest["spec"]["activeDeadlineSeconds"] = previous_seconds
                    persist(state)
                raise
        elif not state.get("activation_attempted"):
            raise ProtocolError("Job active without journaled authorization")
        if not state.get("activation_observed"):
            state["activation_observed"] = True
            if self.current_time(now) >= state["start_before_ms"]:
                state["late_create"] = True
                state["stop_reason"] = state["stop_reason"] or "StartWindowExpired"
            persist(state)
        resources = state["user_spec"]["resources"]
        self.cpu_millicores = resources["cpu_millicores_per_node"]
        self.memory_bytes = resources["memory_bytes_per_node"]
        return super().reconcile(state, self.current_time(now), persist)

    def valid_pod_spec(self, expected, spec):
        if not subset(expected, spec) or spec.get("nodeName") not in (
            None,
            self.config["node_name"],
        ):
            return False
        if any(
            spec.get(k)
            for k in (
                "initContainers",
                "ephemeralContainers",
                "hostNetwork",
                "hostPID",
                "hostIPC",
                "imagePullSecrets",
            )
        ):
            return False
        volumes = copy.deepcopy(spec.get("volumes"))
        try:
            from gpu_platform_agent.quantities import quantity

            if quantity(volumes[0]["emptyDir"]["sizeLimit"]) != quantity(
                expected["volumes"][0]["emptyDir"]["sizeLimit"]
            ):
                return False
            volumes[0]["emptyDir"]["sizeLimit"] = expected["volumes"][0]["emptyDir"]["sizeLimit"]
        except (KeyError, TypeError, ValueError, IndexError):
            return False
        for volume in volumes:
            if "persistentVolumeClaim" in volume:
                volume["persistentVolumeClaim"].setdefault("readOnly", False)
        if (
            volumes != expected["volumes"]
            or spec.get("securityContext") != expected["securityContext"]
        ):
            return False
        for want, actual in zip(expected["containers"], spec["containers"], strict=True):
            if actual.get("securityContext") != want["securityContext"]:
                return False
            if any(
                actual.get(k)
                for k in (
                    "envFrom",
                    "volumeDevices",
                    "lifecycle",
                    "livenessProbe",
                    "startupProbe",
                    "readinessProbe",
                )
            ):
                return False
            env = [e if "valueFrom" in e else {"value": "", **e} for e in actual.get("env", [])]
            mounts = [{"readOnly": False, **mount} for mount in actual.get("volumeMounts", [])]
            expected_mounts = [{"readOnly": False, **mount} for mount in want["volumeMounts"]]
            if env != want["env"] or mounts != expected_mounts:
                return False
        return True

    def extend_inventory(self, states, report):
        from gpu_platform_agent.inventory import list_objects
        from gpu_platform_agent.journal import digest

        path = f"/apis/networking.k8s.io/v1/namespaces/{self.config['namespace']}/networkpolicies"
        objects = list_objects(self.api, path)
        expected = {
            s["network_policy"]["metadata"]["name"]: s for s in states if s.get("network_attempted")
        }
        seen = set()
        for obj in objects:
            meta = obj["metadata"]
            seen.add(meta["name"])
            state = expected.get(meta["name"])
            reason = None
            if state is None:
                reason = "UnjournaledObject"
            elif state.get("network_uid") not in (None, meta["uid"]):
                reason = "UIDConflict"
            elif (
                obj.get("spec") != state["network_policy"]["spec"]
                or meta.get("annotations", {}).get(HASH)
                != state["network_policy"]["metadata"]["annotations"][HASH]
            ):
                reason = "SpecConflict"
            if reason:
                report["issues"].append(
                    {
                        "kind": "NetworkPolicy",
                        "name": meta["name"],
                        "uid": meta["uid"],
                        "reason": reason,
                    }
                )
        for name, state in expected.items():
            if name not in seen and not state.get("release_verified"):
                report["issues"].append(
                    {
                        "kind": "NetworkPolicy",
                        "name": name,
                        "uid": state.get("network_uid"),
                        "reason": "MissingEvidence",
                    }
                )
        report["counts"]["networkpolicies"] = len(objects)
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
            raise ProtocolError("cleanup requires release evidence")
        if saved.get("job_uid"):
            super().cleanup(saved)
            if self.get(self.jobs + "/" + saved["manifest"]["metadata"]["name"]) is not None:
                raise ProtocolError("Job deletion still pending; retain NetworkPolicy")
            if any(
                o.get("uid") == saved["job_uid"]
                for p in self.list_pods()
                for o in p["metadata"].get("ownerReferences", [])
            ):
                raise ProtocolError("Pods remain; retain NetworkPolicy")
        elif saved.get("create_attempted"):
            raise ProtocolError("Job creation unresolved")
        else:
            self.preflight()
        if saved.get("network_attempted"):
            path = (
                f"/apis/networking.k8s.io/v1/namespaces/{self.config['namespace']}/networkpolicies/"
                + saved["network_policy"]["metadata"]["name"]
            )
            obj = self.get(path)
            if obj is not None:
                if obj["metadata"]["uid"] != saved.get("network_uid"):
                    raise ProtocolError("refuse cleanup of unbound NetworkPolicy")
                self.api.request(
                    "DELETE",
                    path,
                    {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {"uid": saved["network_uid"]},
                    },
                )
