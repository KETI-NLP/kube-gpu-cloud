"""First OCI/custody creation for a cooperating SOLE runtime creator.

Not a post-Create CRI hook: the installed provider must hold its original
allocation/creation lease around this call and suppress ordinary CRI execution.
Kubernetes reads and filesystem pins are input custody, never allocation/fence.
No default provider, key generation, adoption, installation or native execution.
Partial publication is retained, not overwritten or retried as a new execution.
"""

import base64
import fcntl
import hashlib
import os
import stat
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from gpu_platform_contracts.workload_bindings import SecretBinding
from gpu_platform_evidence import canonical
from gpu_platform_evidence.runtime_allocation import INTENT

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.gpu_device_spec import CAPS, NAMESPACES, GPUSpec
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_gpu_node import GPUNode
from gpu_platform_agent.runtime_handler import RuntimeHandler
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
    reference,
)
from gpu_platform_agent.runtime_program import ServingProgram

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_pod_mounts import OriginalPodMounts

from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    ScopedRunc,
    file_bytes,
    opened,
    path_parts,
    sealed_binary,
)
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget, aware, validate_current
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller


class ProvisionError(ValueError):
    def __init__(self):
        # Never include response bodies, values, OCI bytes or tokens.
        super().__init__("RuntimeInitialProvisionRejected")


def check(value):
    if not value:
        raise ProvisionError()


def object_at(api, path, kind, reference, namespace=None):
    value = api.request("GET", path)
    check(type(value) is dict and value.get("apiVersion") == "v1" and value.get("kind") == kind)
    meta = value["metadata"]
    check(meta["name"] == reference.name and meta["uid"] == str(reference.uid))
    check(meta.get("deletionTimestamp") is None)
    if namespace is not None:
        check(meta.get("namespace") == namespace)
    return value


def _resolved_secrets(api, namespace, refs):
    """Same exact bound UID/version/key reader for OCI and pre-store CRI."""
    values, objects = {}, {}
    for environment_name, bound, key in refs:
        identity = bound.object.name, str(bound.object.uid), bound.resource_version
        if identity not in objects:
            value = object_at(
                api,
                f"/api/v1/namespaces/{namespace}/secrets/{bound.object.name}",
                "Secret",
                bound.object,
                namespace,
            )
            check(value["metadata"]["resourceVersion"] == bound.resource_version)
            check(value.get("type") == "Opaque" and "stringData" not in value)
            objects[identity] = value
        data = objects[identity]["data"][key]
        check(type(data) is str and len(data) <= 10924)
        raw = base64.b64decode(data, validate=True)
        check(base64.b64encode(raw).decode() == data and len(raw) <= 8192)
        value = raw.decode("utf-8")
        check("\x00" not in value and environment_name not in values)
        values[environment_name] = value
    return values


def pod_literal(value):
    """Undo ONLY the existing compiler's literal $$ quoting, never expansion."""
    check(type(value) is str and "\x00" not in value)
    result = value.replace("$$", "$")
    check(result.replace("$", "$$") == value)
    return result


def resolved_member_environment(api, target, container):
    """Existing bound Secret reader for a graph-verified pre-CID Pod only.

    Callers must first verify the original central template/actual Pod graph.
    No unbound name/key discovery, envFrom, fieldRef, shell or recursive expansion.
    Values are comparison-only memory, not output, a record or new authority.
    """
    try:
        namespace = target.binding.namespace.name
        object_at(api, "/api/v1/namespaces/" + namespace, "Namespace", target.binding.namespace)
        bindings: dict[str, SecretBinding] = {}
        for bound in target.binding.secrets:
            if bound.object.name in bindings:
                check(bindings[bound.object.name] == bound)
            bindings[bound.object.name] = bound
        values, refs, names = {}, [], set()
        check(not container.get("envFrom"))
        for item in container.get("env", []):
            key = item["name"]
            check(type(key) is str and key and key not in names)
            names.add(key)
            if "valueFrom" not in item:
                check(set(item) <= {"name", "value"})
                values[key] = pod_literal(item.get("value", ""))
            else:
                check(set(item) == {"name", "valueFrom"})
                check(set(item["valueFrom"]) == {"secretKeyRef"})
                ref = item["valueFrom"]["secretKeyRef"]
                check(set(ref) == {"name", "key", "optional"} and ref["optional"] is False)
                refs.append((key, bindings[ref["name"]], ref["key"]))
        values.update(_resolved_secrets(api, namespace, refs))
        check(
            len(values) <= 256
            and sum(len(k) + len(v.encode()) + 1 for k, v in values.items()) <= 131072
        )
        return values
    except Exception:
        raise ProvisionError() from None


def resolved_environment(api, target, program):
    """Read only exact bound objects/keys; pin UID AND resourceVersion.

    Secret values only enter the original private config.json, not a record.
    Empty UTF-8 values are legal; malformed base64, NUL and unbounded values fail.
    The injected transport must already be scoped to the original cluster/TLS.
    """
    try:
        program.binding(target)
        namespace = target.binding.namespace.name
        object_at(api, "/api/v1/namespaces/" + namespace, "Namespace", target.binding.namespace)
        draft = program.draft
        values = {e.name: e.value for e in draft.spec.environment}
        values.update(decode_json(program.runtime_environment_json.encode(), "runtime env"))
        bindings = {s.secret_id: s for s in target.binding.secrets}
        resolved = _resolved_secrets(
            api,
            namespace,
            [
                (ref.environment_name, bindings[ref.secret_id], ref.key)
                for ref in draft.spec.secret_refs
            ],
        )
        check(not values.keys() & resolved.keys())
        values.update(resolved)
        result = [f"{name}={values[name]}" for name in sorted(values)]
        check(len(result) <= 256 and sum(len(v.encode()) for v in result) <= 131072)
        return result
    except Exception:
        raise ProvisionError() from None


def storage_current(api, target):
    """Bound PVC/PV reference checks, not proof of mount contents or exclusivity."""
    namespace = target.binding.namespace.name
    for s in target.binding.storage:
        if s.rank != target.rank:
            continue
        claim = object_at(
            api,
            f"/api/v1/namespaces/{namespace}/persistentvolumeclaims/{s.claim.name}",
            "PersistentVolumeClaim",
            s.claim,
            namespace,
        )
        volume = object_at(
            api, "/api/v1/persistentvolumes/" + s.volume.name, "PersistentVolume", s.volume
        )
        check(claim["status"]["phase"] == volume["status"]["phase"] == "Bound")
        check(claim["spec"]["volumeName"] == s.volume.name)
        check(
            s.access_mode in claim["spec"]["accessModes"]
            and s.access_mode in volume["spec"]["accessModes"]
        )
        ref = volume["spec"]["claimRef"]
        check(
            ref["name"] == s.claim.name
            and ref["uid"] == str(s.claim.uid)
            and ref["namespace"] == namespace
        )


def source_pin(path):
    parent, name = path.rsplit("/", 1)
    with opened(parent, directory=True) as fd:
        s = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if stat.S_ISCHR(s.st_mode):
            # Device identity is metadata only; never open GPU/default devices.
            check(s.st_uid == 0 and not s.st_mode & 0o6000)
            return (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode, s.st_rdev)
    with opened(path, directory=False) as fd:
        s = os.fstat(fd)
        check(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode))
        check(s.st_uid in {0, os.getuid()} and not s.st_mode & 0o022)
        return (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode, s.st_rdev)


def mount_source_pin(path, pod_mounts=None):
    if pod_mounts is None:
        return source_pin(path)
    from gpu_platform_agent.runtime_pod_mounts import OriginalPodMounts

    check(type(pod_mounts) is OriginalPodMounts)
    return pod_mounts.source_pin(path)


def network_pin(path):
    with opened(path, directory=False) as fd:
        # NS_GET_NSTYPE; a regular file/symlink/other namespace is not a netns.
        check(fcntl.ioctl(fd, 0xB703) == 0x40000000)  # CLONE_NEWNET
        s = os.fstat(fd)
        return (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode)


@dataclass(frozen=True)
class InitialBundle:
    target: RuntimeTarget
    plan: DeadlinePlan
    gpu_spec: GPUSpec
    directory: str
    directory_pin: DirectoryPin
    mount_pins: tuple
    net_pin: tuple
    api: object = field(repr=False, compare=False)
    pod_mounts: "OriginalPodMounts | None" = field(default=None, repr=False, compare=False)

    def current(self):
        """Initial provisioning only; restore must use original signed bootstrap.

        Ongoing managed mount/network custody belongs to the cooperating native
        current provider. Pins do not prove immutable contents or sole ownership.
        """
        try:
            if self.pod_mounts is not None:
                from gpu_platform_agent.runtime_pod_mounts import OriginalPodMounts

                check(type(self.pod_mounts) is OriginalPodMounts)
                self.pod_mounts.check(
                    self.target, decode_json(self.gpu_spec.mounts_json.encode(), "mounts")
                )
            with opened(self.directory, directory=True) as fd:
                self.directory_pin.matches(fd)
                leaf = os.open(
                    "config.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
                )
                try:
                    raw = file_bytes(leaf, 1048576)
                finally:
                    os.close(leaf)
            if self.pod_mounts is not None:
                check(decode_json(raw, "original Pod OCI")["hostname"] == self.pod_mounts.hostname)
            self.gpu_spec.spec(raw, self.target, bundle=self.directory)
            self.plan_check(raw)
            check(
                tuple((p, mount_source_pin(p, self.pod_mounts)) for p, _ in self.mount_pins)
                == self.mount_pins
            )
            check(network_pin(self.gpu_spec.network_namespace) == self.net_pin)
            storage_current(self.api, self.target)
            check(
                sorted(
                    decode_json(raw, "initial OCI")["process"]["env"],
                    key=lambda item: item.split("=", 1)[0],
                )
                == resolved_environment(self.api, self.target, self.gpu_spec.program)
            )
            return self
        except Exception:
            raise ProvisionError() from None

    def plan_check(self, raw):
        check(self.plan.target.sha256 == self.target.sha256 and not self.plan.diagnostic)
        OCIDeadline(self.plan, self.plan.anchor_group).spec(raw)
        if self.plan.gpu_managed:
            from gpu_platform_agent.runtime_gpu_fd_policy import inspect

            inspect(
                decode_json(raw, "managed GPU OCI"),
                self.target.binding.nodes[self.target.rank].architecture,
            )


def render_original_gpu_oci(target, approval, plan, environment, *, hostname=None):
    """Pure original producer bytes from independent policy, before publication.

    No incoming OCI/CDI template, host read/write, image unpack, current reader
    or native/allocation/fence grant. The original sole creator must separately
    authenticate the actual CID, lease/current/graph/image/CNI and environment.
    In particular, secret values remain unverified until existing current gates.
    Old restore/Owned paths must not call this as a new creation approval.
    """
    try:
        check(type(target) is RuntimeTarget and target.spec_sha256 == "0" * 64)
        check(type(approval) is GPUSpec and type(plan) is DeadlinePlan)
        check(not plan.diagnostic and plan.target.record() == target.record())
        check(approval.target_sha256 == target.sha256)
        check(approval.mapping.scope == target.scope)
        check(
            (approval.uid, approval.gid)
            == (target.binding.run_as_user, target.binding.run_as_group)
        )
        check(type(approval.program) is ServingProgram)
        check(type(approval.network_namespace) is str)
        check(type(environment) is list)
        # Detached containers, not aliases to operator/packet dictionaries.
        policy_before = canonical(approval.record())
        target_before = canonical(target.record())
        plan_before = plan.sha256
        mounts = decode_json(approval.mounts_json.encode(), "managed mounts")
        environment = decode_json(canonical(environment), "original environment")
        program, mapping = approval.program, approval.mapping
        spec = program.draft.spec
        selected = {"/dev/nvidia" + str(dict(mapping.gpus)[g]) for g in approval.devices} | {
            "/dev/nvidiactl",
            "/dev/nvidia-uvm",
        }
        body = {
            "ociVersion": "1.0.2",
            "root": {"path": approval.root, "readonly": True},
            "mounts": mounts,
            "process": {
                "terminal": False,
                "user": {"uid": target.binding.run_as_user, "gid": target.binding.run_as_group},
                "capabilities": {name: [] for name in sorted(CAPS)},
                "noNewPrivileges": True,
                "args": list(program.command(target)),
                "cwd": spec.working_directory,
                "env": environment,
            },
            "linux": {
                "rootfsPropagation": "private",
                "namespaces": [
                    {"type": n} | ({"path": approval.network_namespace} if n == "network" else {})
                    for n in sorted(NAMESPACES)
                ],
                "cgroupsPath": OCIDeadline(plan, plan.anchor_group).group,
                "devices": [
                    {
                        "path": n.path,
                        "type": "c",
                        "major": n.major,
                        "minor": n.minor,
                        "fileMode": 0o666,
                        "uid": 0,
                        "gid": 0,
                    }
                    for n in mapping.nodes
                    if n.path in selected
                ],
                "resources": {
                    "cpu": {
                        "period": 100000,
                        "quota": spec.resources.cpu_millicores_per_node * 100,
                    },
                    "memory": {"limit": spec.resources.memory_bytes_per_node},
                    "devices": [{"allow": False, "access": "rwm"}]
                    + [
                        {
                            "allow": True,
                            "type": "c",
                            "major": r.major,
                            "minor": r.minor,
                            "access": r.access,
                        }
                        for r in approval.policy.rules
                    ],
                },
            },
        }
        if plan.gpu_managed:
            from gpu_platform_agent.runtime_gpu_fd_policy import fd_export_policy

            body["linux"]["seccomp"] = fd_export_policy(
                target.binding.nodes[target.rank].architecture
            )
        if hostname is not None:
            from gpu_platform_agent.runtime_member_graph import name

            name(hostname)
            check(len(hostname) <= 63)
            body["hostname"] = hostname
        program.spec(body, target)  # No arbitrary CDI env/argv/resource adoption.
        raw = canonical(body)
        check(len(raw) <= 1048576)
        check(canonical(approval.record()) == policy_before)
        check(canonical(target.record()) == target_before and plan.sha256 == plan_before)
        return raw  # Metadata only; existing GPUSpec/native/current checks still mandatory.
    except Exception:
        raise ProvisionError() from None


def prepare_bundle(
    target,
    *,
    program,
    image,
    allocation,
    mapping,
    mounts,
    network_namespace,
    api,
    directory,
    anchor_sha256,
    gpu_managed=False,
):
    """Compile first config from approved inputs, without caller OCI/argv/env.

    The sole creator must hold its original allocation/creation lease. The zero
    spec digest denotes a NOT-YET-created target, never rebinding an old one.
    Explicit trusted managed mounts/netns are required; no automatic host mounts
    or network namespace creation. The leaf directory MUST NOT already exist.
    """
    try:
        check(type(target) is RuntimeTarget and target.spec_sha256 == "0" * 64)
        check(type(program) is ServingProgram and type(image) is ImageRootfs)
        check(type(network_namespace) is str)
        path_parts(network_namespace)
        path_parts(directory)
        check(
            not directory.startswith(image.root + "/")
            and directory != image.root
            and not image.root.startswith(directory + "/")
        )
        plan = DeadlinePlan(target, anchor_sha256, gpu_managed=gpu_managed)
        approval = GPUSpec.prepare(
            target,
            allocation,
            mapping,
            root=image.root,
            mounts=mounts,
            network_namespace=network_namespace,
            program=program,
            image=image,
        )
        # Snapshot caller-owned mutable data through the existing closed record.
        mounts = decode_json(approval.mounts_json.encode(), "managed mounts")
        pins = tuple((m["source"], source_pin(m["source"])) for m in mounts if m["type"] == "bind")
        net = network_pin(network_namespace)
        storage_current(api, target)
        raw = render_original_gpu_oci(
            target, approval, plan, resolved_environment(api, target, program)
        )
        final = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
        plan = replace(plan, target=final)
        check(plan.service == DeadlinePlan(target, anchor_sha256, gpu_managed=gpu_managed).service)
        approval = replace(approval, target_sha256=final.sha256)
        approval.spec(raw, final)
        parent, name = directory.rsplit("/", 1)
        parent_pin = DirectoryPin.capture(parent)
        with opened(parent, directory=True) as fd:
            parent_pin.matches(fd)
            # One winner; existing or uncertain partial publication is never adopted.
            os.mkdir(name, mode=0o700, dir_fd=fd)
            os.fsync(fd)
        pin = DirectoryPin.capture(directory)
        with opened(directory, directory=True) as fd:
            pin.matches(fd)
            leaf = os.open(
                "config.json",
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=fd,
            )
            try:
                with os.fdopen(leaf, "wb", closefd=False) as stream:
                    stream.write(raw)
                    stream.flush()
                    os.fsync(leaf)
                os.fsync(fd)
            finally:
                os.close(leaf)
        with opened(parent, directory=True) as fd:
            parent_pin.matches(fd)
        result = InitialBundle(final, plan, approval, directory, pin, pins, net, api)
        return result.current()
    except Exception:
        raise ProvisionError() from None


def claim_custody(directory, directory_pin, target, native, journal_directory, key_file):
    """Same one-shot ORIGINAL claim for GPU and CPU; never rollback/rebase.

    The caller holds its original sole-creation lease and checks current first.
    This immutable input receipt is not an operation journal or authority grant.
    """
    path_parts(str(journal_directory))
    claim = canonical(
        {
            "target_sha256": target.sha256,
            "custody_sha256": native.custody_sha256,
            "journal_directory": str(journal_directory),
            "key_file": key_file,
        }
    )
    with opened(directory, directory=True) as fd:
        directory_pin.matches(fd)
        leaf = os.open(
            "initial-custody.json",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=fd,
        )
        try:
            with os.fdopen(leaf, "wb", closefd=False) as stream:
                stream.write(claim)
                stream.flush()
                os.fsync(leaf)
            os.fsync(fd)
        finally:
            os.close(leaf)


def create_node(
    bundle,
    *,
    creation_lease,
    binary,
    binary_sha256,
    runtime_root,
    root_pin,
    journal_directory,
    key_file,
    current_reader,
    head_reader,
    os_reader=None,
    clock,
    cri=None,
    permission_remote=None,
    peer_sha256=None,
    original_shim=None,
    caller_scope=None,
):
    """Enter the ORIGINAL provider's sole-creation lease; no substitute lock.

    This provider-only callback must serialize original source, allocation,
    revocation and ordinary CRI creation. A no-op fixture is not live authority.
    Unknown/partial roots cannot be rebound. After success the provider must
    cooperate with the existing runtime journal lease for all native effects.
    """
    result = None
    try:
        check(type(bundle) is InitialBundle and callable(creation_lease))
        from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent

        if type(current_reader) is InstalledGPUCurrent:
            check(current_reader.creation_lease is creation_lease)
        with creation_lease(bundle.target):
            result = _create_node(
                bundle,
                binary=binary,
                binary_sha256=binary_sha256,
                runtime_root=runtime_root,
                root_pin=root_pin,
                journal_directory=journal_directory,
                key_file=key_file,
                current_reader=current_reader,
                head_reader=head_reader,
                os_reader=os_reader,
                clock=clock,
                cri=cri,
                permission_remote=permission_remote,
                peer_sha256=peer_sha256,
                original_shim=original_shim,
                caller_scope=caller_scope,
            )
        return result
    except Exception:
        if result is not None:
            result[0].handler.authority.close()
        raise ProvisionError() from None


def _create_node(
    bundle,
    *,
    binary,
    binary_sha256,
    runtime_root,
    root_pin,
    journal_directory,
    key_file,
    current_reader,
    head_reader,
    os_reader=None,
    clock,
    cri=None,
    permission_remote=None,
    peer_sha256=None,
    original_shim=None,
    caller_scope=None,
):
    """First original journal/bootstrap; never install/launch or restore/adopt.

    The explicit intent-v2 profile can retain custody before an allocation open.
    Legacy snapshot-v1 still requires its original current source/allocation.

    The real sole creator must still hold the allocation/creation lease and
    supply cooperating live permission, native ownership and mount/network
    custody. No bool/default-positive provider is manufactured by this factory.
    An error leaves original uncertain bytes in place. Recover original custody,
    do not call create_node again against another journal/container/generation.
    """
    authority = None
    try:
        check(type(bundle) is InitialBundle and callable(current_reader) and callable(clock))
        from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent

        installed_gpu = type(current_reader) is InstalledGPUCurrent
        if installed_gpu:
            check(bundle.plan.gpu_managed and original_shim is not None)
            check(os_reader is None)
            check(caller_scope is not None and cri is not None)
            approved = current_reader.installation
            approved.target_matches(bundle.target)
            check(
                (
                    binary,
                    binary_sha256,
                    runtime_root,
                    root_pin,
                    bundle.directory,
                    bundle.directory_pin,
                )
                == (
                    approved.binary,
                    approved.binary_sha256,
                    approved.root,
                    approved.root_pin,
                    approved.bundle,
                    approved.bundle_pin,
                )
            )
        # New pending allocation custody cannot omit current central admission.
        # Legacy snapshot callers keep their bytes/ports; supplying either new
        # input always requires the full typed pair, never a truthy callback.
        if bundle.target.allocation_binding_profile == INTENT or permission_remote is not None:
            from gpu_platform_evidence.node_observation import sha

            check(type(permission_remote) is RuntimePermissionRemote)
            sha(peer_sha256)
        else:
            check(peer_sha256 is None)
        if original_shim is not None:
            from gpu_platform_agent.runtime_cri_peer import ShimIdentity

            check(type(original_shim) is ShimIdentity and cri is not None)
            check(permission_remote is not None and peer_sha256 == original_shim.sha256)
            check(original_shim.boot_id == bundle.target.boot_id)
        if caller_scope is not None:
            from gpu_platform_agent.runtime_cri_peer import CRICallerScope

            check(type(caller_scope) is CRICallerScope)
            check(caller_scope.parent == original_shim and cri is not None)
            check(caller_scope.call.container_id == bundle.target.container_id)
            check(caller_scope.call.operation == "create")
            caller_scope()
        if cri is not None:
            from gpu_platform_contracts.serving_command import WATCHDOG_SHA256

            check(bundle.gpu_spec.program.watchdog_sha256 == WATCHDOG_SHA256)
        if installed_gpu:
            current_reader.original_view(original_shim)
            os_reader = current_reader.os_reader(bundle.plan)
        check(
            type(head_reader) is RuntimeAllocationHeadReader
            and head_reader.target_sha256 == bundle.target.sha256
        )
        bundle.current()
        check(os_reader.plan.sha256 == bundle.plan.sha256)
        image_root = bundle.gpu_spec.image.root
        check(
            runtime_root != image_root
            and not runtime_root.startswith(image_root + "/")
            and not image_root.startswith(runtime_root + "/")
        )
        with opened(runtime_root, directory=True) as fd:
            root_pin.matches(fd)
        with sealed_binary(binary, binary_sha256):
            pass  # Verify approved ELF, without executing it.
        began = aware(clock())

        def current():
            if caller_scope is not None:
                caller_scope()
            # Head lookup is not allocation permission. Re-read the cooperating
            # provider AFTER I/O; no installed deadline is claimed by preparation.
            if bundle.target.allocation_binding_profile != INTENT:
                head_reader.inspect(bundle.target)
            reader = current_reader if authority is None else authority.current_reader
            state = reader(bundle.target, "create")
            now = aware(clock())
            validate_current(state, bundle.target, launch=False, now=now)
            t = bundle.target
            check(state.scope == t.scope)
            if t.allocation_binding_profile != INTENT:
                check(state.allocation_current and not state.launch_fenced)
            # Intent preparation writes original private custody ONLY. No
            # units, device policy, native Create/Start or source fact here.
            # Their existing current allocation/head/deadline/fence gates are
            # unchanged and must pass after the real allocation is recorded.
            check(
                t.binding.issued_at
                <= began
                <= now
                < min(t.start_before, t.binding.expires_at, t.binding.deadline)
            )
            if caller_scope is not None:
                caller_scope()

        current()
        native = ScopedRunc(
            bundle.target,
            authority=object(),
            binary=binary,
            binary_sha256=binary_sha256,
            root=runtime_root,
            root_pin=root_pin,
            bundle=bundle.directory,
            bundle_pin=bundle.directory_pin,
            oci_deadline=OCIDeadline(bundle.plan, bundle.plan.anchor_group),
            gpu_spec=bundle.gpu_spec,
            cri=cri,
        )
        if permission_remote is not None:
            # First admission has no journal phase to replay yet. Use the SAME
            # endpoint/reference with the only possible first phase, BEFORE
            # writing the one-shot claim or creating the original journal.
            permission_remote.inspect(
                reference(bundle.target, native.custody_sha256, bundle.gpu_spec.program),
                "create",
                "NewAdmission",
            )
            current()  # Do not carry provider/boot/clock across central I/O.
        key = bootstrap.key_at(key_file)
        claim_custody(
            bundle.directory,
            bundle.directory_pin,
            bundle.target,
            native,
            journal_directory,
            key_file,
        )
        authority = RuntimeDispatchAuthority(
            journal_directory,
            bundle.target,
            native.custody_sha256,
            key,
            current_reader=current_reader,
            allocation_head_reader=head_reader,
            create=True,
        )
        native.authority = authority
        if installed_gpu:
            current_reader.bind(authority, native, bundle.plan)
            from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader

            OriginalNativeCurrentReader(authority, native, clock=clock)
        if permission_remote is not None:
            # Ongoing NewAdmission/Owned comes from the original history, not
            # the first-call phase. Wrap only the actual original reader.
            CentralRuntimePermissions(
                authority,
                bundle.target,
                permission_remote,
                peer_sha256,
                program=bundle.gpu_spec.program,
            )
        installer = SystemdDeadlineInstaller(authority, os_reader, clock=clock)
        handler = RuntimeHandler(authority, native, installer, clock=clock)
        handler.original_shim = original_shim
        bundle.current()
        with authority.lease(bundle.target, "state"):
            current()
        receipt = bootstrap.retain(handler, key_file=key_file)
        with authority.lease(bundle.target, "state"):
            current()
        return GPUNode(handler), receipt
    except Exception:
        if authority is not None:
            authority.close()
        raise ProvisionError() from None
