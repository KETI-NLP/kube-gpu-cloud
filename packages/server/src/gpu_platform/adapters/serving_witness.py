"""Challenge-bound live witness with graph and current authority checks on both sides of I/O."""

import copy
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.serving_witness import verify

from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.serving_catalog import object_json
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_acceptance import EngineConfiguration
from gpu_platform.domain.serving_witness import WitnessAuthority, WitnessEnvelope, WitnessRoot


class FileWitnessAuthority:
    """Explicit operator trust root, never an API enrollment or capability auto-discovery.

    Replacing/removing the root invalidates existing instances. Rotation needs a reviewed
    new instance; reconciling external latest epochs before restart is still mandatory.
    """

    def __init__(self, path):
        self.path = Path(path)
        if not self.path.is_absolute():
            raise ValueError("absolute witness authority path required")
        self._raw = private_read(self.path, 16384)
        self._root = WitnessRoot.model_validate(object_json(self._raw))
        self._lock = Lock()
        self._invalidated = False

    def __call__(self):
        with self._lock:
            if self._invalidated:
                raise ValueError("authority invalidated; reviewed restart required")
            try:
                if private_read(self.path, 16384) != self._raw:
                    raise ValueError("authority changed; reviewed restart required")
                if self._root.authority.valid_until <= datetime.now(UTC):
                    raise ValueError("authority expired")
            except Exception:
                self._invalidated = True
                raise
            return self._root.authority.model_dump(mode="json")

    def review(self):
        authority = self()
        return {
            "status": "TrustRootConfigured",
            "source_id": authority["source_id"],
            "epoch": authority["epoch"],
            "profile_id": authority["profile_id"],
            "configuration_sha256": authority["configuration_sha256"],
            "valid_until": authority["valid_until"],
            "runtime_measurement_verified": False,
            "launch_authority": False,
        }


class IndependentServingWitness:
    """FileBackendCatalog callback. All graph/attestor I/O runs outside DB transactions.

    graph is ServingGraphReader; attest(challenge) is a separately accepted observer that
    measures actual loaded model bytes and rank/container identity. Echoing the challenge
    or signing /models output is NOT an implementation of that port. No such observer is
    enabled by default. Injected ports must bound their own I/O and have separate credentials.
    """

    def __init__(self, graph, attest, current):
        if not all(callable(port) for port in (graph, attest, current)):
            raise ValueError("independent graph, runtime observer and authority required")
        self.graph, self.attest, self.current = graph, attest, current

    def __call__(self, configuration, group):
        try:
            return self.read(configuration, group)
        except Exception:
            raise Problem(
                "ServingEngineUnverified",
                503,
                "현재 모델·두 rank·독립 관측 권한을 확인할 수 없습니다.",
            ) from None

    def read(self, configuration, group):
        started, tick = datetime.now(UTC), time.monotonic()
        c = EngineConfiguration.model_validate(configuration)
        configuration = c.model_dump(mode="json")
        config_sha = digest(configuration)
        authority = WitnessAuthority.model_validate(self.current())
        if (
            authority.profile_id != c.profile_id
            or authority.configuration_sha256 != config_sha
            or authority.valid_until <= started
            or group["deadline"] <= started
        ):
            raise ValueError("authority/configuration expired or mismatched")
        before = self.graph(copy.deepcopy(configuration), copy.deepcopy(group))
        # Snapshot before passing a challenge to external code: callbacks cannot mutate scope.
        graph_sha = digest(before)
        challenge = {
            "contract": "serving-live-challenge-v1",
            "nonce": secrets.token_hex(32),
            "configuration_sha256": config_sha,
            "graph_sha256": graph_sha,
        }
        raw = self.attest(copy.deepcopy(challenge))
        if len(canonical(raw)) > 16384:
            raise ValueError("witness too large")
        envelope = WitnessEnvelope.model_validate(raw)
        verify(authority.public_key, raw["body"], envelope.signature)
        body = envelope.body
        now = datetime.now(UTC)
        if (
            body.source_id != authority.source_id
            or body.epoch != authority.epoch
            or body.nonce != challenge["nonce"]
            or body.configuration_sha256 != config_sha
            or body.graph_sha256 != graph_sha
            or not started <= body.observed_at <= now
            or [rank.rank for rank in body.ranks] != [0, 1]
            or [r.model_dump(mode="json", exclude={"model_sha256"}) for r in body.ranks]
            != before["ranks"]
            or any(r.model_sha256 != c.model_sha256 for r in body.ranks)
        ):
            raise ValueError("runtime witness mismatch")
        after = self.graph(copy.deepcopy(configuration), copy.deepcopy(group))
        final = datetime.now(UTC)
        if (
            digest(after) != graph_sha
            or WitnessAuthority.model_validate(self.current()) != authority
            or final >= authority.valid_until
            or final >= group["deadline"]
            or not 0 <= (final - started).total_seconds() <= 5
            or not 0 <= time.monotonic() - tick <= 5
        ):
            raise ValueError("graph/authority/deadline changed during observation")
        return {
            "group_id": str(c.group_id),
            "lws_uid": str(c.lws_uid),
            "pod_uids": sorted(str(r.pod_uid) for r in body.ranks),
            "model": c.model,
            # Preserve independent measurement time; do not renew stale testimony locally.
            "observed_at": body.observed_at.isoformat(),
        }
