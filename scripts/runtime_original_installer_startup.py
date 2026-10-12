"""One bootstrap on SAME caller-owned binary Popen, then existing original port.

No process discovery, credential issuance, restart/terminate, owner adoption,
admission, physical authority or refund. A timeout keeps the SAME response and
pipe buffer; partial writes cannot be resent. Caller owns original lifetime.
"""

import copy
import hashlib
import inspect
import os
import select
import time

from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import uuid

from scripts import runtime_first_kubelet as driver
from scripts import runtime_original_native_frame as native
from scripts.runtime_original_installer_port import OriginalInstallerPort

LAUNCHER = "import json,sys;v=json.loads(sys.stdin.buffer.readline(2097153));namespace={'__name__':'official_original_native_frame'};exec(compile(v['code'],'<official-original-native-frame>','exec'),namespace);namespace['main']()"


def check(value):
    if not value:
        raise ValueError("OriginalInstallerStartupRejected")


def packet(inputs):
    """Trusted installer private wire, never a persisted custody/permission record."""
    value = copy.deepcopy(inputs)
    check(
        type(value) is dict
        and "first_driver_code" not in value
        and "first_driver_sha256" not in value
    )
    code = inspect.getsource(native)
    value["first_driver_code"] = inspect.getsource(driver)
    value["first_driver_sha256"] = hashlib.sha256(value["first_driver_code"].encode()).hexdigest()
    raw = canonical(dict(code=code)) + b"\n" + canonical(value) + b"\n"
    check(len(raw) <= 2 * 1024**2)
    return raw


class OriginalInstallerStartup:
    def __init__(self, child, fresh_identity, expected, *, timeout=30):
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

    def send(self, raw):
        self.port._owner()
        check(not self.write_attempted and type(raw) is bytes and 0 < len(raw) <= 2 * 1024**2)
        check(canonical(self.expected) == self.pin)
        check(raw.count(b"\n") == 2 and raw.endswith(b"\n"))
        loader_raw, inputs_raw, _ = raw.split(b"\n")
        loader = decode_json(loader_raw, "original startup loader")
        value = decode_json(inputs_raw, "original startup inputs")
        check(loader == {"code": inspect.getsource(native)})
        check(value["first_driver_code"] == inspect.getsource(driver))
        check(
            value["first_driver_sha256"]
            == hashlib.sha256(value["first_driver_code"].encode()).hexdigest()
        )
        check(
            all(
                value["target"][k] == self.expected[k]
                for k in ("cluster_uid", "node_uid", "boot_id")
            )
        )
        check(
            value["attempt_id"] == self.expected["attempt_id"]
            and value["executor_subject"] == self.expected["executor_subject"]
        )
        check(
            value["user_runtime"]["namespace"]
            == {"name": self.expected["namespace"], "uid": self.expected["namespace_uid"]}
        )
        inputs = {
            k: v for k, v in value.items() if k not in {"first_driver_code", "first_driver_sha256"}
        }
        check(packet(inputs) == raw)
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
            report = self.port._line()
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
                    "no_S1_or_runtime_attempt",
                    "physical_or_settlement_authority",
                }
            )
            check(report["event"] == "NativeExecutionCredentialsRetained")
            check(
                all(
                    report[k] is True
                    for k in (
                        "same_private_FDs",
                        "originals_alive",
                        "prepared_before_reserve",
                        "no_S1_or_runtime_attempt",
                    )
                )
            )
            check(report["physical_or_settlement_authority"] is False)
            originals = report["originals"]
            check(type(originals) is dict and digest(originals) == report["originals_sha256"])
            check(originals["original_route_prepared_before_reserve"] is True)
            expected = self.expected
            journal = originals["startup"]["journal"]
            check(journal["attempt_id"] == expected["attempt_id"])
            target = journal["host_bootstrap"]["target"]
            check(all(target[k] == expected[k] for k in ("cluster_uid", "node_uid", "boot_id")))
            kube = originals["native_kubernetes"]
            check(
                all(kube[k] == expected[k] for k in ("cluster_uid", "namespace", "namespace_uid"))
            )
            check(originals["executor_subject"] == expected["executor_subject"])
            check(digest(originals["prepared_template"]) == originals["prepared_template_sha256"])
            processes = [identity(originals[k]) for k in ("actor", "init", "kubelet", "primary")]
            check(len({p.pid for p in processes}) == 4 and processes[1].pid == 1)
            check(all(p.boot_id == expected["boot_id"] and p.uid == p.gid == 0 for p in processes))
            check(self.port.child.poll() is None and canonical(self.expected) == self.pin)
        except TimeoutError:
            raise  # original partial reply remains in this SAME port buffer
        except BaseException:
            self.port.transport_rejected = True
            raise
        self.ready = copy.deepcopy(report)
        self.port.pending = None
        return self.port
