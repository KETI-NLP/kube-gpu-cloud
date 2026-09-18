"""Shared signed sample envelope and replay. Profiles cannot authorize accounting/release."""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import node_observation as runtime
from gpu_platform_evidence.node_observation import ZERO, require, shape, uuid


class SampleContract:
    def __init__(self, kind, domain, scope, derive, runtime_sample, max_bytes):
        self.kind, self.domain = kind, domain
        self.scope, self.derive, self.runtime_sample = scope, derive, runtime_sample
        self.max_bytes = max_bytes

    def sign(self, key, body):
        return (
            Ed25519PrivateKey.from_private_bytes(bytes.fromhex(key))
            .sign(self.domain + canonical(body))
            .hex()
        )

    def validate(self, record, binding, key, epoch, sequence, previous_hash, previous_end=0):
        shape(record, "body signature raw")
        require(len(canonical(record)) <= self.max_bytes)
        body = record["body"]
        shape(
            body,
            "schema_version kind scope epoch sequence previous_hash observed_start_ns observed_end_ns raw_sha256 result accounting_eligible release_verified",
        )
        require(
            type(body["schema_version"]) is int
            and body["schema_version"] == 1
            and body["kind"] == self.kind
        )
        require(body["scope"] == binding and body["epoch"] == epoch)
        uuid(epoch)
        require(
            type(body["sequence"]) is int
            and body["sequence"] == sequence
            and body["previous_hash"] == previous_hash
        )
        require(
            all(
                type(body[k]) is int and 0 < body[k] < 2**63
                for k in ("observed_start_ns", "observed_end_ns")
            )
        )
        require(previous_end <= body["observed_start_ns"] <= body["observed_end_ns"])
        require(
            body["raw_sha256"] == digest(record["raw"])
            and body["result"] == self.derive(binding, record["raw"])
        )
        if record["raw"]["error"] is None:
            require(body["observed_end_ns"] - body["observed_start_ns"] <= 30 * 10**9)
            runtime_binding, runtime_raw = self.runtime_sample(binding, record["raw"])
            node = runtime.derive(runtime_binding, runtime_raw)
            for container in node["containers"]:
                require(
                    all(
                        container[k] is None or container[k] <= body["observed_end_ns"]
                        for k in ("created_ns", "started_ns", "finished_ns")
                    )
                )
        require(body["accounting_eligible"] is False and body["release_verified"] is False)
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
                bytes.fromhex(record["signature"]), self.domain + canonical(body)
            )
        except (InvalidSignature, ValueError, TypeError):
            raise ValueError("Invalid device observation signature") from None
        return digest({"body": body, "signature": record["signature"]})

    def verify_bundle(self, bundle, binding, trusted_key, *, expected_head=None):
        shape(bundle, "schema_version binding public_key epoch records")
        require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
        self.scope(binding)
        require(bundle["binding"] == binding and bundle["public_key"] == trusted_key)
        require(type(bundle["records"]) is list and 0 < len(bundle["records"]) <= 10000)
        head, end = ZERO, 0
        seen: set[str] = set()
        history = []
        for sequence, record in enumerate(bundle["records"], 1):
            head = self.validate(record, binding, trusted_key, bundle["epoch"], sequence, head, end)
            body = record["body"]
            end = body["observed_end_ns"]
            current = set(body["result"]["device_ids"])
            # History describes samples only. It never produces an occupied duration or release time.
            event = (
                "ObservationGap"
                if body["result"]["state"] == "Unknown"
                else "DevicesSeen"
                if current != seen
                else "DevicesSeenAgain"
            )
            history.append(
                {
                    "sequence": sequence,
                    "event": event,
                    "device_ids": sorted(current),
                    "observed_end_ns": end,
                }
            )
            seen = current if body["result"]["state"] != "Unknown" else set()
        if expected_head is not None:
            require(head == expected_head)
        return {
            "records": len(bundle["records"]),
            "head": head,
            "last_state": bundle["records"][-1]["body"]["result"]["state"],
            "history": history,
            "accounting_eligible": False,
            "release_verified": False,
        }
