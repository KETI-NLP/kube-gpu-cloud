"""Render exact holder egress from independently reviewed current endpoints.

No discovery, API write, authority, runtime owner, wildcard CIDR or accountant.
Callers recheck namespace/holder UIDs and destination Service/Endpoint pins,
perform official dry-run/one CREATE, and retain the original response UID for
cleanup. Network reachability is never authentication or native/GPU permission.
"""

import ipaddress
import re

from gpu_platform_evidence.node_observation import uuid

LABEL = "gpu-platform.dev/verification"


def check(value):
    if not value:
        raise ValueError("OriginalInstallerEgressRejected")


def plan(holder, namespace_uid, destinations):
    """One exact label, original Pod UID and <=16 unicast address/port pairs.

    No replacement of an old policy/default-deny, copied selector from an old
    source epoch, application/user-supplied peers, or whole namespace allowance.
    The supplied endpoints must come from the same trusted installer scope.
    """
    uuid(namespace_uid)
    check(type(holder) is dict and holder.get("kind") == "Pod" and holder.get("apiVersion") == "v1")
    meta = holder["metadata"]
    uuid(meta["uid"])
    check(not meta.get("deletionTimestamp"))
    for k in ("name", "namespace"):
        check(type(meta[k]) is str and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,230}", meta[k]))
    check(meta["namespace"] != "default" and not meta["namespace"].startswith("kube-"))
    value = meta.get("labels", {}).get(LABEL)
    check(type(value) is str and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value))
    check(type(destinations) is list and 0 < len(destinations) <= 16)
    peers = set()
    for destination in destinations:
        check(type(destination) is dict and set(destination) == {"address", "port"})
        address, port = destination["address"], destination["port"]
        check(type(address) is str and type(port) is int and 1 <= port <= 65535)
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            raise ValueError("OriginalInstallerEgressRejected") from None
        check(str(ip) == address)
        check(not any((ip.is_unspecified, ip.is_multicast, ip.is_loopback, ip.is_link_local)))
        check(not isinstance(ip, ipaddress.IPv6Address) or ip.scope_id is None)
        check((address, port) not in peers)
        peers.add((address, port))
    return dict(
        apiVersion="networking.k8s.io/v1",
        kind="NetworkPolicy",
        metadata=dict(
            name=meta["name"] + "-api-egress",
            namespace=meta["namespace"],
            annotations={
                "gpu-platform.dev/original-holder-uid": meta["uid"],
                "gpu-platform.dev/namespace-uid": namespace_uid,
            },
        ),
        spec=dict(
            podSelector=dict(matchLabels={LABEL: value}),
            policyTypes=["Egress"],
            egress=[
                dict(
                    to=[
                        dict(ipBlock=dict(cidr=address + ("/32" if ":" not in address else "/128")))
                    ],
                    ports=[dict(protocol="TCP", port=port)],
                )
                for address, port in sorted(peers)
            ],
        ),
    )
