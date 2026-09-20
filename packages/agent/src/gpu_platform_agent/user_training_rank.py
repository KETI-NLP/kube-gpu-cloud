"""Per-rank suspended activation and strict evidence ownership for user training."""

from gpu_platform_agent.cpu_jobs import FINALIZER, CpuJobs, subset
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.user_cpu_jobs import UserCpuJobs
from gpu_platform_agent.volcano_jobs import VolcanoRank


class RankAPI:
    def __init__(self, delegate, rank):
        self.delegate, self.rank = delegate, rank

    @property
    def job_uid(self):
        """Pinned identity used by the shared DeletingUnboundPod proof predicate."""
        return self.rank.job_uid

    def request(self, method, path, body=None, *, patch=False):
        obj = self.delegate.request(method, path, body, patch=patch)
        rank = self.rank
        if method in {"GET", "POST"} and "/jobs" in path and "?" not in path:
            meta, expected = obj["metadata"], rank.expected
            if (
                meta.get("ownerReferences") != expected["metadata"].get("ownerReferences")
                or meta.get("namespace") != expected["metadata"]["namespace"]
                or meta.get("name") != expected["metadata"]["name"]
            ):
                raise ProtocolError("rank Job owner graph mismatch")
            rank.job_uid = meta["uid"]
        if method == "GET" and "/pods?" in path:
            for pod in obj["items"]:
                meta = pod["metadata"]
                owners = meta.get("ownerReferences", [])
                if not any(o.get("uid") == rank.job_uid for o in owners):
                    continue
                expected = rank.expected["spec"]["template"]["metadata"]
                finalizers = meta.get("finalizers", [])
                if (
                    owners
                    != [
                        {
                            "apiVersion": "batch/v1",
                            "kind": "Job",
                            "name": rank.expected["metadata"]["name"],
                            "uid": rank.job_uid,
                            "controller": True,
                            "blockOwnerDeletion": True,
                        }
                    ]
                    or meta.get("namespace") != rank.config["namespace"]
                    or not subset(expected["labels"], meta.get("labels", {}))
                    or not subset(expected["annotations"], meta.get("annotations", {}))
                    or len(finalizers) != len(set(finalizers))
                    or set(finalizers) - {FINALIZER, "batch.kubernetes.io/job-tracking"}
                    or (not rank.cleaning and FINALIZER not in finalizers)
                ):
                    raise ProtocolError("rank Pod owner/evidence mismatch")
        return obj


class TrainingRank(UserCpuJobs):
    nonexecution_proof = VolcanoRank.nonexecution_proof

    def __init__(self, parent, config):
        super().__init__(parent.api, config)
        self.parent = parent
        self.api = RankAPI(parent.api, self)
        self.expected = {}
        self.job_uid = None
        self.cleaning = False

    def activation_allowed(self, state):
        return self.parent.activating

    def dependencies(self, state):
        self.parent.dependencies(self.parent.current)
        self.parent.validate_controls(self.parent.current)

    def ensure_network(self, state, persist):
        # One policy belongs to the group; a rank may never create/adopt its own policy.
        self.parent.validate_controls(self.parent.current)

    def reconcile(self, saved, now, persist=lambda state: None):
        self.expected, self.job_uid = saved["manifest"], saved.get("job_uid")
        self.cleaning = False
        if (
            not saved.get("create_attempted")
            and self.get(self.jobs + "/" + self.expected["metadata"]["name"]) is not None
        ):
            raise ProtocolError("rank Job exists without creation intent")
        resources = saved["user_spec"]["resources"]
        self.gpu_units = resources["gpu_per_node"]
        return super().reconcile({**saved, "release_verified": False}, now, persist)

    def cleanup(self, saved):
        self.expected, self.job_uid = saved["manifest"], saved.get("job_uid")
        self.cleaning = True
        # Group cleanup owns shared policy/Service/PodGroup removal.
        if self.job_uid:
            CpuJobs.cleanup(self, saved)
        elif saved.get("create_attempted"):
            raise ProtocolError("unresolved rank creation")
