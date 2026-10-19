"""Exact580 native reference inventory component, NOT a physical backend.

Generation ordinals are capture-local, never RM handles, PIDs or addresses.
Native retirement is not allocation completion. No incoming completeness flag
can qualify this component or replace the original source/end/fence producer.
"""

from typing import Any

from gpu_platform_evidence.node_observation import require, shape, uuid
from gpu_platform_evidence.runtime_gpu_driver import number
from gpu_platform_evidence.runtime_rm_driver import DRIVER

PROFILE = "runtime-exact580-native-reference-inventory/v1"
LARGE_PROFILE = "runtime-exact580-native-reference-inventory/v2"
LIMIT = 256
BLOCKERS = (
    "original-source-and-process-birth-not-attested-by-replay",
    "complete-driver-resource-coverage-not-established",
    "allocation-parameters-and-external-backing-not-observed",
    "deferred-pool-and-firmware-completion-not-established",
    "independent-end-fence-and-host-FD-VMA-required",
)
REASONS = frozenset(
    {
        "overlapping-mutation",
        "uncertain-client-history",
        "changed-input-scalars",
        "failed-or-opaque-call",
        "unclassified-control",
        "share-recipient-unresolved",
        "missing-client",
        "missing-parent",
        "live-handle-reuse",
        "missing-object",
        "duplicate-source-unresolved",
        "duplicate-flags-unsupported",
        "import-backing-unresolved",
        "allocation-backing-unresolved",
    }
)


def validate(value):
    shape(
        value,
        "profile abi_driver capture_epoch clients references unresolved blockers backend_qualified",
    )
    require(
        type(value["profile"]) is str
        and value["profile"] in {PROFILE, LARGE_PROFILE}
        and value["abi_driver"] == DRIVER
    )
    capacity = 1024 if value["profile"] == LARGE_PROFILE else LIMIT
    uuid(value["capture_epoch"])
    require(value["blockers"] == list(BLOCKERS) and value["backend_qualified"] is False)
    clients, refs, issues = value["clients"], value["references"], value["unresolved"]
    require(all(type(rows) is list and len(rows) <= capacity for rows in (clients, refs)))
    require(type(issues) is list and len(issues) <= capacity * len(REASONS))
    require(len(clients) + len(refs) <= capacity)
    births: set[int] = set()
    clocks: set[int] = set()
    by_client: dict[int, dict[str, Any]] = {}
    for client in clients:
        shape(client, "generation created_at native_retired_at")
        _generation(client, births, clocks, capacity=capacity)
        by_client[client["generation"]] = client
    by_ref: dict[int, dict[str, Any]] = {}
    for ref in refs:
        shape(
            ref,
            "generation client_generation parent_generation origin_generation class_id created_at native_retired_at",
        )
        _generation(ref, births, clocks, capacity=capacity)
        by_ref[ref["generation"]] = ref
    for ref in refs:
        for name in ("client_generation", "parent_generation", "origin_generation"):
            number(ref[name], 1, capacity)
        number(ref["class_id"], 1, 2**32 - 1)
        client = by_client.get(ref["client_generation"])
        require(client is not None and client["created_at"] < ref["created_at"])
        assert client is not None
        require(
            client["native_retired_at"] is None or client["native_retired_at"] > ref["created_at"]
        )
        parent = by_ref.get(ref["parent_generation"])
        require(
            ref["parent_generation"] == client["generation"]
            or parent is not None
            and parent["client_generation"] == client["generation"]
        )
        if parent is not None:
            require(parent["created_at"] < ref["created_at"])
            require(
                parent["native_retired_at"] is None
                or parent["native_retired_at"] > ref["created_at"]
            )
            if parent["native_retired_at"] is not None:
                require(
                    ref["native_retired_at"] is not None
                    and ref["native_retired_at"] <= parent["native_retired_at"]
                )
        origin = (
            ref
            if ref["origin_generation"] == ref["generation"]
            else by_ref.get(ref["origin_generation"])
        )
        require(origin is not None and origin["origin_generation"] == origin["generation"])
        assert origin is not None
        require(origin["class_id"] == ref["class_id"])
        require(origin is ref or origin["created_at"] < ref["created_at"])
        if client["native_retired_at"] is not None:
            require(
                ref["native_retired_at"] is not None
                and ref["native_retired_at"] <= client["native_retired_at"]
            )
    require([r["generation"] for r in clients] == sorted(by_client))
    require([r["generation"] for r in refs] == sorted(by_ref))
    require(all(row["native_retired_at"] not in clocks for row in clients + refs))
    found = []
    for issue in issues:
        shape(issue, "sequence reason")
        number(issue["sequence"], 1, capacity)
        require(type(issue["reason"]) is str and issue["reason"] in REASONS)
        found.append((issue["sequence"], issue["reason"]))
    require(found == sorted(set(found)))


def _generation(row, births, clocks, *, capacity=LIMIT):
    generation, retired = row["generation"], row["native_retired_at"]
    number(generation, 1, capacity)
    require(generation not in births)
    births.add(generation)
    created = row["created_at"]
    number(created, 1, 4096)
    require(created not in clocks)
    clocks.add(created)
    if retired is not None:
        number(retired, created + 1, 4096)
