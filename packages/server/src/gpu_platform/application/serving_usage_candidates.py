"""Trusted assembly of P1-O3 usage candidates; no standalone accounting path."""

import copy
from datetime import UTC
from typing import Protocol

from gpu_platform.domain.serving_metering import resources
from gpu_platform.domain.serving_observation_bridge import usage_candidate_assessment


class AllocationSnapshotProvider(Protocol):
    """A configured authority adapter, never request-body supplied evidence."""

    def current(self, group: dict) -> list[dict]: ...


class ServingUsageCandidateAdapter:
    def __init__(
        self, allocations: AllocationSnapshotProvider, allocation_profiles: frozenset[str]
    ):
        if type(allocation_profiles) is not frozenset or not allocation_profiles:
            raise ValueError("immutable allocation profiles required")
        self.allocations = allocations
        self.accepted_profiles = {
            "runtime_events": frozenset({"nri-observation-v2"}),
            "allocation_authority": allocation_profiles,
        }

    def current_allocations(self, u, group):
        transactional = getattr(self.allocations, "current_in_uow", None)
        return copy.deepcopy(
            transactional(u, copy.deepcopy(group))
            if transactional is not None
            else self.allocations.current(copy.deepcopy(group))
        )

    def assess(self, u, group, deployment, publisher, body, previous, now):
        allocation_snapshot = self.current_allocations(u, group)
        links, bundle = u.serving_observations.usage_candidate_inputs(
            group, publisher, allocation_snapshot, body
        )
        return usage_candidate_assessment(
            group,
            links,
            bundle,
            expected_resources=resources(group, deployment),
            current_graph=set(u.serving_metering.graph(group["id"])),
            previous=previous,
            earliest=u.serving_metering.grant_start(group["attempt_id"]).astimezone(UTC),
            now=now,
            accepted_profiles=self.accepted_profiles,
        )
