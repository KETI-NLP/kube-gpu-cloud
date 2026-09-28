"""Fixed group execution identity; contains no credential, endpoint or engine acceptance claim."""

import copy
import re
from uuid import UUID

from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving import IMAGES


def binding(value, deployment):
    fields = {
        "tenant_id",
        "project_id",
        "pool_id",
        "cluster_uid",
        "namespace",
        "namespace_uid",
        "queue",
        "queue_uid",
        "scope_id",
        "ranks",
    }
    try:
        if set(value) != fields:
            raise ValueError("binding fields")
        for key in fields - {"namespace", "queue", "ranks"}:
            if str(UUID(value[key])) != value[key]:
                raise ValueError("canonical identity required")
        for key in ("tenant_id", "project_id", "pool_id"):
            if value[key] != str(deployment[key]):
                raise ValueError("deployment scope mismatch")
        if not re.fullmatch(r"(?:gp-serving|gpu-platform-p)-[a-z0-9-]{1,40}", value["namespace"]):
            raise ValueError("dedicated namespace required")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value["queue"]):
            raise ValueError("queue name")
        ranks = value["ranks"]
        if len(ranks) != 2:
            raise ValueError("two ranks required")
        for rank in ranks:
            if set(rank) != {"node_name", "node_uid", "architecture"}:
                raise ValueError("rank fields")
            UUID(rank["node_uid"])
            if rank["architecture"] not in IMAGES or not re.fullmatch(
                r"[a-z0-9][a-z0-9.-]{0,62}", rank["node_name"]
            ):
                raise ValueError("unsupported rank")
        if len({r["node_name"] for r in ranks}) != 2 or len({r["node_uid"] for r in ranks}) != 2:
            raise ValueError("distinct nodes required")
    except (ValueError, TypeError, KeyError, AttributeError):
        raise Problem(
            "ServingBindingInvalid", 422, "고정 실행 범위와 두 노드 신원이 필요합니다."
        ) from None
    return copy.deepcopy(value)


def group_name(group_id):
    return "gp-group-" + UUID(str(group_id)).hex


class DisabledServingLaunch:
    def check(self, group):
        raise Problem("ServingRuntimeNotAccepted", 409, "실제 엔진·반환·gateway 수용이 필요합니다.")
