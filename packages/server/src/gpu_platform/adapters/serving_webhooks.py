"""Check that pinned LWS webhooks select this namespace and both pod roles."""


def selects(selector, labels):
    if not isinstance(selector, dict) or set(selector) - {"matchLabels", "matchExpressions"}:
        return False
    if any(labels.get(k) != v for k, v in selector.get("matchLabels", {}).items()):
        return False
    for expr in selector.get("matchExpressions", []):
        key, op, values = expr["key"], expr["operator"], expr.get("values", [])
        if op == "In" and (key not in labels or labels[key] not in values):
            return False
        if op == "NotIn" and key in labels and labels[key] in values:
            return False
        if op == "Exists" and key not in labels:
            return False
        if op == "DoesNotExist" and key in labels:
            return False
        if op not in {"In", "NotIn", "Exists", "DoesNotExist"}:
            return False
    return True


def covers(webhooks, group, namespace_labels):
    body = group["compiled_manifest"]
    targets = [("leaderworkerset.x-k8s.io", "leaderworkersets", body["metadata"].get("labels", {}))]
    for role in ("leaderTemplate", "workerTemplate"):
        labels = body["spec"]["leaderWorkerTemplate"][role]["metadata"]["labels"]
        targets.append(
            ("", "pods", {**labels, "leaderworkerset.sigs.k8s.io/name": body["metadata"]["name"]})
        )
    for api, resource, labels in targets:
        if not any(
            w.get("failurePolicy", "Fail") == "Fail"
            and not w.get("matchConditions")
            and selects(w.get("namespaceSelector", {}), namespace_labels)
            and selects(w.get("objectSelector", {}), labels)
            and any(
                any(x in rule.get("operations", []) for x in ("CREATE", "*"))
                and any(x in rule.get("apiGroups", []) for x in (api, "*"))
                and any(x in rule.get("apiVersions", []) for x in ("v1", "*"))
                and any(x in rule.get("resources", []) for x in (resource, "*", "*/*"))
                and rule.get("scope", "*") in {"Namespaced", "*"}
                for rule in w.get("rules", [])
            )
            for w in webhooks
        ):
            return False
    return True
