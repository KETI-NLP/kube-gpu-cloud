import base64
import json
from uuid import uuid4

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from gpu_platform_evidence import digest
from gpu_platform_evidence.dra_cancellation import DOMAIN, verify_cancellation


def test_node_signature_binds_retirement_original_grant_and_device():
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw().hex()
    who = dict(
        pool="node-a",
        device="gpu-0",
        claimUID=str(uuid4()),
        podUID=str(uuid4()),
        bootID=str(uuid4()),
        deviceUUID=f"GPU-{uuid4()}",
    )
    incident, node = str(uuid4()), str(uuid4())
    scope = dict(
        deployment_id=str(uuid4()),
        lws_uid=str(uuid4()),
        namespace="test",
        namespace_uid=str(uuid4()),
        claim_name="gpu",
    )
    authority = dict(**scope, nodes={"node-a": {"driver_public_key": public}})
    grant = {"original": str(uuid4())}
    body = json.dumps(
        dict(
            **who,
            **scope,
            incident_id=incident,
            node_uid=node,
            grant_sha256=digest(grant),
            public_key=public,
        )
    ).encode()
    packet = dict(
        body=base64.b64encode(body).decode(),
        signature=base64.b64encode(key.sign(DOMAIN + body)).decode(),
    )
    assert verify_cancellation(packet, who, authority, grant, incident, node) == digest(packet)
    for params in [
        (who, authority, {}, incident, node),
        (who, authority, grant, str(uuid4()), node),
        (who | dict(podUID=str(uuid4())), authority, grant, incident, node),
    ]:
        with pytest.raises(ValueError):
            verify_cancellation(packet, *params)
    with pytest.raises(InvalidSignature):
        verify_cancellation(
            packet | {"signature": base64.b64encode(key.sign(body)).decode()},
            who,
            authority,
            grant,
            incident,
            node,
        )
