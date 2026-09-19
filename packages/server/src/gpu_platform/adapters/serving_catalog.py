"""Bounded local verification; TLS clients are constructed before any database transaction."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import digest
from gpu_platform_evidence.serving_acceptance import verify

from gpu_platform.adapters.completion_backend import PinnedCompletionBackend
from gpu_platform.adapters.object_provider import private_read
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_acceptance import AcceptanceBundle, CatalogConfiguration
from gpu_platform.domain.serving_backends import (
    INVOCATION_AUDIENCE,
    BackendDescriptor,
    ResolvedBackend,
)

MAX_FILE = 2**20


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def object_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique)


class AcceptanceFiles:
    """An operator-controlled root, never a user-uploaded catalog or trust-on-first-use key.

    A restart is required for changes. Replacing the root (including trust epoch or approved
    bundle digest) invalidates this instance. Anti-rollback across restarts needs external
    operator/secret-store reconciliation; a local backup is not such an authority.
    """

    def __init__(self, config_file):
        self.path = Path(config_file)
        if not self.path.is_absolute():
            raise ValueError("absolute catalog path required")
        self._raw = private_read(self.path, MAX_FILE)
        self._config = CatalogConfiguration.model_validate(object_json(self._raw))

    @property
    def profile_ids(self):
        return tuple(str(p.configuration.profile_id) for p in self._config.profiles)

    def check(self, profile_id, group=None):
        if private_read(self.path, MAX_FILE) != self._raw:
            raise ValueError("catalog root changed; reviewed restart required")
        profile = next(
            (p for p in self._config.profiles if str(p.configuration.profile_id) == profile_id),
            None,
        )
        if profile is None:
            raise ValueError("unknown catalog profile")
        c = profile.configuration
        raw = private_read(profile.bundle_file, MAX_FILE)
        if sha(raw) != profile.acceptance_sha256:
            raise ValueError("unapproved acceptance bundle")
        value = object_json(raw)
        bundle = AcceptanceBundle.model_validate(value)
        authority = self._config.authority
        body = bundle.body
        if body.issuer_id != authority.issuer_id or body.epoch != authority.epoch:
            raise ValueError("acceptance authority changed")
        # Verify the original JSON, not a coercion/normalization of a signed document.
        verify(authority.public_key, value["body"], bundle.signature)
        config_digest = digest(c.model_dump(mode="json"))
        if body.configuration_sha256 != config_digest:
            raise ValueError("acceptance configuration mismatch")
        now = datetime.now(UTC)
        if not body.completed_at <= now < body.expires_at or body.trial_id == c.group_id:
            raise ValueError("expired/future review or cleaned-up trial reused as live group")
        for name, expected in body.checks.items():
            if sha(private_read(profile.artifacts[name], MAX_FILE)) != expected:
                raise ValueError("acceptance artifact changed")
        ca = private_read(profile.ca_file, MAX_FILE, private=False)
        token = private_read(profile.token_file, 16384)
        if sha(ca) != c.ca_sha256 or sha(token) != c.credential_sha256:
            raise ValueError("engine CA or credential changed")
        text = token.decode("ascii").strip()
        if not text or any(not 33 <= ord(ch) <= 126 for ch in text):
            raise ValueError("invalid dedicated engine credential")
        if group is not None:
            binding = group["binding"]
            if (
                UUID(str(group["id"])) != c.group_id
                or UUID(str(group["lws_uid"])) != c.lws_uid
                or UUID(binding["cluster_uid"]) != c.cluster_uid
                or UUID(binding["namespace_uid"]) != c.namespace_uid
                or sorted(UUID(r["node_uid"]) for r in binding["ranks"]) != sorted(c.node_uids)
            ):
                raise ValueError("accepted runtime identity changed")
        descriptor = BackendDescriptor(
            **{
                k: getattr(c, k)
                for k in (
                    "profile_id",
                    "group_id",
                    "lws_uid",
                    "cluster_uid",
                    "namespace_uid",
                    "node_uids",
                    "credential_epoch",
                    "model",
                )
            },
            acceptance_sha256=profile.acceptance_sha256,
            configuration_sha256=config_digest,
            audience=INVOCATION_AUDIENCE,
        )
        return profile, descriptor, ca

    def review(self):
        profiles = []
        for profile_id in self.profile_ids:
            _, descriptor, _ = self.check(profile_id)
            profiles.append(descriptor.model_dump(mode="json"))
        return {
            "status": "LocalReviewVerified",
            "profiles": profiles,
            "live_witness_verified": False,
            "launch_authority": False,
        }


class _CheckedEngine:
    def __init__(self, files, profile_id, backend):
        self.files, self.profile_id, self.backend = files, profile_id, backend

    def witness(self, group):
        try:
            self.files.check(self.profile_id, group)
            result = self.backend.witness(group)
            self.files.check(self.profile_id, group)
            return result
        except Exception:
            raise Problem(
                "ServingEngineUnverified", 503, "현재 수용 근거와 두 rank 검증이 필요합니다."
            ) from None

    def complete(self, group, request_id, body, deadline):
        self.files.check(self.profile_id, group)
        result = self.backend.complete(group, request_id, body, deadline)
        self.files.check(self.profile_id, group)
        return result


class FileBackendCatalog:
    """Explicit trusted composition only; witness must verify model/ranks/full UID graph live.

    witness(configuration, group) runs outside transactions. It must use an independent
    reader, never infer acceptance from Ready or echo this catalog's signed metadata.
    IndependentServingWitness supplies graph/signature verification; an actually accepted
    independent runtime measurement provider is still required for production use.
    """

    def __init__(self, config_file, witness):
        if not callable(witness):
            raise ValueError("independent live witness provider required")
        self.files = AcceptanceFiles(config_file)
        self._engines: dict[str, _CheckedEngine] = {}
        self._closed = False
        try:
            for profile_id in self.files.profile_ids:
                profile, _, ca = self.files.check(profile_id)
                c = profile.configuration
                backend = PinnedCompletionBackend(
                    c.server,
                    profile.ca_file,
                    c.ca_sha256,
                    profile.token_file,
                    str(c.group_id),
                    str(c.lws_uid),
                    lambda group, config=c: witness(config.model_copy(deep=True), group),
                    token_sha256=c.credential_sha256,
                    ca_pem=ca,
                )
                self._engines[profile_id] = _CheckedEngine(self.files, profile_id, backend)
        except Exception:
            self.close()
            raise

    def resolve(self, profile_id, group):
        if self._closed:
            raise ValueError("closed catalog")
        _, descriptor, _ = self.files.check(profile_id, group)
        return ResolvedBackend(descriptor, self._engines[profile_id])

    def close(self):
        self._closed = True
        for engine in self._engines.values():
            engine.backend.close()
