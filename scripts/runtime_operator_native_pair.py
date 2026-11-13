"""Two original terminal-authenticated SSH owners for the EXISTING pilot driver.

Caller retains this object, all pending authentication and the returned driver.
No discovery/reconnect/automatic cleanup, credential issuance or new accountant.
"""

import copy
import os
import re
import threading
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical

from scripts.runtime_evidence_directory import create_directory, current_directory, directory_pin
from scripts.runtime_first_pilot_driver import FirstPilotDriver
from scripts.runtime_original_installer_startup import (
    OriginalInstallerStartup,
    packet,
    validate_packet,
)
from scripts.runtime_ssh_installer_transport import OriginalSSHInstallerTransport, command
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, terminal_password


def check(value):
    if not value:
        raise ValueError("OriginalOperatorNativePairRejected")


def validate_rows(rows):
    check(type(rows) is list and len(rows) == 2)
    for row in rows:
        check(type(row) is dict and set(row) == {"name", "plan", "expected"})
        check(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", row["name"]) is not None)
        command(row["plan"], purpose="native")  # Validate BOTH before directories/prompt/launch.
        check(row["plan"]["sudo"] is True and row["plan"]["user"] != "root")
        expected = row["expected"]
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
            check(str(UUID(expected[key])) == expected[key])
        check(expected["boot_id"] == row["plan"]["boot_id"])
        check(expected["attempt_id"] == row["plan"]["attempt_id"])
        check(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", expected["namespace"]) is not None
        )
        check(expected["namespace"] != "kube-system")
        check(
            type(expected["executor_subject"]) is str
            and 0 < len(expected["executor_subject"]) <= 256
        )
    for key in ("cluster_uid", "namespace", "namespace_uid", "executor_subject"):
        check(rows[0]["expected"][key] == rows[1]["expected"][key])
    check(len({r["name"] for r in rows}) == len({r["plan"]["host"] for r in rows}) == 2)
    for key in ("node_uid", "attempt_id"):
        check(len({r["expected"][key] for r in rows}) == 2)


class OriginalOperatorNativePair:
    @classmethod
    def from_inputs(cls, rows, inputs, *args, **kwargs):
        """Bind native subject/namespace from current caller-owned declarations.

        Transport diagnostics carry MANAGEMENT identity, not native authority.
        The supplied current callback must authenticate that management actor
        independently. Native token/current authorization remains in the frame.
        Both complete packets are checked before any output directory or SSH.
        No private declarations, token or packet is retained by this adapter.
        """
        validate_rows(rows)
        check(type(inputs) is dict and set(inputs) == {r["name"] for r in rows})
        bound, declarations = copy.deepcopy((rows, inputs))
        for row in bound:
            value = declarations[row["name"]]
            check(type(value) is dict)
            check(
                all(
                    value["target"][k] == row["expected"][k]
                    for k in ("cluster_uid", "node_uid", "boot_id")
                )
            )
            check(value["attempt_id"] == row["plan"]["attempt_id"])
            namespace = value["user_runtime"]["namespace"]
            check(type(namespace) is dict and set(namespace) == {"name", "uid"})
            row["expected"].update(
                namespace=namespace["name"],
                namespace_uid=namespace["uid"],
                executor_subject=value["executor_subject"],
            )
            check(
                value["prefix"] == row["plan"]["prefix"]
                and value["manifest_sha256"] == row["plan"]["manifest_sha256"]
            )
            validate_packet(
                packet(value),
                row["expected"],
                credential_stage="/run/gp-original-ssh-stage-"
                + UUID(row["plan"]["attempt_id"]).hex,
            )
        return cls(bound, *args, **kwargs)

    def __init__(
        self,
        rows,
        check_current,
        fresh_identity,
        observer,
        directory,
        *,
        password_reader=terminal_password,
    ):
        self.rows = copy.deepcopy(rows)
        validate_rows(self.rows)
        check(all(callable(v) for v in (check_current, fresh_identity, password_reader)))
        check(
            all(
                callable(getattr(observer, k, None))
                for k in ("preflight", "prepare", "ready", "advance_once")
            )
        )
        self.check_current, self.fresh_identity = check_current, fresh_identity
        self.password_reader, self.observer = password_reader, observer
        self.directory = create_directory(Path(directory))
        self.directory_pin = directory_pin(self.directory)
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.transports, self.startups = {}, {}
        self.index, self.rejected, self.driver_attempted = 0, False, False
        self.driver = None
        self.policy = (
            canonical(self.rows),
            id(check_current),
            id(fresh_identity),
            id(password_reader),
            id(observer),
            str(self.directory),
            self.directory_pin,
        )
        self.objects = self._objects()

    def _objects(self):
        return (
            tuple((k, id(v)) for k, v in self.transports.items()),
            tuple((k, id(v)) for k, v in self.startups.items()),
            id(self.driver),
        )

    def _owner(self):
        check(self.pid == os.getpid() and self.tid == threading.get_native_id())
        check(not self.rejected and self.objects == self._objects())
        check(
            self.policy
            == (
                canonical(self.rows),
                id(self.check_current),
                id(self.fresh_identity),
                id(self.password_reader),
                id(self.observer),
                str(self.directory),
                self.directory_pin,
            )
        )
        current_directory(self.directory, self.directory_pin)

    def _current_row(self, row):
        self._owner()
        check(self.check_current(row) is True)
        self._owner()
        return True

    def _fresh_row(self, row):
        self._owner()
        result = self.fresh_identity(row)
        self._owner()
        return result

    def authenticate_next(self, *, timeout=30):
        """At most one node step; pending reuses the SAME gate/Popen, no send."""
        self._owner()
        check(self.index < 2 and not self.driver_attempted)
        row = self.rows[self.index]
        uid = row["expected"]["node_uid"]
        try:
            self._current_row(row)
            if uid not in self.transports:
                transport = OriginalSSHInstallerTransport(
                    row["plan"],
                    lambda: self._current_row(row),
                    self.directory / row["name"],
                    sudo_password_reader=lambda _: self.password_reader(
                        row["name"] + " sudo 비밀번호 (저장 안 함): "
                    ),
                    purpose="native",
                )
                self.transports[uid] = transport
                self.objects = self._objects()  # Retain even when authentication fails.
                startup = transport.launch_once(
                    lambda: self._fresh_row(row), row["expected"], timeout=timeout
                )
            else:
                transport = self.transports[uid]
                startup = transport.finish_authentication(timeout=timeout)
            check(
                type(startup) is OriginalInstallerStartup and startup.port.child is transport.child
            )
            check(not startup.write_attempted)
            self.startups[uid] = startup
            self.index += 1
            self.objects = self._objects()
            self._owner()
            return uid
        except SudoAuthenticationPending:
            raise  # Never discard or relaunch the original authentication.
        except BaseException:
            self.rejected = True  # No automatic close/kill/refund of either owner.
            raise

    def create_driver_once(self):
        self._owner()
        check(self.index == 2 and len(self.startups) == 2 and not self.driver_attempted)
        for row in self.rows:
            check(self.check_current(row) is True)
            self.transports[row["expected"]["node_uid"]].current()
        self._owner()
        self.driver_attempted = True
        self.driver = FirstPilotDriver(
            self.startups,
            self.observer,
            {r["expected"]["node_uid"]: r["expected"]["boot_id"] for r in self.rows},
            self.directory / "driver",
        )
        self.objects = self._objects()
        return self.driver
