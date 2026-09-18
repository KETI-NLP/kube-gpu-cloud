"""Real apiserver list shape: item TypeMeta is omitted, not trusted implicitly."""

from types import SimpleNamespace

import pytest
from gpu_platform.adapters.restricted_objects import ObjectBinding, RestrictedObjectReader
from gpu_platform.domain.models import Problem


@pytest.mark.parametrize(
    "resource,kind,version", [("pods", "Pod", "v1"), ("jobs", "Job", "batch/v1")]
)
@pytest.mark.parametrize(
    "fault", [None, "list-kind", "list-version", "item-kind", "item-null", "item-version"]
)
def test_typed_list_inherits_only_absent_item_type(resource, kind, version, fault):
    binding = ObjectBinding("source", "cluster", "test", "namespace")
    proof = dict(
        vars(binding), items=[{"resource": resource, "object_uid": "object", "job_uid": "job"}]
    )
    item = {
        "metadata": {
            "name": "example",
            "namespace": "test",
            "uid": "object",
            "resourceVersion": "42",
            "ownerReferences": [
                {"controller": True, "uid": "job", "kind": "Job", "apiVersion": "batch/v1"}
            ],
        },
        "status": {"phase": "Succeeded"} if resource == "pods" else {"succeeded": 1},
        "spec": {"private": "not exported"},
    }
    page = {"apiVersion": version, "kind": kind + "List", "items": [item]}
    if fault == "list-kind":
        page["kind"] = "List"
    elif fault == "list-version":
        page["apiVersion"] = "other/v1"
    elif fault == "item-kind":
        item["kind"] = "Secret"
    elif fault == "item-null":
        item["kind"] = None
    elif fault == "item-version":
        item["apiVersion"] = "other/v1"

    def get(path):
        if path.endswith("/kube-system"):
            return {"metadata": {"uid": "cluster"}}
        if path.endswith("/test"):
            return {"metadata": {"uid": "namespace"}}
        return page

    reader = RestrictedObjectReader(
        binding, SimpleNamespace(get=get), SimpleNamespace(read=lambda *args: proof)
    )
    if fault:
        with pytest.raises(Problem, match="InvalidObjectSnapshot"):
            reader.read("token", "lease", "attempt", resource)
    else:
        result = reader.read("token", "lease", "attempt", resource)["items"][0]
        assert result["kind"] == kind and result["apiVersion"] == version
        assert result["metadata"]["uid"] == "object" and "spec" not in result
