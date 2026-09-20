"""Operator-owned two-rank references; shared claims require multi-node access."""

from pydantic import Field, model_validator

from gpu_platform_contracts.planning import DraftError
from gpu_platform_contracts.user_cpu import ApprovedSecret, ApprovedStorage, UserCpuReferences
from gpu_platform_contracts.workloads import Contract, SecretReference


class UserTrainingReferences(Contract):
    storage: tuple[ApprovedStorage, ...] = Field(default=(), max_length=512)
    secrets: tuple[ApprovedSecret, ...] = Field(default=(), max_length=256)

    @model_validator(mode="after")
    def consistent(self):
        ids = {r.storage_id for r in self.storage}
        if len(self.storage) != 2 * len(ids) or {(r.rank, r.storage_id) for r in self.storage} != {
            (rank, identity) for rank in (0, 1) for identity in ids
        }:
            raise ValueError("complete unique two-rank storage mappings required")
        for rank in (0, 1):
            UserCpuReferences(
                storage=tuple(
                    r.model_copy(update={"rank": 0}) for r in self.storage if r.rank == rank
                ),
                secrets=self.secrets,
            )
        # Names and UIDs must each identify one logical mapping across ranks.
        seen: dict[tuple, tuple] = {}
        claims: dict[str, list[ApprovedStorage]] = {}
        for r in self.storage:
            if r.access_mode == "ReadOnlyMany" and r.writable:
                raise ValueError("read-only storage cannot grant writes")
            identity = (r.storage_id, r.claim, r.volume, r.access_mode)
            for kind, obj in (("claim", r.claim), ("volume", r.volume)):
                for field in ("name", "uid"):
                    key = (kind, field, getattr(obj, field))
                    if seen.setdefault(key, identity) != identity:
                        raise ValueError("conflicting physical reference mapping")
            claims.setdefault(r.claim.name, []).append(r)
        for refs in claims.values():
            if len(refs) > 1 and refs[0].access_mode not in {"ReadOnlyMany", "ReadWriteMany"}:
                raise ValueError("shared claim requires multi-node access mode")
        for secret in self.secrets:
            if len(set(secret.keys)) != len(secret.keys):
                raise ValueError("duplicate secret key grant")
            for secret_key in secret.keys:
                SecretReference(
                    secret_id=secret.secret_id, key=secret_key, environment_name="REFERENCE_CHECK"
                )
        return self

    def grants(self):
        ids = sorted({r.storage_id for r in self.storage})
        return {
            "storage_grants": [
                {
                    "storage_id": identity,
                    "writable": all(r.writable for r in self.storage if r.storage_id == identity),
                }
                for identity in ids
            ],
            "secret_grants": [{"secret_id": r.secret_id, "keys": r.keys} for r in self.secrets],
        }

    def resolve(self, spec):
        storage = {(r.rank, r.storage_id): r for r in self.storage}
        secrets = {r.secret_id: r for r in self.secrets}
        if any(
            (rank, ref.storage_id) not in storage
            or (not ref.read_only and not storage[rank, ref.storage_id].writable)
            for ref in spec.storage_refs
            for rank in (0, 1)
        ) or any(
            ref.secret_id not in secrets or ref.key not in secrets[ref.secret_id].keys
            for ref in spec.secret_refs
        ):
            raise DraftError("UserTrainingReferenceUnavailable", ("references",))
        return {
            "storage": [
                storage[rank, identity].model_dump(mode="json", exclude={"writable"})
                for identity in sorted({r.storage_id for r in spec.storage_refs})
                for rank in (0, 1)
            ],
            "secrets": [
                secrets[identity].model_dump(mode="json", exclude={"keys"})
                for identity in sorted({r.secret_id for r in spec.secret_refs})
            ],
        }
