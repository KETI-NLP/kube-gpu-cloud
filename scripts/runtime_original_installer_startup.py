"""One bootstrap on SAME caller-owned binary Popen, then existing original port.

No process discovery, credential issuance, restart/terminate, owner adoption,
admission, physical authority or refund. A timeout keeps the SAME response and
pipe buffer; partial writes cannot be resent. Caller owns original lifetime.
"""

import copy
import inspect
import os
import select
import time
from pathlib import Path

from gpu_platform_agent import runtime_first_bootstrap_journal as bootstrap_journal
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

from scripts import publish_live_observation as publisher
from scripts import runtime_first_driver_probe as driver_probe
from scripts import runtime_first_kubelet as driver
from scripts import runtime_installed_bootstrap as installed_bootstrap
from scripts import runtime_original_native_frame as native
from scripts import runtime_relay_observer_read as relay_observer
from scripts.runtime_observer_ready_files import read_original_files
from scripts.runtime_original_installer_port import OriginalInstallerPort

SOURCE_MODULES = {
    "frame": native,
    "first_driver": driver,
    "bootstrap_journal": bootstrap_journal,
    "driver_probe": driver_probe,
}
BOOT_CODE = {name: inspect.getsource(module) for name, module in SOURCE_MODULES.items()}
BOOT_CODE["observer_reader"] = "\n".join(
    (
        inspect.getsource(publisher),
        inspect.getsource(read_original_files),
        inspect.getsource(relay_observer),
    )
)
INSTALLED_CODE_PINS = {
    name: installed_bootstrap.code_digest(code) for name, code in BOOT_CODE.items()
}
LAUNCHER = (
    inspect.getsource(installed_bootstrap)
    + "\nrun_pinned_packet("
    + repr(INSTALLED_CODE_PINS)
    + ")\n"
)


def check(value):
    if not value:
        raise ValueError("OriginalInstallerStartupRejected")


def verify_prepared_images(measured, selected):
    """Check image evidence independently of the original port's control authority."""
    from gpu_platform_evidence.node_observation import sha

    check(
        type(measured) is dict and measured.keys() == selected.keys() == {"sandbox", "application"}
    )
    for role, approved in selected.items():
        row = measured[role]
        check(
            type(row) is dict
            and set(row)
            == {"reference", "architecture", "manifest_sha256", "config_sha256", "tree_sha256"}
        )
        check(
            row["reference"] == approved["reference"]
            and row["architecture"] == approved["architecture"]
        )
        for field in ("manifest_sha256", "config_sha256", "tree_sha256"):
            sha(row[field])


def packet(inputs):
    """Trusted installer private wire, never a persisted custody/permission record."""
    value = copy.deepcopy(inputs)
    check(
        type(value) is dict
        and "bootstrap_journal_code" not in value
        and "bootstrap_journal_sha256" not in value
        and not any(
            name + suffix in value
            for name in installed_bootstrap.ATTACHED_MODULES
            for suffix in ("_code", "_sha256")
        )
    )
    check(not ({"observation_tls", "operating_tls"} <= value.keys()))
    if "operating_tls" in value:
        native.observation_tls_inputs(value["operating_tls"], operating=True)
        from gpu_platform_agent.runtime_operating_control import execution_policy

        execution_policy(value["template"]["execution"])
    if "observation_tls" in value:
        native.observation_tls_inputs(value["observation_tls"])
    if "bootstrap_connect_address" in value:
        native.first_bootstrap_transport_inputs(value)
    if "application_image" in value:
        native.first_image_inputs(value)
    if "node_preparation" in value:
        check("application_image" in value)
        native.node_preparation_binding(value["node_preparation"])
    native.selected_primary_socket(value)
    if "static" in value:
        native.first_runtime_config(value)
    for name in installed_bootstrap.ATTACHED_MODULES:
        value[name + "_code"] = BOOT_CODE[name]
        value[name + "_sha256"] = INSTALLED_CODE_PINS[name]
    value["bootstrap_journal_sha256"] = INSTALLED_CODE_PINS["bootstrap_journal"]
    raw = canonical(dict(code=BOOT_CODE["frame"])) + b"\n" + canonical(value) + b"\n"
    check(len(raw) <= 2 * 1024**2)
    return raw


def validate_packet(raw, expected, *, credential_stage=None):
    """Pure private-wire validation shared by preparation and the original send.

    No process, callback, credentials file or authority is obtained here.
    Preparation does not replace the live owner's checks at send time.
    """
    check(type(raw) is bytes and 0 < len(raw) <= 2 * 1024**2)
    check(raw.count(b"\n") == 2 and raw.endswith(b"\n"))
    loader_raw, inputs_raw, _ = raw.split(b"\n")
    loader = decode_json(loader_raw, "original startup loader")
    value = decode_json(inputs_raw, "original startup inputs")
    check(loader == {"code": inspect.getsource(native)})
    check("bootstrap_journal_code" not in value)
    check(value.get("bootstrap_journal_sha256") == INSTALLED_CODE_PINS["bootstrap_journal"])
    for name in installed_bootstrap.ATTACHED_MODULES:
        check(value[name + "_code"] == BOOT_CODE[name])
        check(value[name + "_sha256"] == INSTALLED_CODE_PINS[name])
    check(all(value["target"][k] == expected[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    check(
        value["attempt_id"] == expected["attempt_id"]
        and value["executor_subject"] == expected["executor_subject"]
    )
    check(
        value["user_runtime"]["namespace"]
        == {"name": expected["namespace"], "uid": expected["namespace_uid"]}
    )
    generated = {
        name + suffix
        for name in installed_bootstrap.ATTACHED_MODULES
        for suffix in ("_code", "_sha256")
    }
    generated.add("bootstrap_journal_sha256")
    check(packet({k: v for k, v in value.items() if k not in generated}) == raw)
    if credential_stage is not None:
        check(value["stage"] == credential_stage)


def verify_ready_report(
    report, expected, selected_images, node_preparation, *, primary_socket=None
):
    """Validate an original startup frame from the stream or its authenticated replay."""
    legacy = (
        report.get("event") == "NativeExecutionCredentialsRetained"
        if type(report) is dict
        else False
    )
    flags = (
        {"no_S1_or_runtime_attempt"}
        if legacy
        else {"bootstrap_journal_prepared", "no_runtime_attempt"}
    )
    check(
        type(report) is dict
        and set(report)
        == {
            "event",
            "originals",
            "originals_sha256",
            "same_private_FDs",
            "originals_alive",
            "prepared_before_reserve",
            "physical_or_settlement_authority",
        }
        | flags
    )
    check(
        report["event"]
        in {"NativeExecutionCredentialsRetained", "NativeExecutionBootstrapRetained"}
    )
    check(
        all(
            report[k] is True
            for k in (
                "same_private_FDs",
                "originals_alive",
                "prepared_before_reserve",
            )
            + tuple(flags)
        )
    )
    check(report["physical_or_settlement_authority"] is False)
    originals = report["originals"]
    check(type(originals) is dict and digest(originals) == report["originals_sha256"])
    if primary_socket is not None:
        check(canonical(originals.get("primary_socket")) == canonical(primary_socket))
    check(originals["original_route_prepared_before_reserve"] is True)
    if report["event"] == "NativeExecutionBootstrapRetained":
        check(originals.get("original_child_images_prepared_before_reserve") is True)
    if selected_images is not None:
        check(not legacy)
        verify_prepared_images(
            originals.get("prepared_images"),
            decode_json(selected_images, "original image selection"),
        )
    else:
        check("prepared_images" not in originals)
    if node_preparation is not None:
        check("node_preparation" in originals)
        binding = native.node_preparation_binding(
            originals["node_preparation"], measurements=originals["prepared_images"]
        )
        check(canonical(binding) == node_preparation)
    else:
        check("node_preparation" not in originals)
    journal = originals["startup"]["journal"]
    check(journal["attempt_id"] == expected["attempt_id"])
    target = journal["host_bootstrap"]["target"]
    check(all(target[k] == expected[k] for k in ("cluster_uid", "node_uid", "boot_id")))
    if selected_images is not None:
        check(target["trial_namespace_uid"] == expected["namespace_uid"])
    kube = originals["native_kubernetes"]
    check(all(kube[k] == expected[k] for k in ("cluster_uid", "namespace", "namespace_uid")))
    check(originals["executor_subject"] == expected["executor_subject"])
    check(digest(originals["prepared_template"]) == originals["prepared_template_sha256"])
    if not legacy:
        receipt = originals["bootstrap_journal"]
        check(
            type(receipt) is dict
            and set(receipt)
            == {
                "contract",
                "directory",
                "directory_pin",
                "header_sha256",
                "event_head",
                "runtime_attempted",
                "allocation_fence_release_accounting_authority",
            }
        )
        check(receipt["contract"] == bootstrap_journal.PROFILE)
        check(type(receipt["directory"]) is str and receipt["directory"] == journal["directory"])
        path = Path(receipt["directory"])
        check(
            path.is_absolute()
            and str(path) == receipt["directory"]
            and ".." not in path.parts
            and path.name == expected["attempt_id"]
        )
        pin = receipt["directory_pin"]
        check(type(pin) is dict and set(pin) == {"device", "inode", "owner", "mode"})
        check(all(type(n) is int for n in pin.values()))
        check(
            pin["device"] >= 0 and pin["inode"] > 0 and pin["owner"] == 0 and pin["mode"] == 0o40700
        )
        header = dict(
            attempt_id=journal["attempt_id"],
            manifest_digest=digest(journal["host_bootstrap"]),
            **{k: target[k] for k in ("cluster_uid", "node_uid", "boot_id")},
            host_bootstrap=journal["host_bootstrap"],
        )
        check(receipt["header_sha256"] == digest(header))
        head = receipt["event_head"]
        check(type(head) is str and len(head) == 64 and all(c in "0123456789abcdef" for c in head))
        check(
            receipt["runtime_attempted"] is False
            and receipt["allocation_fence_release_accounting_authority"] is False
        )
    processes = [identity(originals[k]) for k in ("actor", "init", "kubelet", "primary")]
    check(len({p.pid for p in processes}) == 4 and processes[1].pid == 1)
    check(all(p.boot_id == expected["boot_id"] and p.uid == p.gid == 0 for p in processes))
    return legacy


class OriginalInstallerStartup:
    def __init__(
        self,
        child,
        fresh_identity,
        expected,
        *,
        timeout=30,
        credential_stage=None,
        before_send=None,
    ):
        check((credential_stage is None) == (before_send is None))
        check(before_send is None or callable(before_send))
        check(credential_stage is None or type(credential_stage) is str and bool(credential_stage))
        self.credential_stage, self.before_send = credential_stage, before_send
        self.stage_policy = credential_stage, id(before_send)
        check(
            type(expected) is dict
            and set(expected)
            == {
                "cluster_uid",
                "node_uid",
                "boot_id",
                "namespace",
                "namespace_uid",
                "executor_subject",
                "attempt_id",
            }
        )
        for key in ("cluster_uid", "node_uid", "boot_id", "namespace_uid", "attempt_id"):
            uuid(expected[key])
        self.expected = copy.deepcopy(expected)
        self.pin = canonical(expected)
        self.port = OriginalInstallerPort(child, fresh_identity, timeout=timeout)
        self.port.pending = "startup"
        self.sent = False
        self.write_attempted = False
        self.ready = None
        self.ready_pin = None
        self.s1_wire = None
        self.primary_socket = None
        self.selected_images = None
        self.node_preparation = None

    def validate_packet(self, raw):
        """Check the SAME private packet without writes, callbacks or consumption.

        A pair can validate both original declarations before sending either.
        This is not a scope/permission check; send still performs current checks.
        """
        self.port._owner()
        check(not self.write_attempted)
        check(canonical(self.expected) == self.pin)
        check(self.stage_policy == (self.credential_stage, id(self.before_send)))
        validate_packet(raw, self.expected, credential_stage=self.credential_stage)

    def send(self, raw):
        self.validate_packet(raw)
        inputs = decode_json(raw.split(b"\n", 1)[1], "original startup inputs")
        if "application_image" in inputs:
            self.selected_images = canonical(native.first_image_inputs(inputs))
        if "node_preparation" in inputs:
            self.node_preparation = canonical(inputs["node_preparation"])
        self.primary_socket = native.selected_primary_socket(inputs)
        del inputs
        if self.before_send is not None:
            self.before_send()
            self.port._owner()
            check(self.stage_policy == (self.credential_stage, id(self.before_send)))
        self.write_attempted = True
        fd = self.port.stdin.fileno()
        blocking = os.get_blocking(fd)
        deadline = time.monotonic() + self.port.timeout
        os.set_blocking(fd, False)
        try:
            offset = 0
            while offset < len(raw):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("OriginalInstallerStartupWriteUncertain")
                _, ready, _ = select.select([], [fd], [], remaining)
                if not ready:
                    raise TimeoutError("OriginalInstallerStartupWriteUncertain")
                try:
                    written = os.write(fd, raw[offset:])
                    check(written > 0)
                    offset += written
                except BlockingIOError:
                    continue
            self.sent = True
        except BaseException:
            self.port.transport_rejected = True
            raise
        finally:
            os.set_blocking(fd, blocking)

    def receive_ready(self):
        self.port._owner()
        check(self.sent and self.port.pending == "startup" and self.ready is None)
        check(canonical(self.expected) == self.pin)
        try:
            wire, report = self.port._line_with_raw()
            legacy = verify_ready_report(
                report,
                self.expected,
                self.selected_images,
                self.node_preparation,
                primary_socket=self.primary_socket,
            )
            check(self.port.child.poll() is None and canonical(self.expected) == self.pin)
        except TimeoutError:
            raise  # original partial reply remains in this SAME port buffer
        except BaseException:
            self.port.transport_rejected = True
            raise
        self.ready = copy.deepcopy(report)
        self.ready_pin = canonical(self.ready)
        if not legacy:
            self.s1_wire = wire
        self.port.pending = None
        return self.port

    def current_bootstrap(self):
        """Fresh original poll plus SAME accepted checkpoint, never cached permission."""
        self.port._owner()
        check(self.ready is not None and canonical(self.ready) == self.ready_pin)
        assert self.ready is not None
        check(canonical(self.expected) == self.pin)
        check(self.ready["event"] == "NativeExecutionBootstrapRetained")
        check(self.ready["bootstrap_journal_prepared"] is True)
        return self.port.current()
