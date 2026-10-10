"""Check supplied dependency snapshots. No live reads, authentication or admission."""

from uuid import UUID

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.workload_bindings import (
    ObjectRef,
    ServingRuntimeClassBinding,
    WorkloadBinding,
)
from gpu_platform_contracts.workloads import WorkloadSpec

SCOPE = "gpu-platform.dev/workload-scope"


def require(condition, code):
    if not condition:
        raise DraftError(code, ("binding",))


def check_runtime_class(binding, obj):
    """Check a supplied snapshot, not the actual node handler implementation.

    The initial scoped LWS class adds no overhead or scheduling overrides.
    Supporting those needs an explicit resource/placement contract.
    """
    pin = ServingRuntimeClassBinding.model_validate(binding)
    require(type(obj) is dict and type(obj.get("metadata")) is dict, "RuntimeClassInvalid")
    meta = obj["metadata"]
    require(
        obj.get("apiVersion") == "node.k8s.io/v1"
        and obj.get("kind") == "RuntimeClass"
        and meta.get("name") == pin.object.name
        and meta.get("uid") == str(pin.object.uid)
        and not meta.get("namespace")
        and not meta.get("deletionTimestamp")
        and obj.get("handler") == pin.handler,
        "RuntimeClassBindingChanged",
    )
    require(
        obj.get("overhead", {}) == {} and obj.get("scheduling", {}) == {},
        "RuntimeClassProfileUnsupported",
    )


def _dependency_binding(binding):
    # Only the explicit approval model may omit execution fields in these pure
    # reference checks. Raw execution dicts and all native consumers stay strict.
    from gpu_platform_contracts.workload_bindings import PlacementBinding

    return binding if type(binding) is PlacementBinding else WorkloadBinding.model_validate(binding)


def check_dependencies(spec, binding, objects, *, scope_annotation=SCOPE):
    s, b = WorkloadSpec.model_validate(spec), _dependency_binding(binding)
    require(len(b.nodes) == s.resources.nodes, "NodeCountMismatch")
    require(
        {(r.rank, r.storage_id) for r in b.storage}
        == {(n.rank, r.storage_id) for n in b.nodes for r in s.storage_refs},
        "StorageBindingMismatch",
    )
    require(
        {r.secret_id for r in b.secrets} == {r.secret_id for r in s.secret_refs},
        "SecretBindingMismatch",
    )
    keys: dict[UUID, set[str]] = {}
    for secret_ref in s.secret_refs:
        keys.setdefault(secret_ref.secret_id, set()).add(secret_ref.key)
    return check_binding_dependencies(b, objects, keys, scope_annotation=scope_annotation)


def check_binding_dependencies(binding, objects, keys, *, scope_annotation=SCOPE):
    """Validate resolved dependencies; callers separately validate spec/binding completeness."""
    b = _dependency_binding(binding)
    require(isinstance(objects, list) and len(objects) <= 140000, "DependencyListRequired")
    index = {}
    for obj in objects:
        require(isinstance(obj, dict), "DependencyObjectRequired")
        meta = obj.get("metadata", {})
        key = (obj.get("apiVersion"), obj.get("kind"), meta.get("namespace", ""), meta.get("name"))
        require(key not in index, "DuplicateDependency")
        index[key] = obj

    checked = set()

    def get(kind, ref, namespace="", api="v1"):
        key = (api, kind, namespace, ref.name)
        obj = index.get(key)
        if obj is None:
            raise DraftError("DependencyMissing", ("binding",))
        meta = obj["metadata"]
        require(
            meta.get("uid") == str(ref.uid) and not meta.get("deletionTimestamp"),
            "DependencyIdentityMismatch",
        )
        checked.add(key)
        return obj

    # kube-system UID is an observation convention, not a cluster authentication proof.
    get("Namespace", ObjectRef(name="kube-system", uid=b.cluster_uid))
    ns = get("Namespace", b.namespace)
    require(ns.get("status", {}).get("phase") == "Active", "NamespaceNotActive")
    require(
        ns["metadata"].get("annotations", {}).get(scope_annotation) == str(b.scope_id),
        "NamespaceScopeMismatch",
    )
    sa = get("ServiceAccount", b.service_account, b.namespace.name)
    require(
        sa.get("automountServiceAccountToken") is False and not sa.get("imagePullSecrets"),
        "ServiceAccountBindingUnsafe",
    )
    for node in b.nodes:
        obj = get("Node", node)
        labels = obj["metadata"].get("labels", {})
        require(
            labels.get("kubernetes.io/arch") == node.architecture
            and labels.get("kubernetes.io/os") == "linux",
            "NodeArchitectureMismatch",
        )
        conditions = obj.get("status", {}).get("conditions", [])
        require(len({c["type"] for c in conditions}) == len(conditions), "NodeConditionsInvalid")
        conditions = {c["type"]: c["status"] for c in conditions}
        require(
            conditions.get("Ready") == "True"
            and all(
                conditions.get(c) == "False"
                for c in ("DiskPressure", "MemoryPressure", "PIDPressure")
            ),
            "NodeNotHealthy",
        )
        require(
            not obj.get("spec", {}).get("unschedulable") and not obj.get("spec", {}).get("taints"),
            "NodeNotSchedulable",
        )
    if b.queue:
        queue = get("Queue", b.queue, api="scheduling.volcano.sh/v1beta1")
        require(queue.get("status", {}).get("state") == "Open", "QueueNotOpen")
    if b.runtime_class is not None:
        check_runtime_class(
            b.runtime_class,
            get("RuntimeClass", b.runtime_class.object, api="node.k8s.io/v1"),
        )
    for ref in b.storage:
        pvc = get("PersistentVolumeClaim", ref.claim, b.namespace.name)
        pv = get("PersistentVolume", ref.volume)
        require(
            pvc.get("status", {}).get("phase") == "Bound"
            and pv.get("status", {}).get("phase") == "Bound",
            "StorageNotBound",
        )
        claim, volume = pvc.get("spec", {}), pv.get("spec", {})
        require(claim.get("volumeName") == ref.volume.name, "StorageVolumeMismatch")
        require(
            all(
                x.get("volumeMode", "Filesystem") == "Filesystem"
                and ref.access_mode in x.get("accessModes", [])
                for x in (claim, volume)
            ),
            "StorageModeMismatch",
        )
        owner = volume.get("claimRef", {})
        require(
            owner.get("name") == ref.claim.name
            and owner.get("namespace") == b.namespace.name
            and owner.get("uid") == str(ref.claim.uid),
            "StorageClaimIdentityMismatch",
        )
    for secret_binding in b.secrets:
        secret = get("Secret", secret_binding.object, b.namespace.name)
        require(
            secret["metadata"].get("resourceVersion") == secret_binding.resource_version
            and secret.get("immutable") is True,
            "SecretVersionMismatch",
        )
        require(
            keys.get(secret_binding.secret_id, set()) <= secret.get("data", {}).keys(),
            "SecretKeyMissing",
        )
    return {
        "state": "DependencySnapshotMatched",
        "objects_checked": len(checked),
        "live_verified": False,
        "admitted": False,
    }
