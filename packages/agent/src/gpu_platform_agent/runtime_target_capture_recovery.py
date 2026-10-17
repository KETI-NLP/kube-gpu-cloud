"""Read or explicitly retire original pinned capture; never resume/certify it.

Original signed bootstrap/S1 + exclusive original writer lock + fresh CENTRAL
Owned checks precede every kernel read. No native key, source, new observer,
attach, map update, fact, timestamp, execution or accounting authority. Unpin
requires the separate explicit planned-stop profile and current delete mask.
"""

import argparse
import json
import os
import sys
import threading
from dataclasses import asdict
from typing import TYPE_CHECKING, cast

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import runtime_permissions as permissions
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
from gpu_platform_agent.cgroup_device_link import BpfCgroupDeviceLink
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel
from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.runtime_allocation_recovery import _OriginalRawJournal
from gpu_platform_agent.runtime_gpu_current import GPUNativeInstallation
from gpu_platform_agent.runtime_permission_reader import (
    RuntimePermissionRemote,
    gpu_permission_binding,
    permission_origin,
    reference,
)
from gpu_platform_agent.runtime_target_trace_pins import OriginalTargetTracePins
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

if TYPE_CHECKING:
    from gpu_platform_agent.runtime_target_trace_pins import RetainedTargetTracePins

PROFILE = "gpu-platform-original-target-capture-read/v1"
RETIRE_PROFILE = "gpu-platform-original-target-capture-retire/v1"


class CaptureRecoveryError(ValueError):
    def __init__(self):
        super().__init__("OriginalTargetCaptureReadRejected")


def check(value):
    if not value:
        raise CaptureRecoveryError()


def inputs(value):
    """No credentials, destination, receipt or FD supplied as inline data."""
    try:
        check(type(value) is dict and len(canonical(value)) <= 16384)
        value = decode_json(canonical(value), "capture recovery inputs")
        shape(value, "profile directory bootstrap_sha256 permission")
        check(value["profile"] in {PROFILE, RETIRE_PROFILE})
        path_parts(value["directory"])
        sha(value["bootstrap_sha256"])
        p = value["permission"]
        check(type(p) is dict)
        names = "server token_file"
        if "ca_file" in p or "ca_sha256" in p:
            names += " ca_file ca_sha256"
        if "connect_address" in p:
            names += " connect_address"
        shape(p, names)
        permission_origin(p["server"])
        path_parts(p["token_file"])
        if p["server"].startswith("https:"):
            path_parts(p["ca_file"])
            sha(p["ca_sha256"])
        else:
            check(set(p) == {"server", "token_file"})
        if "connect_address" in p:
            from gpu_platform_agent.pinned_https import literal_address

            literal_address(p["connect_address"])
        return value
    except Exception:
        raise CaptureRecoveryError() from None


class RuntimeTargetCaptureRecovery(_OriginalRawJournal):
    """Diagnostic ONLY. Same cooperating-writer exclusion, NOT owner-death proof."""

    def __init__(self, value, *, remote=None, kernel=None):
        super().__init__()
        self.retained = None
        self.reading_thread, self.cleanup_failed = None, False
        try:
            state = self._open_journal(inputs(value))
            b = self.body
            check(b.get("gpu_managed") is True and "sandbox_spec" not in b)
            spec = GPUSpec.from_record(b["gpu_spec"])
            check(spec.target_sha256 == self.target.sha256 and spec.program is not None)
            peer = bootstrap.shim_identity(b)
            check(peer is not None)
            descriptor = b["gpu_native_installation"]
            shape(descriptor, "installation target_sha256 custody_sha256 plan_sha256 worker_sha256")
            installation = GPUNativeInstallation.from_record(descriptor["installation"])
            check(installation.target == self.target)
            check(
                descriptor
                == dict(
                    installation=installation.record(),
                    target_sha256=self.target.sha256,
                    custody_sha256=b["custody_sha256"],
                    plan_sha256=b["plan_sha256"],
                    worker_sha256=peer.sha256,
                )
            )
            for field in ("binary", "binary_sha256", "root", "bundle"):
                check(getattr(installation, field) == b["native"][field])
            check(asdict(installation.root_pin) == b["root_pin"])
            check(asdict(installation.bundle_pin) == b["bundle_pin"])
            policy = b["gpu_permissions"]
            shape(policy, "profile reference peer_sha256 origin transport_kind")
            check(policy["profile"] == permissions.PROFILE)
            check(policy["peer_sha256"] == peer.sha256)
            check(policy["reference"] == reference(self.target, b["custody_sha256"], spec.program))
            check(policy["origin"] == self.value["permission"]["server"].rstrip("/"))
            check(policy["transport_kind"] in {"allocation", "release"})
            start = state["gpu_driver_capture_start"]
            known = state["gpu_driver_capture_pins"]
            ready = state["gpu_driver_capture_ready"]
            check(start["trace_pins_required"] is True)
            check(ready["pins_sha256"] == digest(known))
            terminal = next(
                (r for r in state.get("gpu_driver_observations", []) if r["capture_closed"]), None
            )
            retiring = self.value["profile"] == RETIRE_PROFILE
            check((terminal is not None) == retiring)
            self.operation = "delete" if retiring else "state"
            capture = ready["capture"]
            check(capture["mapping_sha256"] == digest(spec.mapping.record()))
            check(capture["device_uuids"] == sorted(spec.devices))
            receipt = known["receipt"]
            # Match the signed origin BEFORE reading even a credential or CA.
            if remote is None:
                p = self.value["permission"]
                remote = RuntimePermissionRemote(
                    AuthorityRemote(
                        policy["transport_kind"],
                        p["server"],
                        read_token(p["token_file"]),
                        **{k: p[k] for k in ("ca_file", "ca_sha256", "connect_address") if k in p},
                    )
                )
            check(type(remote) is RuntimePermissionRemote)
            check(type(remote.transport) is AuthorityRemote)
            check(
                remote.transport.connect_address == self.value["permission"].get("connect_address")
            )
            check(
                policy
                == gpu_permission_binding(
                    self.target,
                    b["custody_sha256"],
                    remote,
                    peer.sha256,
                    spec.program,
                )
            )
            self.remote, self.ref = remote, policy["reference"]
            self.remote_pin = self._remote_identity()
            self.identity = self._identity()
            self.last_clock = None
            self.prefix = dict(
                profile=self.value["profile"],
                target_sha256=self.target.sha256,
                bootstrap_sha256=self.value["bootstrap_sha256"],
                capture_sha256=digest(capture),
                pins_sha256=digest(known),
                original_sequence=state["sequence"],
                original_head=state["head"],
                **({"planned_stop_sha256": digest(terminal)} if retiring else {}),
            )
            self.prefix_pin = canonical(self.prefix)
            kernel = BpfCgroupDeviceLink(BpfDeviceKernel()) if kernel is None else kernel
            check(type(kernel) is BpfCgroupDeviceLink)
            port = OriginalTargetTracePins(
                kernel,
                receipt["directory"],
                DirectoryPin(**receipt["directory_pin"]),
                receipt["token"],
                self.target.boot_id,
            )
            self.reading_thread = threading.get_ident()
            self._guard()
            self.retained = port.restore(receipt, before_read=self._guard)
            self._guard()
        except BaseException:
            try:
                self.close()
            except BaseException:
                pass
            raise CaptureRecoveryError() from None
        finally:
            self.reading_thread = None

    def __repr__(self):
        return "RuntimeTargetCaptureRecovery()"

    def _identity(self):
        return (
            self.pid,
            self.mutex,
            self._policy,
            self.pin,
            self.bootstrap_identity,
            self.lock_identity,
            self.database_identity,
            self.lock_fd,
        )

    def _remote_identity(self):
        r, t = self.remote, self.remote.transport
        return (
            r,
            r.clock,
            t,
            t.kind,
            t.server,
            t.token,
            t.connect_address,
            t._connect_address,
            t.http,
            canonical(self.ref),
        )

    def _local(self):
        check(self.pid == os.getpid() and not self.closed and not self.cleanup_failed)
        check(self.reading_thread == threading.get_ident())
        check(self.identity == self._identity() and self.remote_pin == self._remote_identity())
        check(self.prefix_pin == canonical(self.prefix))
        check(self.operation == ("delete" if self.value["profile"] == RETIRE_PROFILE else "state"))
        self._native_current()  # Exact unchanged signed DB pinned under original flock.

    def _guard(self):
        # No acquisition of mutex here: retained.lock -> mutex inversion is forbidden.
        self._local()
        before = self.remote.clock()
        check(self.last_clock is None or before >= self.last_clock)
        result = self.remote.inspect(self.ref, self.operation, "Owned")
        self._local()
        after = self.remote.clock()
        self.remote._timely(before, after, result)
        self.last_clock = after

    def sample(self):
        try:
            check(self.pid == os.getpid())  # Before any possibly inherited lock.
            check(self.value["profile"] == PROFILE)
            with self.mutex:
                self.reading_thread = threading.get_ident()
                try:
                    self._guard()
                    result = cast("RetainedTargetTracePins", self.retained).sample()
                    self._guard()
                    return (
                        self.prefix
                        | result
                        | dict(
                            profile=PROFILE,
                            continuity_verified=False,
                            all_target_GPU_resources_proven=False,
                            accounting_eligible=False,
                            release_verified=False,
                            independent_deadline_verified=False,
                        )
                    )
                finally:
                    self.reading_thread = None
        except Exception:
            raise CaptureRecoveryError() from None

    def retire(self):
        """Explicit signed planned stop only, NOT physical/settlement recovery."""
        try:
            check(self.pid == os.getpid() and self.value["profile"] == RETIRE_PROFILE)
            with self.mutex:
                self.reading_thread = threading.get_ident()
                try:
                    self._guard()
                    result = cast("RetainedTargetTracePins", self.retained).retire(
                        before_remove=self._guard
                    )
                    self._guard()
                    return self.prefix | result | dict(profile=RETIRE_PROFILE)
                finally:
                    self.reading_thread = None
        except Exception:
            raise CaptureRecoveryError() from None

    def close(self):
        check(self.pid == os.getpid())
        with self.mutex:
            try:
                if not self.closed and self.retained is not None:
                    self.retained.close()  # Only candidates, NEVER original pins.
            except BaseException:
                self.cleanup_failed = True
            finally:
                super().close()
            check(not self.cleanup_failed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    args = parser.parse_args(argv)
    reader = None
    try:
        with opened(args.input, directory=False) as fd:
            value = decode_json(file_bytes(fd, 16384), "capture recovery inputs")
        reader = RuntimeTargetCaptureRecovery(value)
        result = reader.retire() if reader.value["profile"] == RETIRE_PROFILE else reader.sample()
        reader.close()
        print(json.dumps(result, sort_keys=True))
        return 0
    except BaseException:
        if reader is not None:
            try:
                reader.close()
            except BaseException:
                pass
        print("OriginalTargetCaptureReadRejected", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
