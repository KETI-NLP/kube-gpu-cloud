"""Copy original committed GSP raw after owner loss, NEVER resume a sensor.

Existing signed bootstrap/S1 and its exclusive writer lock are read-only.
Only the prospectively bound observer/key/epoch/outbox/destination may deliver.
The native private key, runtime, process, GPU and missing End are not touched.
"""

import argparse
import json
import os
import sys
import threading

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import gsp_relay_binding as binding
from gpu_platform_evidence.node_observation import public_key, sha, shape

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.observation_outbox import (
    ObservationOutbox,
    read_private_token,
    read_registration,
)
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_agent.runtime_allocation_recovery import _OriginalRawJournal
from gpu_platform_agent.runtime_gsp_observation import bound_outbox, copy_rows, projection_rows
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    directory_identity,
    file_bytes,
    opened,
    path_parts,
)
from gpu_platform_agent.strict_json import decode_json

PROFILE = "gpu-platform-original-gsp-raw-recovery/v1"


class GSPRecoveryError(ValueError):
    def __init__(self):
        super().__init__("OriginalGSPRawRecoveryRejected")


def check(value):
    if not value:
        raise GSPRecoveryError()


def inputs(value):
    try:
        check(type(value) is dict and len(canonical(value)) <= 65536)
        value = decode_json(canonical(value), "GSP raw recovery")
        shape(value, "profile directory bootstrap_sha256 observer")
        check(value["profile"] == PROFILE)
        path_parts(value["directory"])
        sha(value["bootstrap_sha256"])
        observer = value["observer"]
        shape(observer, "directory registration_file registration_sha256 key_file transport")
        for name in ("directory", "registration_file", "key_file"):
            path_parts(observer[name])
        sha(observer["registration_sha256"])
        transport = observer["transport"]
        shape(
            transport,
            "server token_file"
            + (" ca_file ca_sha256" if "ca_file" in transport or "ca_sha256" in transport else "")
            + (" connect_address" if "connect_address" in transport else ""),
        )
        path_parts(transport["token_file"])
        binding.destination(dict(server=transport["server"], ca_sha256=transport.get("ca_sha256")))
        if transport["server"].startswith("https:"):
            path_parts(transport["ca_file"])
        else:
            check(set(transport) == {"server", "token_file"})
        if "connect_address" in transport:
            import ipaddress

            check(ipaddress.ip_address(transport["connect_address"]).is_loopback)
        return value
    except Exception:
        raise GSPRecoveryError() from None


class RuntimeGSPRawRecovery(_OriginalRawJournal):
    def __init__(self, value, *, remote=None):
        super().__init__()
        self.owner = os.getpid(), threading.get_native_id()
        try:
            state = self._open_journal(inputs(value))
            check(self.body.get("gpu_managed") is True and "sandbox_spec" not in self.body)
            self.policy = state.get("gsp_relay_binding")
            check(self.policy is not None)  # No retrospective source/epoch binding.
            declared = self.value["observer"]
            p = declared["transport"]
            check(declared["directory"] == self.policy["outbox"]["directory"])
            check(declared["registration_sha256"] == digest(self.policy["registration"]))
            check(
                dict(server=p["server"], ca_sha256=p.get("ca_sha256")) == self.policy["destination"]
            )
            credential_files = [
                declared["registration_file"],
                declared["key_file"],
                p["token_file"],
            ]
            if "ca_file" in p:
                credential_files.append(p["ca_file"])
            check(self.body["key_file"] not in credential_files)
            self._files()  # Exact existing destination BEFORE any credentials/connection.
            self.registered = read_registration(declared["registration_file"])
            check(self.registered == self.policy["registration"])
            self.key = bootstrap.key_at(declared["key_file"])  # EXISTING OBSERVER key only.
            check(public_key(self.key) == self.registered["registration"]["public_key"])
            self.token = read_private_token(p["token_file"])
            self.source = ObservationOutbox.existing_writer(
                declared["directory"], self.registered, self.key
            )
            self.box = self.source
            if remote is None:
                remote = ObservationRemote(
                    p["server"],
                    self.token,
                    **{k: p[k] for k in ("ca_file", "ca_sha256", "connect_address") if k in p},
                )
            check(type(remote) is ObservationRemote)
            self.remote = remote
            self.remote_pin = remote, remote.http, remote.server, remote.token
            self.current()
        except Exception:
            self.close()
            raise GSPRecoveryError() from None

    def __repr__(self):
        return "RuntimeGSPRawRecovery(<historical diagnostic only>)"

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()) and not self.closed)

    def _files(self):
        policy = self.policy["outbox"]
        with opened(policy["directory"], directory=True) as fd:
            DirectoryPin(**policy["directory_pin"]).matches(fd)
            info = os.stat("observation.sqlite", dir_fd=fd, follow_symlinks=False)
            self._private(info)
            check(
                dict(
                    zip(("device", "inode", "owner", "mode"), directory_identity(info), strict=True)
                )
                == policy["database_pin"]
            )

    def current(self):
        self._owned()
        self._native_current()  # Original immutable files/lock, NOT live GPU permission.
        self._files()
        check(self.box is self.source)
        check(
            self.remote_pin
            == (self.remote, self.remote.http, self.remote.server, self.remote.token)
        )
        declared, p = self.value["observer"], self.value["observer"]["transport"]
        check(self.remote.server == p["server"] and self.remote.token == self.token)
        check(
            read_registration(declared["registration_file"])
            == self.registered
            == self.policy["registration"]
        )
        check(bootstrap.key_at(declared["key_file"]) == self.key == self.box.private_key)
        check(read_private_token(p["token_file"]) == self.token)
        bound_outbox(self.box, self.policy)

    def _recover(self):
        self.current()
        bundle, state = self._snapshot()
        check(state.get("gsp_relay_binding") == self.policy)
        rows = projection_rows(bundle, self.target.pod_uid, self.registered)
        result = copy_rows(self.box, rows, before_append=self.current)
        self.current()
        check(self._snapshot()[0] == bundle)
        return dict(
            contract=PROFILE,
            target_sha256=self.target.sha256,
            bootstrap_sha256=self.value["bootstrap_sha256"],
            **result,
            original_source_authenticated=False,
            execution_enabled=False,
            accounting_eligible=False,
            release_verified=False,
        )

    def recover(self):
        try:
            self._owned()  # BEFORE inherited locks/SQLite in a fork/foreign thread.
            with self.mutex:
                return self._recover()
        except Exception:
            raise GSPRecoveryError() from None

    def flush(self):
        try:
            self._owned()
            with self.mutex:
                self._recover()
                result = self.box.flush(self.remote, verify_archives=True)
                self.current()
                return self._recover() | {"delivered": result["delivered"]}
        except Exception:
            raise GSPRecoveryError() from None

    def close(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        super().close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--flush", action="store_true")
    args = parser.parse_args(argv)
    recovery = None
    try:
        with opened(args.input, directory=False) as fd:
            value = decode_json(file_bytes(fd, 65536), "GSP raw recovery")
        recovery = RuntimeGSPRawRecovery(value)
        result = recovery.flush() if args.flush else recovery.recover()
    except Exception:
        print("OriginalGSPRawRecoveryRejected", file=sys.stderr)
        return 1
    finally:
        if recovery is not None:
            recovery.close()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
