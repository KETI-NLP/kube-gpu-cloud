"""Operator-owned two-node scope; images and programs come from user revisions."""

import copy

from gpu_platform_contracts.training_references import UserTrainingReferences
from gpu_platform_contracts.workload_bindings import NodeBinding, ObjectRef

from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import CpuConfig
from gpu_platform_agent.user_cpu_jobs import UserCpuConfig


class UserTrainingConfig(CpuConfig):
    def __init__(self, values):
        try:
            if not isinstance(values, dict):
                raise ValueError()
            UserTrainingReferences.model_validate(values.get("references", {}))
            if values.get("report_profile") not in (None, "user-training-report-v1"):
                raise ValueError()
            if values.get("checkpoint_profile") not in (None, "user-checkpoint-v1") or (
                values.get("checkpoint_profile")
                and values.get("report_profile") != "user-training-report-v1"
            ):
                raise ValueError()
            ranks = [NodeBinding.model_validate(r) for r in values["ranks"]]
            ObjectRef.model_validate(values["queue"])
            if (
                len(ranks) != 2
                or [r.rank for r in ranks] != [0, 1]
                or len({r.name for r in ranks}) != 2
                or len({r.uid for r in ranks}) != 2
                or values["gpu_class"] not in {None, "nvidia-full"}
                or values["gpu_resource"] != ("nvidia.com/gpu" if values["gpu_class"] else None)
                or set(values) & {"node_name", "node_uid", "architecture"}
            ):
                raise ValueError()
            common = {
                k: v
                for k, v in values.items()
                if k
                not in {
                    "ranks",
                    "queue",
                    "gpu_class",
                    "gpu_resource",
                    "references",
                    "report_profile",
                    "checkpoint_profile",
                }
            }
            self.rank_configs = [
                UserCpuConfig(
                    {
                        **common,
                        "node_name": r.name,
                        "node_uid": str(r.uid),
                        "architecture": r.architecture,
                    }
                )
                for r in ranks
            ]
        except (KeyError, ValueError, TypeError):
            raise ProtocolError("invalid user training configuration") from None
        self.values = copy.deepcopy(values)
