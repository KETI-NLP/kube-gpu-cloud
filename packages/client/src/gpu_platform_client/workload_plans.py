"""Offline Python API for workload contracts. Validation does not acquire a Client/token."""

import json
import os
import stat

from gpu_platform_contracts.planning import adapters, plan_workload, revision_document
from gpu_platform_contracts.workloads import PolicySnapshot, WorkloadSpec

__all__ = [
    "adapters",
    "plan_workload",
    "read_document",
    "revision_document",
    "schema",
    "validation_issues",
]


def schema(*, policy=False):
    return (PolicySnapshot if policy else WorkloadSpec).model_json_schema()


def validation_issues(error):
    """Useful schema paths without echoing submitted values or unknown field names."""
    known = set()
    for definition in (schema(), schema(policy=True)):
        for model in (definition, *definition.get("$defs", {}).values()):
            known.update(model.get("properties", {}))
    errors = error.errors(include_input=False, include_context=False, include_url=False)
    return {
        "issues": [
            {
                "path": [
                    part if isinstance(part, int) or part in known else "*" for part in e["loc"]
                ],
                "reason": e["type"],
            }
            for e in errors[:16]
        ],
        "truncated": len(errors) > 16,
    }


def read_document(path):
    def object_pairs(pairs):
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError("duplicate JSON key")
            result[name] = value
        return result

    def constant(value):
        raise ValueError("non-finite JSON number")

    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("regular JSON file required")
        raw = stream.read(262145)
    if len(raw) > 262144:
        raise ValueError("document exceeds 256 KiB")
    value = json.loads(raw, object_pairs_hook=object_pairs, parse_constant=constant)
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value
