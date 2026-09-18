"""Render the additional scoped RBAC for an existing DDP namespace; never apply it."""

import argparse
import json
from pathlib import Path

from gpu_platform_agent.training_volcano import check
from gpu_platform_agent.training_volcano import name as validate_name
from gpu_platform_agent.volcano_jobs import VolcanoConfig


def render(config: VolcanoConfig):
    return render_scope(config["namespace"], config.queue.name)


def render_scope(namespace: str, queue: str):
    """Render before namespace/Queue creation without inventing their UIDs."""
    validate_name(namespace)
    validate_name(queue)
    check(namespace.startswith("gpu-platform-dev-p-"), "dedicated development namespace required")
    name = "gpu-platform-volcano-" + namespace
    subject = {"kind": "ServiceAccount", "name": "agent-execution", "namespace": namespace}
    common = {"apiVersion": "rbac.authorization.k8s.io/v1"}
    return {
        "apiVersion": "v1",
        "kind": "List",
        "items": [
            {
                **common,
                "kind": "Role",
                "metadata": {"name": "volcano-training", "namespace": namespace},
                "rules": [
                    {
                        "apiGroups": ["scheduling.volcano.sh"],
                        "resources": ["podgroups"],
                        "verbs": ["get", "list", "create", "delete"],
                    },
                    {"apiGroups": [""], "resources": ["services"], "verbs": ["list"]},
                ],
            },
            {
                **common,
                "kind": "RoleBinding",
                "metadata": {"name": "volcano-training", "namespace": namespace},
                "roleRef": {
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "Role",
                    "name": "volcano-training",
                },
                "subjects": [subject],
            },
            {
                **common,
                "kind": "ClusterRole",
                "metadata": {"name": name},
                "rules": [
                    {
                        "apiGroups": ["scheduling.volcano.sh"],
                        "resources": ["queues"],
                        "resourceNames": [queue],
                        "verbs": ["get"],
                    },
                ],
            },
            {
                **common,
                "kind": "ClusterRoleBinding",
                "metadata": {"name": name},
                "roleRef": {
                    "apiGroup": "rbac.authorization.k8s.io",
                    "kind": "ClusterRole",
                    "name": name,
                },
                "subjects": [subject],
            },
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render(VolcanoConfig(json.loads(args.config.read_text()))), indent=2))


if __name__ == "__main__":
    main()
