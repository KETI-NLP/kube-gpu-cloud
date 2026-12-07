"""Publish a usage report for one exact LWS from the official two-rank draft."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from gpu_platform_client.client import Client
from gpu_platform_client.loopback_tls import pinned_context
from gpu_platform_evidence import digest
from gpu_platform_evidence.serving import sign


def publish_once(client, deployment_id, group_id, lws_uid, source_id, read_key):
    """Publish one eligible pair of node observations under its registered usage identity."""
    response = client.serving_usage_draft(deployment_id, group_id, lws_uid, publisher_id=source_id)
    if response["group_id"] != group_id:
        raise ValueError("Usage group changed")
    draft = response["draft"]
    if draft is None and response["reason_codes"]:
        return response
    if not draft or response["reason_codes"]:
        raise ValueError("Inconsistent usage draft")
    body = draft["body"]
    if (
        body["group_id"] != group_id
        or body["source_id"] != source_id
        or body["kind"] != "serving-usage"
        or digest(body) != draft["body_hash"]
    ):
        raise ValueError("Usage source or draft changed")
    # The central API verifies the signature against the registered public key,
    # and rechecks both current node journals before writing a receipt.
    payload = dict(
        body=body,
        signature=sign(read_key(), "usage", body),
        reason="Publish the verified two-rank allocation observations",
    )
    receipt = client.upload_serving_usage(
        deployment_id, payload, body["sequence"] - 1, "usage-" + draft["body_hash"]
    )
    if (
        receipt["group_id"] != group_id
        or receipt["sequence"] != body["sequence"]
        or receipt["body_hash"] != draft["body_hash"]
    ):
        raise ValueError("Unexpected usage receipt")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("deployment", "group", "lws", "source"):
        parser.add_argument("--" + field, type=UUID, required=True)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--ca-sha256", required=True)
    args = parser.parse_args()

    origin = urlsplit(args.origin)
    if (
        origin.scheme != "https"
        or not origin.hostname
        or origin.username is not None
        or origin.password is not None
        or origin.path
        or origin.query
        or origin.fragment
    ):
        parser.error("Expected an HTTPS API origin")
    # Each Job mounts exactly these three files from its scoped, read-only Secret.
    mount = (Path("/run/usage-publisher") / "..data").resolve(strict=True)
    trust = pinned_context(mount / "ca.pem", args.ca_sha256)
    with Client(args.origin, (mount / "token").read_text().strip(), verify=trust) as client:
        result = publish_once(
            client,
            str(args.deployment),
            str(args.group),
            str(args.lws),
            str(args.source),
            lambda: (mount / "key").read_text().strip(),
        )
    print(
        json.dumps(
            {
                k: result[k]
                for k in ("group_id", "sequence", "body_hash", "reason_codes")
                if k in result
            }
        )
    )


if __name__ == "__main__":
    main()
