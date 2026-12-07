"""Verify a node's durable rejection of a retired DRA claim, independent of billing."""

import base64
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import uuid

DOMAIN = b"gpu-platform:nvidia-dra-cancellation:v1\0"


def verify_cancellation(packet, identity, authority, grant, incident_id, node_uid):
    expected = dict(
        **identity,
        incident_id=incident_id,
        deployment_id=authority["deployment_id"],
        lws_uid=authority["lws_uid"],
        namespace=authority["namespace"],
        namespace_uid=authority["namespace_uid"],
        claim_name=authority["claim_name"],
        node_uid=node_uid,
        grant_sha256=digest(grant),
        public_key=authority["nodes"][identity["pool"]]["driver_public_key"],
    )
    uuid(incident_id)
    uuid(node_uid)
    if set(packet) != {"body", "signature"}:
        raise ValueError("InvalidCancellationEnvelope")
    body = base64.b64decode(packet["body"], validate=True)
    signature = base64.b64decode(packet["signature"], validate=True)
    if len(body) > 4096 or json.loads(body) != expected:
        raise ValueError("CancellationScopeMismatch")
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(expected["public_key"]))
    key.verify(signature, DOMAIN + body)
    return digest(packet)
