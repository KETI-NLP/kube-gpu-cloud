"""Sign a same-boot device probe in the current registered source context."""

import os
import re
from pathlib import Path

from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.incident_driver import read_key
from gpu_platform_agent.incident_maintenance import snapshot_devices
from gpu_platform_agent.incident_pre_native import (
    PreNativeProbeRemote,
    observe,
    probe,
    qualify,
    selected,
)
from gpu_platform_agent.runtime_gpu_driver import _library_sha256
from gpu_platform_agent.runtime_gpu_host_runtime import _configured
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_evidence import digest
from gpu_platform_evidence import incident_pre_native as contract
from gpu_platform_evidence.node_observation import public_key, require, shape


def probe_original(value, ready, raw_ready, *, plan_only=False, expected_scope_sha256=None):
    shape(value, "deploymentId incidentId server address caPath caSHA keyPath tokenPath")
    # A hostPID Pod can see systemd while still using the Pod's mount namespace.
    # Reject that transport before opening the registered source's credentials.
    for namespace in ("mnt", "pid", "user"):
        if not os.path.samefile(f"/proc/1/ns/{namespace}", f"/proc/thread-self/ns/{namespace}"):
            raise ValueError(f"IncidentProbeRequiresHostNamespace:{namespace}")
    require(Path(value["keyPath"]).parent == Path(value["tokenPath"]).parent)
    require(Path(value["keyPath"]).is_relative_to("/var/lib/gpu-platform"))
    key = read_key(Path(value["keyPath"]), persistent=True)
    remote = PreNativeProbeRemote(
        AuthorityRemote(
            "release",
            value["server"],
            read_token(Path(value["tokenPath"])),
            ca_file=value["caPath"],
            ca_sha256=value["caSHA"],
            connect_address=value["address"],
        ),
        value["deploymentId"],
    )
    base = selected(remote.view())
    require(base["incident_id"] == value["incidentId"] and base["public_key"] == public_key(key))
    if expected_scope_sha256 is not None:
        require(digest(base) == expected_scope_sha256)
    original, *_ = _configured(ready["originals"]["startup"], readonly=True)
    try:
        require(base["original"]["native_attempt_id"] == original.header["attempt_id"])
        triplet = {"amd64": "x86_64", "arm64": "aarch64"}[base["original"]["node"]["architecture"]]
        candidates = [
            path
            for path in (Path("/usr/lib") / f"{triplet}-linux-gnu").iterdir()
            if re.fullmatch(r"libcuda\.so\.[0-9]+(?:\.[0-9]+)*", path.name)
            and not path.is_symlink()
        ]
        (library,) = candidates
        with opened(str(library), directory=False) as fd:
            fingerprint = _library_sha256(fd)
        binding = dict(
            **base,
            host=snapshot_devices(base["device_uuids"]),
            library=str(library),
            library_sha256=fingerprint,
        )
        contract.scope(binding)
        relative = "incident-probe-" + value["incidentId"]
        previous = original.directory / relative
        if previous.exists():
            with SignedDispatchJournal(previous, binding, key, contract=contract) as legacy:
                require(legacy.state()["sequence"] == 0)
        if plan_only:
            witness = observe(original, binding, raw_ready)
            qualify(original, binding, raw_ready, None, witness)
            return dict(node_uid=base["node_uid"], ready_for_signed_probe=True, gpu_invoked=False)
        # The probe directory must be a sibling of journal, since creating it
        # inside the original S1 directory changes that directory's link count.
        directory = original.directory.parents[2] / relative
        result = probe(
            directory,
            binding,
            key,
            remote,
            original,
            raw_ready,
            create=not directory.exists(),
        )
        state = contract.replay(result, binding, base["public_key"])
        require(state["sequence"] == 4 and state["qualification"] is not None)
        return result
    finally:
        original.close()
