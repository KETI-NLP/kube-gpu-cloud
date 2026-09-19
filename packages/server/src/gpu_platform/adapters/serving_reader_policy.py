"""Offline RBAC proposal and explicit positive/negative review matrix; never an installer."""

from gpu_platform.domain.serving_execution import group_name

ACCOUNT = "serving-witness-reader"
GROUP = "leaderworkerset.x-k8s.io"


def paths(c):
    ns = c.namespace
    return frozenset(
        [
            "/api/v1/namespaces/kube-system",
            "/api/v1/namespaces/" + ns,
            *["/api/v1/nodes/" + n.name for n in c.nodes],
            f"/apis/{GROUP}/v1/namespaces/{ns}/leaderworkersets/{group_name(c.group_id)}",
            f"/apis/apps/v1/namespaces/{ns}/statefulsets?limit=128",
            f"/api/v1/namespaces/{ns}/pods?limit=128",
        ]
    )


def permissions(c):
    checks = [
        ({"group": "", "resource": "namespaces", "verb": "get", "name": name}, True)
        for name in ("kube-system", c.namespace)
    ]
    checks += [
        ({"group": "", "resource": "nodes", "verb": "get", "name": n.name}, True) for n in c.nodes
    ]
    unbound = "gp-witness-unbound-" + c.group_id.hex
    while unbound in {n.name for n in c.nodes}:
        unbound += "x"
    checks += [
        ({"group": "", "resource": "nodes", "verb": "get", "name": unbound}, False),
        ({"group": "", "resource": "namespaces", "verb": "get", "name": "default"}, False),
        (
            {
                "group": GROUP,
                "resource": "leaderworkersets",
                "verb": "get",
                "namespace": c.namespace,
                "name": unbound,
            },
            False,
        ),
        (
            {
                "group": GROUP,
                "resource": "leaderworkersets",
                "verb": "get",
                "namespace": "default",
                "name": group_name(c.group_id),
            },
            False,
        ),
    ]
    checks += [
        (
            {
                "group": GROUP,
                "resource": "leaderworkersets",
                "verb": "get",
                "name": group_name(c.group_id),
                "namespace": c.namespace,
            },
            True,
        )
    ]
    checks += [
        ({"group": group, "resource": resource, "verb": "list", "namespace": c.namespace}, True)
        for group, resource in (("", "pods"), ("apps", "statefulsets"))
    ]
    for group, resource, verb, subresource in (
        ("", "secrets", "get", None),
        ("", "secrets", "list", None),
        ("", "configmaps", "get", None),
        ("", "pods", "create", None),
        ("", "pods", "delete", None),
        ("", "pods", "patch", None),
        ("", "pods", "create", "exec"),
        ("", "pods", "get", "log"),
        ("", "pods", "patch", "ephemeralcontainers"),
        ("", "pods", "watch", None),
        ("", "serviceaccounts", "create", "token"),
        ("apps", "statefulsets", "create", None),
        ("apps", "statefulsets", "patch", None),
        (GROUP, "leaderworkersets", "create", None),
        (GROUP, "leaderworkersets", "delete", None),
        (GROUP, "leaderworkersets", "patch", None),
        (GROUP, "leaderworkersets", "list", None),
        ("rbac.authorization.k8s.io", "roles", "create", None),
        ("rbac.authorization.k8s.io", "rolebindings", "create", None),
    ):
        attrs = {"group": group, "resource": resource, "verb": verb, "namespace": c.namespace}
        if subresource:
            attrs["subresource"] = subresource
        checks.append((attrs, False))
    checks += [
        ({"group": "", "resource": r, "verb": "list"}, False)
        for r in ("nodes", "namespaces", "pods")
    ]
    checks += [({"group": "", "resource": "pods", "verb": "list", "namespace": "default"}, False)]
    checks += [
        ({"group": "", "resource": "nodes", "verb": v, "name": c.nodes[0].name}, False)
        for v in ("patch", "delete")
    ]
    checks += [
        (
            {
                "group": "",
                "resource": "nodes",
                "verb": "get",
                "name": c.nodes[0].name,
                "subresource": "proxy",
            },
            False,
        )
    ]
    return checks


def rbac(c):
    """Five uninstalled resources. Existing bindings can grant more; review is still required."""
    ns = c.namespace
    name = "gp-witness-" + str(c.group_id)
    api = "rbac.authorization.k8s.io/v1"
    subject = [{"kind": "ServiceAccount", "name": ACCOUNT, "namespace": ns}]
    role = {
        "apiVersion": api,
        "kind": "Role",
        "metadata": {"namespace": ns, "name": name},
        "rules": [
            {
                "apiGroups": [GROUP],
                "resources": ["leaderworkersets"],
                "resourceNames": [group_name(c.group_id)],
                "verbs": ["get"],
            },
            {"apiGroups": ["apps"], "resources": ["statefulsets"], "verbs": ["list"]},
            {"apiGroups": [""], "resources": ["pods"], "verbs": ["list"]},
        ],
    }
    cluster_role = {
        "apiVersion": api,
        "kind": "ClusterRole",
        "metadata": {"name": name},
        "rules": [
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": ["kube-system", ns],
                "verbs": ["get"],
            },
            {
                "apiGroups": [""],
                "resources": ["nodes"],
                "resourceNames": [n.name for n in c.nodes],
                "verbs": ["get"],
            },
        ],
    }
    bindings = [
        {
            "apiVersion": api,
            "kind": kind + "Binding",
            "metadata": {"name": name, **({"namespace": ns} if kind == "Role" else {})},
            "subjects": subject,
            "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": kind, "name": name},
        }
        for kind in ("Role", "ClusterRole")
    ]
    return {
        "apiVersion": "v1",
        "kind": "List",
        "items": [
            {
                "apiVersion": "v1",
                "kind": "ServiceAccount",
                "metadata": {"namespace": ns, "name": ACCOUNT},
                "automountServiceAccountToken": False,
            },
            role,
            cluster_role,
            *bindings,
        ],
    }
