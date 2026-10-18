"""Official original observer binding; reuse outbox, never enroll or sample.

SQLite connections are opened/closed on each calling worker, never transferred
between worker threads. Local durable copy does not require a reachable server.
Only explicit flush uses the existing authenticated head/ACK/archive path.
"""

import ipaddress
import json
import os
from contextlib import contextmanager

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
from gpu_platform_agent.runtime_dispatch_journal import binding as scope_binding
from gpu_platform_agent.runtime_gsp_observation import (
    OriginalGSPObservationPublisher,
    bound_outbox,
)
from gpu_platform_agent.runtime_gsp_raw import OriginalGSPRawJournal, check, closed
from gpu_platform_agent.scoped_runc import DirectoryPin, directory_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json


def inputs(value):
    """Same closed existing-observer descriptor for startup and raw recovery."""
    check(type(value) is dict and len(canonical(value)) <= 65536)
    value = decode_json(canonical(value), "GSP observer")
    shape(value, "directory registration_file registration_sha256 key_file transport")
    for name in ("directory", "registration_file", "key_file"):
        path_parts(value[name])
    sha(value["registration_sha256"])
    p = value["transport"]
    shape(
        p,
        "server token_file"
        + (" ca_file ca_sha256" if "ca_file" in p or "ca_sha256" in p else "")
        + (" connect_address" if "connect_address" in p else ""),
    )
    path_parts(p["token_file"])
    binding.destination(dict(server=p["server"], ca_sha256=p.get("ca_sha256")))
    if p["server"].startswith("https:"):
        path_parts(p["ca_file"])
    else:
        check(set(p) == {"server", "token_file"})
    if "connect_address" in p:
        check(ipaddress.ip_address(p["connect_address"]).is_loopback)
    return value


class OriginalGSPObserverRelay:
    @closed
    def __init__(self, recorder, value, bootstrap_sha256):
        check(type(recorder) is OriginalGSPRawJournal and recorder.pid == os.getpid())
        sha(bootstrap_sha256)
        self.recorder, self.pid = recorder, os.getpid()
        self.value = inputs(value)
        self.raw = canonical(self.value)
        self.bootstrap_sha256 = bootstrap_sha256
        self.body = bootstrap.receipt(str(recorder.journal.directory), bootstrap_sha256)
        self.body_raw = canonical(self.body)
        check(self.body["target_sha256"] == recorder.target.sha256)
        check(self.body["public_key"] == public_key(recorder.journal.key))
        check(
            scope_binding(recorder.target, self.body["custody_sha256"]) == recorder.journal.binding
        )
        self.bound = None

    def __repr__(self):
        return "OriginalGSPObserverRelay(<diagnostic only; no credentials>)"

    def _owned(self):
        # BEFORE any inherited locks/SQLite, including terminal diagnostic copy.
        check(self.pid == os.getpid() == self.recorder.pid)
        check(self.recorder.pin == self.recorder._policy())
        check(canonical(self.value) == self.raw and canonical(self.body) == self.body_raw)
        check(
            bootstrap.receipt(str(self.recorder.journal.directory), self.bootstrap_sha256)
            == self.body
        )

    @contextmanager
    def _box(self):
        self._owned()
        v, p = self.value, self.value["transport"]
        box = None
        try:
            with self.recorder.owner.metadata:
                self._owned()
                if self.bound is not None:
                    policy = json.loads(self.bound)
                    check(self.recorder.journal.state().get("gsp_relay_binding") == policy)
                    pins = policy["outbox"]
                    with opened(pins["directory"], directory=True) as fd:
                        DirectoryPin(**pins["directory_pin"]).matches(fd)
                        st = os.stat("observation.sqlite", dir_fd=fd, follow_symlinks=False)
                        check(st.st_nlink == 1)
                        check(
                            dict(
                                zip(
                                    ("device", "inode", "owner", "mode"),
                                    directory_identity(st),
                                    strict=True,
                                )
                            )
                            == pins["database_pin"]
                        )
                files = [v["registration_file"], v["key_file"], p["token_file"]]
                if "ca_file" in p:
                    files.append(p["ca_file"])
                check(self.body["key_file"] not in files)
                registered = read_registration(v["registration_file"])
                check(digest(registered) == v["registration_sha256"])
                reg = registered["registration"]
                check(reg["public_key"] != self.body["public_key"])
                check(all(self.recorder.journal.binding[k] == x for k, x in reg["scope"].items()))
                check(self.recorder.target.pod_uid in registered["pod_uids"])
                key = bootstrap.key_at(v["key_file"])
                token = read_private_token(p["token_file"])
                box = ObservationOutbox.existing_writer(v["directory"], registered, key)
                if self.bound is not None:
                    bound_outbox(box, policy)
                remote = ObservationRemote(
                    p["server"],
                    token,
                    **{k: p[k] for k in ("ca_file", "ca_sha256", "connect_address") if k in p},
                )
            yield box, remote
            with self.recorder.owner.metadata:
                self._owned()
                check(read_registration(v["registration_file"]) == registered)
                check(bootstrap.key_at(v["key_file"]) == key)
                check(read_private_token(p["token_file"]) == token)
                if self.bound is not None:
                    check(
                        self.recorder.journal.state().get("gsp_relay_binding")
                        == json.loads(self.bound)
                    )
                    bound_outbox(box, json.loads(self.bound))
        finally:
            if box is not None:
                box.close()

    @closed
    def bind(self, *, expected_head):
        self._owned()
        p = self.value["transport"]
        with self.recorder.owner.metadata, self._box() as (box, _):
            policy = OriginalGSPObservationPublisher(self.recorder, box).bind(
                dict(server=p["server"], ca_sha256=p.get("ca_sha256")), expected_head=expected_head
            )
            encoded = canonical(policy)
            check(self.bound is None or self.bound == encoded)
            self.bound = encoded
            return policy

    @closed
    def copy(self):
        self._owned()
        check(self.bound is not None)
        with self.recorder.owner.metadata, self._box() as (box, _):
            return OriginalGSPObservationPublisher(self.recorder, box).copy()

    @closed
    def flush(self):
        self._owned()
        check(self.bound is not None)
        with self._box() as (box, remote):
            with self.recorder.owner.metadata:
                copied = OriginalGSPObservationPublisher(self.recorder, box).copy()
            # No creator/authority metadata lock held during network IO.
            result = box.flush(remote, verify_archives=True)
            return copied | {"delivered": result["delivered"]}
