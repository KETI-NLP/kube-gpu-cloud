"""Immutable central preparation data; not member enrollment/native authority."""

from dataclasses import dataclass

from gpu_platform_evidence import canonical

from gpu_platform_agent.strict_json import decode_json


@dataclass(frozen=True, repr=False)
class PreparedRuntimeMember:
    target_sha256: str
    member_json: str

    def __repr__(self):
        return "PreparedRuntimeMember()"  # Never private template argv/env values.

    def record(self):
        return decode_json(self.member_json.encode(), "original member preparation")

    @classmethod
    def from_response(cls, target, result):
        from gpu_platform_agent.runtime_permission_reader import check

        check(result["target_sha256"] == target.sha256)
        member = result["member"]
        check(member["namespace"] == target.binding.namespace.model_dump(mode="json"))
        check(member["node"] == target.binding.nodes[target.rank].model_dump(mode="json"))
        runtime = target.binding.runtime_class
        check(member["runtime_class"] == (runtime.model_dump(mode="json") if runtime else None))
        return cls(target.sha256, canonical(member).decode())
