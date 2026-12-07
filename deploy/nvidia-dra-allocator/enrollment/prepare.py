"""Prepare this node's allocation signing material. Publish only the registration request."""

import hashlib
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from uuid import UUID


def prepare_request(config, parent, boot_id, node_name):
    from gpu_platform_agent import runtime_allocation_material as material
    from gpu_platform_agent.runtime_sandbox_service import BundleParentPin
    from gpu_platform_evidence import digest

    template = config["registration"]
    source = template["registration"]
    if node_name != config["node"] or boot_id != source["scope"]["boot_id"]:
        raise ValueError("NodeIdentityChanged")
    parent.mkdir(mode=0o700, exist_ok=True)
    parent_pin = asdict(BundleParentPin.capture(str(parent)))
    leaf = (
        parent / f"allocation-material-{UUID(source['source_id']).hex}-{UUID(source['epoch']).hex}"
    )
    if leaf.exists():
        manifest = json.loads((leaf / material.NAME).read_bytes())
        pinned = {k: v for k, v in manifest.items() if k != "files"}
        pinned["manifest_sha256"] = digest(manifest)
    else:
        if config.get("expected_registration_digest"):
            raise ValueError("EnrolledMaterialMissing")
        pinned = material.prepare(
            {
                "profile": material.PROFILE,
                "parent": str(parent),
                "parent_pin": parent_pin,
                "project_id": config["project_id"],
                "reason": config["reason"],
                "registration": template,
            }
        )["material"]
    volume = config.get("enrolled_volume")
    if pinned["directory"] != str(leaf) or (not volume and pinned["parent_pin"] != parent_pin):
        raise ValueError("MaterialDirectoryChanged")
    if volume and not config.get("expected_registration_digest"):
        raise ValueError("EnrolledRegistrationRequired")
    registered, request, _ = material._load(
        pinned, enrolled_volume_request_sha256=volume["request_sha256"] if volume else None
    )
    expected = {
        **template,
        "registration": {**source, "public_key": registered["registration"]["public_key"]},
    }
    if (
        expected != registered
        or request["values"]["project_id"] != config["project_id"]
        or request["values"]["reason"] != config["reason"]
    ):
        raise ValueError("OriginalRegistrationChanged")
    if (
        config.get("expected_registration_digest")
        and digest(registered) != config["expected_registration_digest"]
    ):
        raise ValueError("EnrolledRegistrationChanged")
    if config.get("prepare_outbox") is True:
        from gpu_platform_agent.dra_allocation_capture import source_outbox

        box = source_outbox(
            parent / ("outbox-" + source["epoch"]),
            registered,
            leaf / "private.key",
            initialize=True,
        )
        try:
            if box.status()["quarantined"]:
                raise ValueError("DRAAllocationOutboxQuarantined")
        finally:
            box.close()
    return request


def capture_writer_response(config, parent, registered):
    from gpu_platform_agent.authority_relay import AuthorityRemote, read_token
    from gpu_platform_agent.dra_allocation_capture import append_transition, source_outbox
    from gpu_platform_agent.node_journal import private_read, write_new
    from gpu_platform_agent.strict_json import decode_json

    capture = config["capture"]
    authority = capture["authority"]
    identity = capture["identity"]
    source = registered["registration"]
    if (
        identity["pool"] != config["node"]
        or identity["bootID"] != source["scope"]["boot_id"]
        or identity["deviceUUID"] not in source["devices"]
        or capture["phase"] not in {"prepared", "unprepared"}
        or capture["context"]["allocation"]["node_uid"] != source["scope"]["node_uid"]
    ):
        raise ValueError("CaptureNodeOrScopeChanged")
    record = decode_json(Path("/receipt/record.json").read_bytes(), "writer response")
    leaf = (
        parent / f"allocation-material-{UUID(source['source_id']).hex}-{UUID(source['epoch']).hex}"
    )
    ca = Path("/input/central-ca.pem").read_bytes()
    if hashlib.sha256(ca).hexdigest() != capture["api_ca_sha256"]:
        raise ValueError("AuthorityCAMismatch")
    ca_path = parent / ("authority-ca-" + capture["api_ca_sha256"] + ".pem")
    try:
        write_new(ca_path, ca)
    except FileExistsError:
        if private_read(ca_path, 65536) != ca:
            raise ValueError("RetainedAuthorityCAChanged") from None
    remote = AuthorityRemote(
        "allocation",
        f"https://gpu-platform-api.{capture['api_namespace']}.svc.cluster.local:8443",
        read_token(leaf / "source.token"),
        connect_address=capture["api_service_ip"],
        ca_file=str(ca_path),
        ca_sha256=capture["api_ca_sha256"],
    )
    box = source_outbox(parent / ("outbox-" + source["epoch"]), registered, leaf / "private.key")
    try:
        result = append_transition(
            box,
            capture["context"],
            record["receipt"],
            record["before"],
            authority,
            capture["driver_proof"],
            identity,
            closed=capture["phase"] == "unprepared",
        )
        result["delivery"] = box.flush(remote)
        return result
    finally:
        box.close()


if __name__ == "__main__":
    archive = Path("/input/source.zip")
    if archive.is_file():
        if (
            hashlib.sha256(archive.read_bytes()).hexdigest()
            != Path("/input/source.sha256").read_text()
        ):
            raise ValueError("PackageDigestChanged")
        sys.path.insert(0, str(archive))
    from gpu_platform_evidence import canonical

    config = json.loads(Path("/input/registration.json").read_bytes())
    request = prepare_request(
        config,
        Path("/data/source"),
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        os.environ["NODE_NAME"],
    )
    if config.get("capture"):
        request = capture_writer_response(
            config, Path("/data/source"), request["values"]["registration"]
        )
    result = canonical(request)
    if len(result) > 4096:
        raise ValueError("PublicRegistrationTooLarge")
    Path("/dev/termination-log").write_bytes(result)
