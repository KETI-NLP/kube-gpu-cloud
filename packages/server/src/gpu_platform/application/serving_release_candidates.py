"""Trusted assembly of release candidates for the existing settlement path only."""

import copy

from gpu_platform.domain.serving_dra_release import (
    KIND as DRA_KIND,
)
from gpu_platform.domain.serving_dra_release import (
    dra_release_candidate_assessment,
)
from gpu_platform.domain.serving_operating_release import KIND as OPERATING_KIND
from gpu_platform.domain.serving_release_candidates import release_candidate_assessment


class ServingReleaseCandidateAdapter:
    def __init__(self, usage_candidates, facts, accepted_profiles):
        if (
            type(accepted_profiles) is not dict
            or set(accepted_profiles)
            != {"launch_fence", "independent_deadline", "physical_release"}
            or any(
                type(value) is not frozenset or not value for value in accepted_profiles.values()
            )
        ):
            raise ValueError("immutable release profiles required")
        self.usage_candidates = usage_candidates
        self.facts = facts
        self.accepted_profiles = accepted_profiles

    def assess(self, u, group, deployment, settlement, publisher, body, now):
        latest = u.serving_metering.latest(group["id"])
        pinned = u.serving_metering.candidate(group["id"], latest["sequence"])
        usage = copy.deepcopy(pinned["snapshot"] if pinned else {})
        runtime_current = u.serving_observations.release_candidate_sources_current(group, usage)
        usage["current_runtime_sources"] = runtime_current["sources"]
        if runtime_current["reasons"]:
            usage["state"] = "Ineligible"
            usage["reason_codes"] = runtime_current["reasons"]
        allocations = self.usage_candidates.current_allocations(u, group)
        transactional = getattr(self.facts, "current_in_uow", None)
        facts = copy.deepcopy(
            transactional(u, copy.deepcopy(group))
            if transactional is not None
            else self.facts.current(copy.deepcopy(group))
        )
        publisher_view = {
            "source_id": str(publisher["id"]),
            "revision": publisher["revision"],
            "contract": publisher["contract"],
            "kind": publisher["kind"],
            "principal": str(publisher["owner_id"]),
            "public_key": publisher["public_key"],
            "current": not publisher["disabled"],
            "created_at": publisher["created_at"].isoformat(),
        }
        if body.get("kind") == DRA_KIND:
            dra_returns = u.allocation_authority.dra_closed_returns(group, lock=True)
            return dra_release_candidate_assessment(
                group,
                settlement,
                publisher_view,
                body,
                usage,
                allocations,
                dra_returns,
                now=now,
            )
        if body.get("kind") == OPERATING_KIND:
            from gpu_platform.domain.models import Problem
            from gpu_platform.domain.serving_release_candidates import (
                operating_candidate_assessment,
            )

            try:
                histories = u.serving_metering.operating_histories_current(group)
            except (Problem, ValueError, KeyError, TypeError):
                histories = []
            return operating_candidate_assessment(
                group,
                settlement,
                publisher_view,
                body,
                usage,
                allocations,
                facts,
                histories,
                now=now,
            )
        return release_candidate_assessment(
            group,
            settlement,
            publisher_view,
            body,
            usage,
            allocations,
            facts,
            now=now,
            accepted_profiles=self.accepted_profiles,
        )
