"""Pure TEST network plans; no packet, Kubernetes write, GPU or authority."""

import copy
from uuid import uuid4

import pytest

from scripts import runtime_installer_egress as m


def case():
    holder = dict(
        apiVersion="v1",
        kind="Pod",
        metadata=dict(
            name="test-original-holder",
            namespace="test-system",
            uid=str(uuid4()),
            labels={m.LABEL: "test-original-attempt", "other": "not-a-selector"},
        ),
    )
    return (
        holder,
        str(uuid4()),
        [
            dict(address="10.1.92.12", port=443),
            dict(address="10.43.0.1", port=443),
            dict(address="fd12::1", port=6443),
        ],
    )


def test_exact_original_holder_endpoints_and_determinism_without_mutation():
    args = case()
    before = copy.deepcopy(args)
    result = m.plan(*args)
    assert args == before and m.plan(args[0], args[1], list(reversed(args[2]))) == result
    assert result["spec"]["podSelector"] == {"matchLabels": {m.LABEL: "test-original-attempt"}}
    assert result["spec"]["policyTypes"] == ["Egress"] and "ingress" not in result["spec"]
    assert (
        result["metadata"]["annotations"]["gpu-platform.dev/original-holder-uid"]
        == args[0]["metadata"]["uid"]
    )
    peers = {
        (rule["to"][0]["ipBlock"]["cidr"], rule["ports"][0]["port"])
        for rule in result["spec"]["egress"]
    }
    assert peers == {("10.1.92.12/32", 443), ("10.43.0.1/32", 443), ("fd12::1/128", 6443)}
    assert all(rule["ports"][0]["protocol"] == "TCP" for rule in result["spec"]["egress"])


@pytest.mark.parametrize(
    "fault",
    [
        "namespace-uid",
        "holder-uid",
        "kind",
        "deleting",
        "default",
        "kube-system",
        "namespace-shape",
        "label-missing",
        "label-wildcard",
        "none",
        "empty",
        "too-many",
        "duplicate",
        "extra",
        "hostname",
        "CIDR",
        "all",
        "multicast",
        "loopback",
        "link-local",
        "zone",
        "zero-port",
        "large-port",
        "bool-port",
    ],
)
def test_unreviewed_or_broad_destinations_and_holder_identity_rejected(fault):
    holder, ns, endpoints = case()
    if fault == "namespace-uid":
        ns = "TEST-not-uuid"
    elif fault == "holder-uid":
        holder["metadata"]["uid"] = "TEST-not-uuid"
    elif fault == "kind":
        holder["kind"] = "Service"
    elif fault == "deleting":
        holder["metadata"]["deletionTimestamp"] = "TEST"
    elif fault in ("default", "kube-system"):
        holder["metadata"]["namespace"] = fault
    elif fault == "namespace-shape":
        holder["metadata"]["namespace"] = "test/ns"
    elif fault == "label-missing":
        holder["metadata"]["labels"].pop(m.LABEL)
    elif fault == "label-wildcard":
        holder["metadata"]["labels"][m.LABEL] = "*"
    elif fault == "none":
        endpoints = None
    elif fault == "empty":
        endpoints = []
    elif fault == "too-many":
        endpoints = [dict(address="10.1.0." + str(i + 1), port=443) for i in range(17)]
    elif fault == "duplicate":
        endpoints.append(copy.deepcopy(endpoints[0]))
    elif fault == "extra":
        endpoints[0]["port_end"] = 65535
    elif fault in ("zero-port", "large-port", "bool-port"):
        endpoints[0]["port"] = {"zero-port": 0, "large-port": 65536, "bool-port": True}[fault]
    else:
        endpoints[0]["address"] = {
            "hostname": "api.test",
            "CIDR": "10.1.0.1/24",
            "all": "0.0.0.0",
            "multicast": "ff02::1",
            "loopback": "127.0.0.1",
            "link-local": "169.254.1.1",
            "zone": "fd12::1%test",
        }[fault]
    with pytest.raises(ValueError):
        m.plan(holder, ns, endpoints)
