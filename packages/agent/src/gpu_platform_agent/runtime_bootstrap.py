"""Retain and restore installation custody, not allocation/fence authority.

The installed provider supplies fresh currentness and source readers separately.
No key generation, directory rebasing, journal creation, native effect or default
positive provider occurs here. The CLI checks retained custody only.
"""

import argparse
import hashlib
import os
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from uuid import uuid4

from gpu_platform_contracts.workload_bindings import WorkloadBinding
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence.boundary_events import signed, verify_signed
from gpu_platform_evidence.node_observation import public_key, sha, uuid

from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority, binding
from gpu_platform_agent.runtime_handler import RuntimeHandler, SandboxRuntimeHandler
from gpu_platform_agent.runtime_sandbox_execution import PROFILE as SANDBOX_PROFILE
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget, SandboxSpec
from gpu_platform_agent.scoped_runc import DirectoryPin, ScopedRunc, file_bytes, opened
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan, SystemdDeadlineReader
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller

PROFILE = "gpu-platform-runtime-bootstrap/v1"
DOMAIN = b"gpu-platform:runtime-bootstrap:v1\x00"
NAME = "runtime-bootstrap.json"
MAX_BYTES = 262144


class RuntimeBootstrapError(ValueError):
    def __init__(self):
        super().__init__("RuntimeBootstrapRejected")


def check(value):
    if not value:
        raise RuntimeBootstrapError()


def shape(value, names):
    check(type(value) is dict and set(value) == set(names.split()))


def key_at(path):
    with opened(path, directory=False) as fd:
        raw = file_bytes(fd, 32)
        check(len(raw) == 32)
        return raw.hex()


def read_at(directory_fd):
    fd = os.open(NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
    try:
        return file_bytes(fd, MAX_BYTES)
    finally:
        os.close(fd)


def publish(directory_fd, raw):
    """Publish complete bytes once; fsync loss never permits overwrite/rebase."""
    name = ".runtime-bootstrap-" + uuid4().hex
    fd = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory_fd
    )
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
        try:
            os.link(
                name, NAME, src_dir_fd=directory_fd, dst_dir_fd=directory_fd, follow_symlinks=False
            )
        except FileExistsError:
            check(read_at(directory_fd) == raw)
        os.fsync(directory_fd)
    finally:
        os.close(fd)
        os.unlink(name, dir_fd=directory_fd)


def source_policy(reader):
    if reader is None:
        return None
    age = reader.max_age
    policy = {
        "registration_sha256": reader.registration_sha256,
        "session_id": reader.session_id,
        "max_age_us": (age.days * 86400 + age.seconds) * 1000000 + age.microseconds,
    }
    validate_policy(policy)
    return policy


def validate_policy(policy):
    if policy is not None:
        shape(policy, "registration_sha256 session_id max_age_us")
        sha(policy["registration_sha256"])
        uuid(policy["session_id"])
        check(type(policy["max_age_us"]) is int and 0 < policy["max_age_us"] < 2**63)


def lock_bound(fd, journal):
    """The current path must be the retained owner's lock, not a copied root."""
    original = os.fstat(journal.lock.fileno())
    current = os.stat("writer.lock", dir_fd=fd, follow_symlinks=False)
    check((original.st_dev, original.st_ino) == (current.st_dev, current.st_ino))
    check(current.st_nlink == 1 and current.st_uid == os.getuid() and not current.st_mode & 0o077)


def shim_identity(body):
    """Original retained creator identity, NOT a fresh PID/source inspection.

    A dead/replaced shim must not be re-adopted. Owned controller cleanup can
    still load this immutable record without requiring that old shim to live.
    """
    from gpu_platform_agent.runtime_cri_peer import ShimIdentity

    value = body.get("original_shim")
    if value is None:
        check("original_shim" not in body)
        return None
    shape(value, " ".join(ShimIdentity.__dataclass_fields__))
    check(type(value["namespaces"]) is list)
    check(all(type(pair) is list for pair in value["namespaces"]))
    identity = ShimIdentity(
        **(value | {"namespaces": tuple(tuple(pair) for pair in value["namespaces"])})
    )
    target = body["target"]
    boot_id = (
        target["member"]["boot_id"]
        if target.get("profile") == SANDBOX_PROFILE
        else target["boot_id"]
    )
    check("cri" in body and identity.boot_id == boot_id)
    return identity


def retain(handler, *, key_file):
    """Trusted provisioning records original pins in the EXISTING journal root."""
    try:
        check(type(handler) in {RuntimeHandler, SandboxRuntimeHandler})
        sandbox = type(handler) is SandboxRuntimeHandler
        authority, native = handler.authority, handler.native
        with authority.lease(native.target, "state"):
            handler._binding()
            if sandbox:
                native.sandbox_spec.binding(native.target, bundle=native.bundle)
            key = key_at(key_file)
            check(public_key(key) == public_key(authority.journal.key))
            directory = str(authority.journal.directory)
            pin = DirectoryPin.capture(directory)
            body = {
                "profile": PROFILE,
                "directory": directory,
                "directory_pin": asdict(pin),
                "key_file": key_file,
                "public_key": public_key(key),
                "target": native.target.record(),
                "target_sha256": native.target.sha256,
                "native": {
                    name: getattr(native, name)
                    for name in ("binary", "binary_sha256", "root", "bundle", "timeout")
                },
                "root_pin": asdict(native.root_pin),
                "bundle_pin": asdict(native.bundle_pin),
                "anchor_sha256": None
                if handler.installer is None
                else handler.installer.plan.anchor_sha256,
                "plan_sha256": handler.plan_sha256,
                "custody_sha256": handler.custody_sha256,
                "source_policy": None if sandbox else source_policy(handler.head_reader),
                **(
                    {"gpu_managed": True}
                    if not sandbox and handler.installer.plan.gpu_managed
                    else {}
                ),
                **({} if native.gpu_spec is None else {"gpu_spec": native.gpu_spec.record()}),
                **({} if not sandbox else {"sandbox_spec": native.sandbox_spec.record()}),
                **({} if native.cri is None else {"cri": native.cri.record()}),
            }
            if sandbox:
                receipt = decode_json(authority.sandbox_preparation.graph.receipt, "sandbox owner")
                from gpu_platform_agent.runtime_member_graph import validate_store_receipt

                validate_store_receipt(native.target.member, receipt)
                check(canonical(receipt) == authority.sandbox_preparation.graph.receipt)
                from gpu_platform_evidence import digest

                check(digest(receipt) == native.target.receipt_sha256)
                check(receipt["container_id"] == native.target.container_id)
                body["sandbox_source_receipt"] = receipt
            original = getattr(handler, "original_shim", None)
            installed = authority.sandbox_installation_reader
            if installed is not None:
                from gpu_platform_agent.runtime_sandbox_current import InstalledSandboxCurrent

                check(sandbox and type(installed) is InstalledSandboxCurrent)
                installed.check_binding()
                body["sandbox_native_installation"] = installed.descriptor(
                    native, handler.installer.plan
                )
            installed_gpu = authority.gpu_installation_reader
            if installed_gpu is not None:
                from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
                from gpu_platform_agent.runtime_permission_reader import (
                    CentralRuntimePermissions,
                    gpu_permission_binding,
                )

                check(not sandbox and type(installed_gpu) is InstalledGPUCurrent)
                installed_gpu.check_binding()
                check(original == installed_gpu.original_shim)
                assert original is not None
                reader = authority.current_reader
                check(
                    type(reader) is CentralRuntimePermissions
                    and (
                        reader.original_reader is installed_gpu
                        or reader.original_reader is authority.gpu_native_reader
                        and authority.gpu_native_reader.original_reader is installed_gpu
                    )
                )
                body["gpu_native_installation"] = installed_gpu.descriptor(
                    native, handler.installer.plan
                )
                body["gpu_permissions"] = gpu_permission_binding(
                    native.target,
                    native.custody_sha256,
                    reader.remote,
                    original.sha256,
                    native.gpu_spec.program,
                )
            if original is not None:
                from gpu_platform_agent.runtime_cri_peer import ShimIdentity
                from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

                check(type(original) is ShimIdentity and native.cri is not None)
                check(original.boot_id == native.target.scope.boot_id)
                if not sandbox:
                    check(type(authority.current_reader) is CentralRuntimePermissions)
                    check(authority.current_reader.peer_sha256 == original.sha256)
                elif type(authority.current_reader) is CentralRuntimePermissions:
                    from gpu_platform_agent.runtime_permission_reader import (
                        sandbox_permission_binding,
                    )

                    reader = authority.current_reader
                    body["sandbox_permissions"] = sandbox_permission_binding(
                        native.target, native.custody_sha256, reader.remote, original.sha256
                    )
                    check(reader.cpu_binding == body["sandbox_permissions"])
                # Same signed bootstrap/root/key; no second receipt or authority.
                body["original_shim"] = asdict(original)
            raw = canonical(signed(key, DOMAIN, body))
            check(len(raw) <= MAX_BYTES)
            with opened(directory, directory=True) as fd:
                pin.matches(fd)
                lock_bound(fd, authority.journal)
                publish(fd, raw)
                with opened(directory, directory=True) as current:
                    pin.matches(current)
                check(read_at(fd) == raw)
            return hashlib.sha256(raw).hexdigest()
    except Exception:
        raise RuntimeBootstrapError() from None


def receipt(directory, expected_sha256):
    """Original signed metadata only; no private journal key/native OS read.

    Trusted installation hash and retained directory pin still apply. This
    cannot restore a runtime, adopt a PID or supply current authority.
    """
    sha(expected_sha256)
    with opened(directory, directory=True) as fd:
        raw = read_at(fd)
        check(hashlib.sha256(raw).hexdigest() == expected_sha256)
        envelope = decode_json(raw, "runtime bootstrap")
        check(canonical(envelope) == raw)
        shape(envelope, "body signature")
        body = envelope["body"]
        names = "profile directory directory_pin key_file public_key target target_sha256 native root_pin bundle_pin anchor_sha256 plan_sha256 custody_sha256 source_policy"
        shape(
            body,
            names
            + (" gpu_spec" if "gpu_spec" in body else "")
            + (" sandbox_spec" if "sandbox_spec" in body else "")
            + (" cri" if "cri" in body else "")
            + (" original_shim" if "original_shim" in body else "")
            + (" sandbox_permissions" if "sandbox_permissions" in body else "")
            + (" sandbox_native_installation" if "sandbox_native_installation" in body else "")
            + (" gpu_native_installation" if "gpu_native_installation" in body else "")
            + (" gpu_permissions" if "gpu_permissions" in body else "")
            + (" sandbox_source_receipt" if "sandbox_source_receipt" in body else "")
            + (" gpu_managed" if "gpu_managed" in body else ""),
        )
        check(body["profile"] == PROFILE and body["directory"] == directory)
        DirectoryPin(**body["directory_pin"]).matches(fd)
        sha(body["public_key"])
        verify_signed(envelope, body["public_key"], DOMAIN)
        return body


def load(directory, expected_sha256):
    """Validate fixed installation receipt; never recapture changed native pins."""
    body = receipt(directory, expected_sha256)
    with opened(directory, directory=True) as fd:
        DirectoryPin(**body["directory_pin"]).matches(fd)
        check(hashlib.sha256(read_at(fd)).hexdigest() == expected_sha256)
        key = key_at(body["key_file"])
        check(public_key(key) == body["public_key"])
        sandbox = "sandbox_spec" in body
        check(("gpu_native_installation" in body) == ("gpu_permissions" in body))
        check(not sandbox or "gpu_native_installation" not in body)
        if "gpu_managed" in body:
            check(body["gpu_managed"] is True and not sandbox and "gpu_spec" in body)
        if sandbox:
            check("gpu_spec" not in body and "cri" in body and "original_shim" in body)
            check(body["source_policy"] is None)
            target = SandboxExecutionTarget.from_record(body["target"])
            if body["anchor_sha256"] is None:
                check(body["plan_sha256"] is None)
                plan = None
            else:
                plan = DeadlinePlan(target, body["anchor_sha256"])
                check(plan.sha256 == body["plan_sha256"] and "sandbox_permissions" in body)
        else:
            check("sandbox_permissions" not in body and "sandbox_native_installation" not in body)
            check("sandbox_source_receipt" not in body)
            target_data = body["target"].copy()
            target_data["binding"] = WorkloadBinding.model_validate(target_data["binding"])
            target_data["start_before"] = datetime.fromisoformat(target_data["start_before"])
            target = RuntimeTarget(**target_data)
            check(target.record() == body["target"])
            plan = DeadlinePlan(
                target, body["anchor_sha256"], gpu_managed=body.get("gpu_managed", False)
            )
            check(plan.sha256 == body["plan_sha256"])
        check(target.sha256 == body["target_sha256"])
        if "sandbox_source_receipt" in body:
            from gpu_platform_evidence import digest

            from gpu_platform_agent.runtime_member_graph import validate_store_receipt

            validate_store_receipt(target.member, body["sandbox_source_receipt"])
            check(digest(body["sandbox_source_receipt"]) == target.receipt_sha256)
            check(body["sandbox_source_receipt"]["container_id"] == target.container_id)
        shape(body["native"], "binary binary_sha256 root bundle timeout")
        gpu_spec = None
        if "gpu_spec" in body:
            from gpu_platform_agent.gpu_device_spec import GPUSpec

            gpu_spec = GPUSpec.from_record(body["gpu_spec"])
        cri = None
        if "cri" in body:
            from gpu_platform_agent.runtime_cri import CRINativeOptions

            cri = CRINativeOptions.from_record(body["cri"])
        native = ScopedRunc(
            target,
            authority=object(),
            **body["native"],
            root_pin=DirectoryPin(**body["root_pin"]),
            bundle_pin=DirectoryPin(**body["bundle_pin"]),
            oci_deadline=None if plan is None else OCIDeadline(plan, plan.anchor_group),
            gpu_spec=gpu_spec,
            cri=cri,
            sandbox_spec=SandboxSpec.from_record(body["sandbox_spec"]) if sandbox else None,
        )
        check(native.custody_sha256 == body["custody_sha256"])
        if sandbox:
            native.sandbox_spec.binding(native.target, bundle=native.bundle)
        if "sandbox_native_installation" in body:
            from gpu_platform_agent.runtime_sandbox_current import SandboxNativeInstallation

            descriptor = body["sandbox_native_installation"]
            shape(
                descriptor,
                "installation target_sha256 custody_sha256 plan_sha256"
                + (" worker_sha256" if "worker_sha256" in descriptor else ""),
            )
            installation = SandboxNativeInstallation.from_record(descriptor["installation"])
            check(sandbox and plan is not None and "sandbox_permissions" in body)
            assert plan is not None
            installation.native(native)
            check(descriptor["target_sha256"] == native.target.sha256)
            check(descriptor["custody_sha256"] == native.custody_sha256)
            check(descriptor["plan_sha256"] == plan.sha256)
            if "worker_sha256" in descriptor:
                check(descriptor["worker_sha256"] == shim_identity(body).sha256)
        if "gpu_native_installation" in body:
            from gpu_platform_agent.runtime_gpu_current import GPUNativeInstallation

            check(not sandbox and body.get("gpu_managed") is True)
            assert plan is not None
            check("cri" in body and "gpu_spec" in body and "original_shim" in body)
            descriptor = body["gpu_native_installation"]
            shape(descriptor, "installation target_sha256 custody_sha256 plan_sha256 worker_sha256")
            installation = GPUNativeInstallation.from_record(descriptor["installation"])
            installation.native(native)
            check(descriptor["target_sha256"] == native.target.sha256)
            check(descriptor["custody_sha256"] == native.custody_sha256)
            check(descriptor["plan_sha256"] == plan.sha256)
            check(descriptor["worker_sha256"] == shim_identity(body).sha256)
            from gpu_platform_evidence import runtime_permissions as permissions

            from gpu_platform_agent.runtime_permission_reader import permission_origin, reference

            policy = body["gpu_permissions"]
            shape(policy, "profile reference peer_sha256 origin transport_kind")
            check(policy["profile"] == permissions.PROFILE)
            check(
                policy["reference"]
                == reference(native.target, native.custody_sha256, native.gpu_spec.program)
            )
            check(policy["peer_sha256"] == shim_identity(body).sha256)
            permission_origin(policy["origin"])
            check(policy["transport_kind"] in {"allocation", "release"})
        shim_identity(body)
        if "sandbox_permissions" in body:
            from gpu_platform_evidence import runtime_permissions as permissions

            from gpu_platform_agent.runtime_permission_reader import permission_origin, reference

            policy = body["sandbox_permissions"]
            shape(policy, "profile reference peer_sha256 origin transport_kind")
            check(policy["profile"] == permissions.SANDBOX_PROFILE)
            check(policy["reference"] == reference(target, native.custody_sha256))
            check(policy["peer_sha256"] == shim_identity(body).sha256)
            try:
                permission_origin(policy["origin"])
            except (ValueError, TypeError):
                raise RuntimeBootstrapError() from None
            check(policy["transport_kind"] in {"allocation", "release"})
        validate_policy(body["source_policy"])
        with opened(directory, directory=True) as current:
            DirectoryPin(**body["directory_pin"]).matches(current)
        return body, key, native, plan


@dataclass
class RestoredRuntime:
    handler: RuntimeHandler | SandboxRuntimeHandler

    def close(self):
        self.handler.authority.close()

    def __enter__(self):
        return self.handler

    def __exit__(self, *args):
        self.close()


def recover_sandbox_preparation(directory, expected_sha256, *, permission_remote, creation_lease):
    """Rehydrate retained CPU ownership from SAME verified bootstrap only.

    Does not restore an execution controller or contact source/central/Pod.
    The installer supplies its custody lease and same signed remote policy;
    all current central/native rights remain checked on each actual operation.
    """
    try:
        body, _key, native, _plan = load(directory, expected_sha256)
        check(type(native.target) is SandboxExecutionTarget and "sandbox_source_receipt" in body)
        if "sandbox_permissions" in body:
            from gpu_platform_agent.runtime_permission_reader import sandbox_permission_binding

            check(
                body["sandbox_permissions"]
                == sandbox_permission_binding(
                    native.target,
                    native.custody_sha256,
                    permission_remote,
                    shim_identity(body).sha256,
                )
            )
        else:
            check(permission_remote is None)
        from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

        return OriginalSandboxMemberPreparation._from_signed_owner(
            native.target.member, body["sandbox_source_receipt"], permission_remote, creation_lease
        )
    except Exception:
        raise RuntimeBootstrapError() from None


def restore(
    directory,
    expected_sha256,
    *,
    current_reader,
    head_reader=None,
    recovery_only=False,
    os_reader=None,
    sandbox_preparation=None,
    permission_remote=None,
    clock=lambda: datetime.now(UTC),
):
    """Provider-only bootstrap; current_reader MUST share the original custody.

    recovery_only explicitly omits vanished source connectivity. RuntimeHandler
    still rejects every NEW launch. No default provider or synthetic permission.
    """
    authority = None
    try:
        check(type(recovery_only) is bool and callable(current_reader))
        body, key, native, plan = load(directory, expected_sha256)
        sandbox = type(native.target) is SandboxExecutionTarget
        from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
        from gpu_platform_agent.runtime_gpu_owned import OwnedGPUCurrent
        from gpu_platform_agent.runtime_sandbox_current import InstalledSandboxCurrent

        installed = type(current_reader) is InstalledSandboxCurrent
        check(installed == ("sandbox_native_installation" in body))
        owned_gpu = type(current_reader) is OwnedGPUCurrent
        installed_gpu = type(current_reader) in {InstalledGPUCurrent, OwnedGPUCurrent}
        check(installed_gpu == ("gpu_native_installation" in body))
        if installed_gpu:
            from gpu_platform_agent.runtime_permission_reader import gpu_permission_binding

            check(not sandbox and os_reader is None and recovery_only == owned_gpu)
            check(current_reader.descriptor(native, plan) == body["gpu_native_installation"])
            current_reader.original_view(shim_identity(body))
            os_reader = current_reader.os_reader(plan)
            check(
                body["gpu_permissions"]
                == gpu_permission_binding(
                    native.target,
                    native.custody_sha256,
                    permission_remote,
                    shim_identity(body).sha256,
                    native.gpu_spec.program,
                )
            )
        if sandbox:
            from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation

            check(type(sandbox_preparation) is OriginalSandboxMemberPreparation)
            check(not sandbox_preparation.recovery_only or recovery_only)
            if sandbox_preparation.recovery_only:
                check("sandbox_source_receipt" in body)
                check(
                    canonical(body["sandbox_source_receipt"]) == sandbox_preparation.graph.receipt
                )
        if installed:
            check(
                sandbox and current_reader.preparation is sandbox_preparation and os_reader is None
            )
            check(current_reader.descriptor(native, plan) == body["sandbox_native_installation"])
            current_reader.original_view(shim_identity(body))
            os_reader = current_reader.os_reader(plan)
        if sandbox:
            # Original preparation/lease, or signed retained Owned-only metadata.
            # Recovery does not reconstruct source admission or the sole creator;
            # an installed replacement controller must be independently approved.
            check(head_reader is None and sandbox_preparation is not None)
            check(plan is not None or os_reader is None)
            if "sandbox_permissions" in body:
                from gpu_platform_agent.runtime_permission_reader import (
                    sandbox_permission_binding,
                )

                check(permission_remote is sandbox_preparation.remote)
                check(
                    body["sandbox_permissions"]
                    == sandbox_permission_binding(
                        native.target,
                        native.custody_sha256,
                        permission_remote,
                        shim_identity(body).sha256,
                    )
                )
            else:
                check(permission_remote is None)
        else:
            check(installed_gpu or permission_remote is None)
            check(sandbox_preparation is None)
            check(
                head_reader is None
                if recovery_only
                else head_reader is not None and source_policy(head_reader) == body["source_policy"]
            )
        authority = RuntimeDispatchAuthority(
            directory,
            native.target,
            native.custody_sha256,
            key,
            current_reader=current_reader,
            allocation_head_reader=head_reader,
            sandbox_preparation=sandbox_preparation,
            sandbox_recovery_only=sandbox and recovery_only,
            sandbox_deadline_plan=plan if sandbox else None,
            gpu_recovery_only=owned_gpu,
            create=False,
        )
        with opened(directory, directory=True) as current:
            DirectoryPin(**body["directory_pin"]).matches(current)
            lock_bound(current, authority.journal)
        native.authority = authority
        if installed_gpu:
            if not owned_gpu:
                from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader

                # Never discover a new genesis for old/Unknown native Create.
                # A legacy unmarked Known Create may be cleaned up, but this
                # reader will deny a new Start without original process Raw.
                OriginalNativeCurrentReader(authority, native, clock=clock)
            # Retained marked Create history already requires its native guard
            # inside bind's original lease. Install the guard first, never
            # weaken the lease to reconstruct an Unknown native invocation.
            current_reader.bind(authority, native, plan)
            from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

            permissions = CentralRuntimePermissions(
                authority,
                native.target,
                permission_remote,
                shim_identity(body).sha256,
                program=native.gpu_spec.program,
            )
            # A configuration writer may run during bind/manager I/O. Compare
            # the resulting composition with the ORIGINAL signed origin/peer,
            # not merely its newly computed self-consistent binding.
            check(permissions.gpu_binding == body["gpu_permissions"])
            check(current_reader.descriptor(native, plan) == body["gpu_native_installation"])
        if installed:
            current_reader.bind(authority, native, plan)
            check(current_reader.descriptor(native, plan) == body["sandbox_native_installation"])
        handler: RuntimeHandler | SandboxRuntimeHandler
        if sandbox:
            if plan is not None:
                from gpu_platform_agent.runtime_sandbox_process import SandboxNativeCurrentReader

                # Preserve old native-only history; empty/new OS histories and
                # marked Create restore the same original State reader.
                entry = authority.journal.state()["operations"].get("create")
                if entry is None or entry.get("process_identity_required") is True:
                    SandboxNativeCurrentReader(authority, native, clock=clock)
            if "sandbox_permissions" in body:
                from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

                permissions = CentralRuntimePermissions(
                    authority, native.target, permission_remote, shim_identity(body).sha256
                )
                # Authority construction can yield to a configuration writer.
                # Never pin a replacement origin/kind over the signed history.
                check(permissions.cpu_binding == body["sandbox_permissions"])
            installer = None
            if plan is not None:
                reader = SystemdDeadlineReader(plan) if os_reader is None else os_reader
                check(type(reader) is SystemdDeadlineReader and reader.plan.sha256 == plan.sha256)
                installer = SystemdDeadlineInstaller(authority, reader, clock=clock)
            handler = SandboxRuntimeHandler(
                authority, native, shim_identity(body), clock=clock, installer=installer
            )
        else:
            reader = SystemdDeadlineReader(plan) if os_reader is None else os_reader
            check(type(reader) is SystemdDeadlineReader and reader.plan.sha256 == plan.sha256)
            installer = SystemdDeadlineInstaller(authority, reader, clock=clock)
            handler = RuntimeHandler(authority, native, installer, clock=clock)
            handler.original_shim = shim_identity(body)
        return RestoredRuntime(handler)
    except Exception:
        if authority is not None:
            authority.close()
        raise RuntimeBootstrapError() from None


def inspect(directory, expected_sha256):
    """Verify original signed history under its lock; no currentness/effect claims."""
    try:
        body, key, native, plan = load(directory, expected_sha256)
        with SignedDispatchJournal(
            directory,
            binding(native.target, native.custody_sha256),
            key,
            contract=contract,
            create=False,
        ) as journal:
            with opened(directory, directory=True) as current:
                DirectoryPin(**body["directory_pin"]).matches(current)
                lock_bound(current, journal)
            state = journal.state()
            return {
                "profile": PROFILE,
                "bootstrap_sha256": expected_sha256,
                "target_sha256": native.target.sha256,
                "custody_sha256": native.custody_sha256,
                "plan_sha256": None if plan is None else plan.sha256,
                "sequence": state["sequence"],
                "operations": {
                    name: "Unresolved" if value["exit_code"] is None else "Known"
                    for name, value in state["operations"].items()
                },
                "execution_enabled": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
    except Exception:
        raise RuntimeBootstrapError() from None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check retained node runtime custody; no effects or grants"
    )
    parser.add_argument("check", choices=["check"])
    parser.add_argument("--directory", required=True)
    parser.add_argument("--bootstrap-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        result = inspect(args.directory, args.bootstrap_sha256)
        print(canonical(result).decode())
        return 0
    except RuntimeBootstrapError:
        print("RuntimeBootstrapRejected", file=sys.stderr)
        return 1
