"""Operator-composed measurement assembly and verification; no network service by default.

read_rank must authenticate a separately accepted engine hook and independently bind its
container/process identity. CPU tests exercise that port, not an operational trust claim.
"""

import copy
import secrets
import time
from datetime import UTC, datetime

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.tensor_witness import verify

from gpu_platform.domain.tensor_measurement import (
    MeasuredRank,
    MeasurementBody,
    MeasurementChallenge,
    MeasurementEnvelope,
    MeasurementPolicy,
)


def challenge_for(policy):
    policy = MeasurementPolicy.model_validate(policy)
    return MeasurementChallenge(
        contract="serving-tensor-challenge-v2",
        nonce=secrets.token_hex(32),
        configuration_sha256=policy.configuration_sha256,
        graph_sha256=policy.graph_sha256,
        layout_sha256=digest(policy.layout.model_dump(mode="json")),
    )


def check_challenge(policy, challenge):
    if (
        challenge.configuration_sha256 != policy.configuration_sha256
        or challenge.graph_sha256 != policy.graph_sha256
        or challenge.layout_sha256 != digest(policy.layout.model_dump(mode="json"))
        or datetime.now(UTC) >= policy.valid_until
    ):
        raise ValueError("measurement context expired or changed")


def check_ranks(policy, ranks):
    if len(ranks) != len(policy.identities):
        raise ValueError("incomplete measurement")
    for measured, identity, expected in zip(
        ranks, policy.identities, policy.layout.ranks, strict=True
    ):
        if (
            measured.model_dump(exclude={"tensors"}) != identity.model_dump()
            or measured.tensors != expected.tensors
        ):
            raise ValueError("loaded bytes, rank identity or generation mismatch")


class TensorMeasurementObserver:
    def __init__(self, current, read_rank, signer):
        self.current, self.read_rank, self.signer = current, read_rank, signer

    def __call__(self, raw_challenge):
        started = time.monotonic()
        policy = MeasurementPolicy.model_validate(self.current())
        challenge = MeasurementChallenge.model_validate(raw_challenge)
        check_challenge(policy, challenge)
        # Do not send expected hashes to the worker hook: it must read actual bytes.
        ranks = tuple(
            MeasuredRank.model_validate(
                self.read_rank(identity.model_dump(mode="json"), challenge.model_dump(mode="json"))
            )
            for identity in policy.identities
        )
        check_ranks(policy, ranks)
        # Reobserve after all ranks have replied, detecting reloads while another rank
        # was being measured. A real engine still needs a lease through request dispatch.
        for identity, before in zip(policy.identities, ranks, strict=True):
            after = MeasuredRank.model_validate(
                self.read_rank(identity.model_dump(mode="json"), challenge.model_dump(mode="json"))
            )
            if after != before:
                raise ValueError("rank changed during group measurement")
        body = MeasurementBody(
            contract="serving-tensor-witness-v2",
            source_id=policy.source_id,
            epoch=policy.epoch,
            challenge=challenge,
            observed_at=datetime.now(UTC),
            ranks=ranks,
        ).model_dump(mode="json")
        if len(canonical(body)) > 2**20 - 256:
            raise ValueError("measurement body too large")
        signature = self.signer(copy.deepcopy(body))
        verify(policy.public_key, body, signature)
        if MeasurementPolicy.model_validate(self.current()) != policy:
            raise ValueError("measurement authority changed")
        check_challenge(policy, challenge)
        if time.monotonic() - started > 5:
            raise TimeoutError("measurement exceeded freshness window")
        return MeasurementEnvelope.model_validate(
            {"body": body, "signature": signature}
        ).model_dump(mode="json")


class TensorMeasurementVerifier:
    def __init__(self, current, observe):
        self.current, self.observe = current, observe

    def __call__(self):
        started, tick = datetime.now(UTC), time.monotonic()
        policy = MeasurementPolicy.model_validate(self.current())
        challenge = challenge_for(policy)
        check_challenge(policy, challenge)
        raw = self.observe(challenge.model_dump(mode="json"))
        if len(canonical(raw)) > 2**20:
            raise ValueError("measurement response too large")
        envelope = MeasurementEnvelope.model_validate(raw)
        verify(policy.public_key, raw["body"], envelope.signature)
        body = envelope.body
        now = datetime.now(UTC)
        if (
            body.source_id != policy.source_id
            or body.epoch != policy.epoch
            or body.challenge != challenge
            or not started <= body.observed_at <= now
            or not 0 <= (now - started).total_seconds() <= 5
            or not 0 <= time.monotonic() - tick <= 5
        ):
            raise ValueError("stale or mismatched measurement")
        check_ranks(policy, body.ranks)
        if MeasurementPolicy.model_validate(self.current()) != policy:
            raise ValueError("measurement policy changed")
        check_challenge(policy, challenge)
        if not 0 <= time.monotonic() - tick <= 5:
            raise TimeoutError("measurement authority recheck exceeded deadline")
        return envelope
