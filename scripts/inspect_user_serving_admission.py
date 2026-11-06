"""Read-only restart diagnostics for an original first-admission transcript.

No POST/PATCH/DELETE, retries, token issuance, host/FD adoption or accounting.
A missing response remains uncertain even when current API state looks later.
This command does not resume the admission or grant cancellation/release rights.
"""

import argparse
import hashlib
import json
import os
import ssl
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.journal import ProtocolError  # noqa: E402
from gpu_platform_agent.scoped_runc import (  # noqa: E402
    directory_identity,
    file_bytes,
    file_identity,
)
from gpu_platform_agent.strict_json import decode_json  # noqa: E402
from gpu_platform_client.client import ApiError, Client  # noqa: E402
from gpu_platform_contracts.planning import canonical  # noqa: E402

from scripts.admit_user_serving import INPUT_CONTRACT, STEPS, private_bytes  # noqa: E402
from scripts.runtime_evidence_directory import current_directory, directory_pin  # noqa: E402

CONTRACT = "gpu-platform-user-serving-admission-inspection/v1"
MAX_FILES = 96
MAX_TOTAL_BYTES = 8 * 1024 * 1024


def check(value):
    if not value:
        raise ValueError("UserServingAdmissionInspectionRejected")


@contextmanager
def transcript_directory(directory, pin):
    """Walk without symlinks, then pin the private transcript leaf.

    Admission already permits shared ancestors on selected durable storage.
    These records grant no authority; do not apply the credential/executable
    ancestor-owner policy to them or chmod the operator's backup filesystem.
    """
    with ExitStack() as stack:
        root = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        stack.callback(os.close, root)
        for part in directory.parts[1:]:
            root = os.open(
                part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=root
            )
            stack.callback(os.close, root)
        check(directory_identity(os.fstat(root)) == pin)
        yield root


def transcript(directory):
    """Bounded, no-symlink private reads; keep inode/content and entry pins."""
    directory = Path(directory)
    pin = directory_pin(directory)
    documents, inventory = {}, {}
    total = 0
    with transcript_directory(directory, pin) as root:
        names = sorted(os.listdir(root))
        check(0 < len(names) <= MAX_FILES)
        for name in names:
            check(name.endswith(".json") and "/" not in name)
            fd = os.open(
                name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=root
            )
            try:
                before = file_identity(os.fstat(fd))
                raw = file_bytes(fd, 1_048_576)
            finally:
                os.close(fd)
            total += len(raw)
            check(total <= MAX_TOTAL_BYTES)
            try:
                value = decode_json(raw, "UserServingAdmissionInspectionRejected")
            except ProtocolError:
                raise ValueError("UserServingAdmissionInspectionRejected") from None
            check(type(value) is dict)
            documents[name[:-5]] = value
            inventory[name] = [before, hashlib.sha256(raw).hexdigest()]
        check(names == sorted(os.listdir(root)))
    current_directory(directory, pin)
    return documents, canonical({"directory_pin": pin, "files": inventory})


def recorded_steps(documents, deployment_id):
    context = documents.get("admission-input", documents.get("preflight"))
    check(type(context) is dict and context["deployment_id"] == deployment_id)
    check(type(context["revision"]) is int and context["revision"] > 0)
    UUID(context["profile_id"])
    if "admission-input" in documents:
        check(context["contract"] == INPUT_CONTRACT)
        check(set(context["key_sha256"]) == set(STEPS))
        if "preflight" in documents:
            old = documents["preflight"]
            check(all(old[k] == context[k] for k in ("deployment_id", "profile_id", "revision")))
            check(
                {k: hashlib.sha256(v.encode("ascii")).hexdigest() for k, v in old["keys"].items()}
                == context["key_sha256"]
            )
    else:
        check(set(context["keys"]) == set(STEPS))
    steps = []
    for index, name in enumerate(STEPS):
        intent, response = documents.get(name + "-intent"), documents.get(name + "-response")
        check(response is None or intent is not None)
        if intent is not None:
            check(index == 0 or STEPS[index - 1] + "-response" in documents)
            check(type(intent["revision"]) is int and intent["revision"] >= 0)
            if "admission-input" in documents:
                check(
                    hashlib.sha256(intent["idempotency_key"].encode("ascii")).hexdigest()
                    == context["key_sha256"][name]
                )
            else:
                check(intent["idempotency_key"] == context["keys"][name])
        steps.append(
            dict(
                step=name,
                local_record=(
                    "response-recorded"
                    if response is not None
                    else "intent-only-outcome-unknown"
                    if intent is not None
                    else "no-intent-recorded"
                ),
            )
        )
    if "reserve-response" in documents:
        check(documents["reserve-response"]["id"] == deployment_id)
    prepared = documents.get("prepare-response")
    original_group = documents.get("actual-group")
    if prepared is not None:
        check(prepared["deployment"]["id"] == deployment_id)
    if original_group is not None:
        check(prepared is not None and original_group["deployment_id"] == deployment_id)
        check(original_group["id"] == prepared["group_id"])
    for name in ("route-response", "start-response", "complete"):
        if name in documents:
            check(original_group is not None)
            row = documents[name]
            check(row["deployment_id"] == deployment_id and row["group_id"] == original_group["id"])
    if "complete" in documents:
        check("start-response" in documents)
    return steps, original_group, prepared


def inspect_admission(owner, operator, directory, deployment_id):
    """Two equal GET observations, not an atomic lease or mutation replay."""
    deployment_id = str(UUID(str(deployment_id)))
    documents, pinned = transcript(directory)
    steps, original_group, prepared = recorded_steps(documents, deployment_id)
    network_steps = []
    for name in ("network_policy", "gateway_policy", "client_policy"):
        intent = documents.get(name + "-intent")
        response = documents.get(name + "-response")
        check(response is None or intent is not None)
        if intent is not None:
            check(original_group is not None and name + "-before" in documents)
            network_steps.append(
                dict(
                    step=name,
                    local_record="response-recorded"
                    if response is not None
                    else "intent-only-outcome-unknown",
                )
            )

    def observe():
        check(transcript(directory)[1] == pinned)
        deployment = owner.serving_deployment(deployment_id)
        check(deployment["id"] == deployment_id and deployment["profile"] == "user-lws-v1")
        check(type(deployment["revision"]) is int and deployment["revision"] > 0)
        values = {"deployment": deployment}
        for name, get in (("group", owner.serving_group), ("route", operator.user_serving_route)):
            try:
                values[name] = get(deployment_id)
            except ApiError as error:
                # 404 is an observation only, never proof of no dispatch/return.
                if error.status != 404:
                    raise
                values[name] = None
        group, route = values["group"], values["route"]
        if group is not None:
            check(group["deployment_id"] == deployment_id)
            UUID(group["id"])
            UUID(group["attempt_id"])
            if prepared is not None:
                check(group["id"] == prepared["group_id"])
            if original_group is not None:
                check(
                    all(group[k] == original_group[k] for k in ("id", "attempt_id", "workload_id"))
                )
        if route is not None:
            check(group is not None and route["deployment_id"] == deployment_id)
            check(route["group_id"] == group["id"])
        return values

    before = observe()
    after = observe()
    check(canonical(before) == canonical(after) and transcript(directory)[1] == pinned)
    # Deliberately omit full responses/bindings, idempotency keys and filenames.
    fields = {
        "deployment": ("id", "state", "revision"),
        "group": ("id", "attempt_id", "workload_id", "state", "lws_uid"),
        "route": (
            "id",
            "group_id",
            "generation",
            "start_requested",
            "dispatch_confirmed",
            "revoked_at",
        ),
    }
    return dict(
        contract=CONTRACT,
        deployment_id=deployment_id,
        transcript_sha256=hashlib.sha256(pinned).hexdigest(),
        steps=steps,
        network_steps=network_steps,
        current_network_policies_observed=False,
        observations={
            name: {field: row[field] for field in fields[name]} if row is not None else None
            for name, row in after.items()
        },
        equal_read_observations=True,
        atomic_snapshot=False,
        missing_response_commit_confirmed=False,
        automatic_retry=False,
        automatic_release=False,
        execution_authorized=False,
        physical_return_verified=False,
        accounting_authority=False,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("url", "deployment-id"):
        parser.add_argument("--" + name, required=True)
    for name in ("ca", "owner-token", "operator-token", "directory"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        url = urlsplit(args.url)
        check(url.scheme == "https" and url.hostname and not url.username and not url.password)
        check(url.path in ("", "/") and not url.query and not url.fragment)
        context = ssl.create_default_context(cadata=private_bytes(args.ca).decode("ascii"))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        tokens = [
            private_bytes(path).decode("ascii").strip()
            for path in (args.owner_token, args.operator_token)
        ]
        check(all(token and not any(c.isspace() for c in token) for token in tokens))
        check(tokens[0] != tokens[1])
        with (
            Client(args.url, tokens[0], verify=context, strict_response_limit=1_048_576) as owner,
            Client(
                args.url, tokens[1], verify=context, strict_response_limit=1_048_576
            ) as operator,
        ):
            result = inspect_admission(owner, operator, args.directory, args.deployment_id)
        print(json.dumps(result))
        return 0
    except Exception:
        print(
            "UserServingAdmissionInspectionRejected; preserve original records; no retry or release performed",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
