"""Bind declared LWS program semantics to original native custody, not admission.

Trusted provisioning still verifies image/rootfs, Secret values and mount content.
This record contains intent/references, never resolved Secret values or authority.
The existing runtime guard, source, deadline and accounting remain mandatory.
"""

import hashlib
from dataclasses import asdict, dataclass

from gpu_platform_contracts.planning import revision_document
from gpu_platform_contracts.runtime_program import program_intent_sha256
from gpu_platform_contracts.serving_command import (
    WATCHDOG_SHA256,
    user_argv,
    watchdog_argv,
    watchdog_source,
)
from gpu_platform_contracts.serving_gateway import TLS_ROOT, DNSName
from gpu_platform_contracts.user_serving import UserServingDraft
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha
from pydantic import TypeAdapter

from gpu_platform_agent.runtime_device_plugin_environment import CONTROLS, controls
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json

PROFILE = "runtime-user-lws-program/v1"
TLS_PATHS = {
    "GPU_PLATFORM_TLS_CERT": TLS_ROOT + "/tls.crt",
    "GPU_PLATFORM_TLS_KEY": TLS_ROOT + "/tls.key",
    "GPU_PLATFORM_TLS_CA": TLS_ROOT + "/ca.crt",
}
TLS_NAMES = frozenset(TLS_PATHS) | {"GPU_PLATFORM_TLS_SERVER_NAME"}
RUNTIME_ENV = (
    frozenset({"PATH", "HOME", "LANG", "LWS_LEADER_ADDRESS", "LWS_WORKER_INDEX", "LWS_GROUP_SIZE"})
    | CONTROLS
    | TLS_NAMES
)


class RuntimeProgramError(ValueError):
    def __init__(self):
        super().__init__("RuntimeUserProgramRejected")


def check(value):
    if not value:
        raise RuntimeProgramError()


def leader_tls_environment(server_name):
    """Closed compiler-compatible literals only; no Secret values or authority."""
    return TLS_PATHS | {
        "GPU_PLATFORM_TLS_SERVER_NAME": TypeAdapter(DNSName).validate_python(server_name)
    }


def tls_environment(environment, rank):
    """All four fixed leader literals or none; worker/partial/path drift denied."""
    selected = {k: v for k, v in environment.items() if k in TLS_NAMES}
    if selected:
        check(type(rank) is int and rank == 0 and selected.keys() == TLS_NAMES)
        check(selected == leader_tls_environment(selected["GPU_PLATFORM_TLS_SERVER_NAME"]))
    return selected


def leader_tls_mount(pod_uid):
    """Deterministic same-Pod volume path, not a file/content/native approval."""
    from gpu_platform_evidence.node_observation import uuid

    uuid(pod_uid)
    return dict(
        destination=TLS_ROOT,
        type="bind",
        source="/var/lib/kubelet/pods/" + pod_uid + "/volumes/kubernetes.io~secret/serving-tls",
        options=["bind", "nosuid", "nodev", "ro"],
    )


def tls_mounts(mounts, target, enabled):
    expected = leader_tls_mount(target.pod_uid)
    selected = []
    for mount in mounts:
        # Unrelated mount source completeness belongs to the existing GPUSpec
        # gate. This layer checks only reserved TLS paths; an incomplete TLS
        # mount still cannot equal the exact same-Pod read-only declaration.
        destination, source = mount["destination"], mount.get("source", "")
        if (
            destination == TLS_ROOT
            or destination.startswith(TLS_ROOT + "/")
            or source == expected["source"]
            or source.startswith(expected["source"] + "/")
        ):
            check(enabled and mount == expected)
            selected.append(mount)
    check(len(selected) == int(enabled))


@dataclass(frozen=True)
class ServingProgram:
    binding_sha256: str
    rank: int
    draft_json: str
    options_sha256: str
    runtime_environment_json: str
    watchdog_sha256: str | None = None

    def __post_init__(self):
        try:
            if self.watchdog_sha256 is not None:
                check(self.watchdog_sha256 == WATCHDOG_SHA256)
                watchdog_source()
            sha(self.binding_sha256)
            sha(self.options_sha256)
            check(type(self.rank) is int and self.rank in {0, 1})
            check(type(self.draft_json) is str and len(self.draft_json.encode()) <= 524288)
            draft = UserServingDraft.model_validate(decode_json(self.draft_json.encode(), PROFILE))
            check(canonical(draft.model_dump(mode="json")).decode() == self.draft_json)
            check(digest(draft.options.model_dump(mode="json")) == self.options_sha256)
            check(
                type(self.runtime_environment_json) is str
                and len(self.runtime_environment_json.encode()) <= 32768
            )
            env = decode_json(self.runtime_environment_json.encode(), PROFILE)
            check(type(env) is dict and canonical(env).decode() == self.runtime_environment_json)
            check(env.keys() <= RUNTIME_ENV)
            tls_environment(env, self.rank)
            controls(env)  # Trusted pre-request manager literals, not incoming injection.
            check(
                all(
                    type(v) is str and "\x00" not in v and len(v.encode()) <= 8192
                    for v in env.values()
                )
            )
            names = {e.name for e in draft.spec.environment} | {
                e.environment_name for e in draft.spec.secret_refs
            }
            check(not names & env.keys())
            check(
                env.get("LWS_WORKER_INDEX") == str(self.rank) and env.get("LWS_GROUP_SIZE") == "2"
            )
        except Exception:
            raise RuntimeProgramError() from None

    @property
    def draft(self):
        # Return a fresh model: Pydantic frozen models can contain mutable values.
        return UserServingDraft.model_validate_json(self.draft_json)

    @property
    def sha256(self):
        return digest(self.record())

    def intent_sha256(self, target):
        self.binding(target)
        return program_intent_sha256(self.draft, target.binding, target.rank)

    def record(self):
        value = asdict(self)
        if self.watchdog_sha256 is None:
            del value["watchdog_sha256"]
        return value | {"profile": PROFILE}

    @classmethod
    def from_record(cls, value):
        try:
            names = {"profile", *cls.__dataclass_fields__} - {"watchdog_sha256"}
            check(type(value) is dict and set(value) in (names, names | {"watchdog_sha256"}))
            check("watchdog_sha256" not in value or value["watchdog_sha256"] is not None)
            check(value["profile"] == PROFILE)
            return cls(**{k: v for k, v in value.items() if k != "profile"})
        except Exception:
            raise RuntimeProgramError() from None

    @classmethod
    def prepare(cls, target, draft, *, options_sha256, runtime_environment):
        """Use trusted original draft/options and runtime env, never caller argv.

        options_sha256 is the original centrally approved serving-plan digest;
        a self-consistent new draft alone cannot select another worker command.
        Secret values are resolved separately by the trusted image/OCI provisioner.
        """
        try:
            check(type(target) is RuntimeTarget)
            d = UserServingDraft.model_validate(draft)
            result = cls(
                digest(target.binding.model_dump(mode="json")),
                target.rank,
                canonical(d.model_dump(mode="json")).decode(),
                options_sha256,
                canonical(runtime_environment).decode(),
                WATCHDOG_SHA256 if target.binding.runtime_class is not None else None,
            )
            result.binding(target)
            return result
        except Exception:
            raise RuntimeProgramError() from None

    def binding(self, target):
        try:
            check(type(target) is RuntimeTarget and target.rank == self.rank)
            b, s = target.binding, self.draft.spec
            check(self.watchdog_sha256 is None or b.runtime_class is not None)
            check(digest(b.model_dump(mode="json")) == self.binding_sha256)
            revision = hashlib.sha256(
                b"gpu-platform:user-workload:v1\x00" + canonical(revision_document(s))
            ).hexdigest()
            check(revision == b.revision_sha256)
            check(b.gpu_class == s.resources.gpu_class and b.network.profile == s.network_profile)
            check(
                {(r.rank, r.storage_id) for r in b.storage}
                == {(n.rank, r.storage_id) for n in b.nodes for r in s.storage_refs}
            )
            check({r.secret_id for r in b.secrets} == {r.secret_id for r in s.secret_refs})
            return next(
                i.reference for i in s.images if i.architecture == b.nodes[self.rank].architecture
            )
        except Exception:
            raise RuntimeProgramError() from None

    def command(self, target):
        self.binding(target)
        return (
            user_argv(self.draft, self.rank)
            if self.watchdog_sha256 is None
            else watchdog_argv(self.draft, target.binding, self.rank)
        )

    def spec(self, body, target):
        """Validate original OCI process/limits; annotations do not prove unpack.

        No shell/Kubernetes expansion of $ or empty arguments. Secret names must
        be exact; their values require trusted resolution before the original
        OCI hash is pinned. This check does not authenticate arbitrary values.
        """
        try:
            self.binding(target)
            s, process = self.draft.spec, body["process"]
            check(type(process["args"]) is list and process["args"] == self.command(target))
            check(process["cwd"] == s.working_directory)
            env = process["env"]
            check(
                type(env) is list
                and len(env) <= 256
                and sum(len(v.encode()) for v in env) <= 131072
            )
            values = {}
            for item in env:
                check(type(item) is str and "=" in item and "\x00" not in item)
                name, value = item.split("=", 1)
                check(name not in values)
                values[name] = value
            literals = {e.name: e.value for e in s.environment} | decode_json(
                self.runtime_environment_json.encode(), PROFILE
            )
            secret_names = {r.environment_name for r in s.secret_refs}
            check(values.keys() == literals.keys() | secret_names)
            check(all(values[n] == v for n, v in literals.items()))
            resources = body["linux"]["resources"]
            check(type(resources) is dict and resources.keys() <= {"cpu", "memory", "devices"})
            cpu, memory = resources["cpu"], resources["memory"]
            check(type(cpu) is dict and set(cpu) == {"period", "quota"})
            check(
                all(type(v) is int for v in cpu.values())
                and cpu == {"period": 100000, "quota": s.resources.cpu_millicores_per_node * 100}
            )
            check(type(memory) is dict and set(memory) == {"limit"})
            check(
                type(memory["limit"]) is int
                and memory["limit"] == s.resources.memory_bytes_per_node
            )
            mounts = {m["destination"]: m for m in body["mounts"]}
            check(len(mounts) == len(body["mounts"]))
            tls_mounts(body["mounts"], target, bool(tls_environment(literals, self.rank)))
            for ref in s.storage_refs:
                m = mounts[ref.mount_path]
                check(m["type"] == "bind" and "nodev" in m["options"] and "nosuid" in m["options"])
                check(
                    ("ro" in m["options"]) == ref.read_only
                    and ("rw" in m["options"]) == (not ref.read_only)
                )
        except Exception:
            raise RuntimeProgramError() from None
