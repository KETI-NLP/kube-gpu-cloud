"""Scoped worker Pod replacement and read-only reconciliation of original intent.

Reuse the accepted supply guard, UID/RV DELETE, lock, journal and Ready checks.
This is process recovery evidence, never physical return or in-flight acceptance.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

from gpu_platform_evidence import canonical, digest

from scripts import run_pilot_access_supply as supply
from scripts.exact_artifact_files import read_private
from scripts.run_release_pilot_credential_operator import _directory, _intent, _lock, _name
from scripts.run_release_pilot_scope_operator import _unique_json
from scripts.update_release_pilot_secret import check, command, object_get

CONTRACT = "gpu-platform-pilot-worker-recovery/v1"
WORKERS = frozenset(supply.runtime.DEPLOYMENTS) - {supply.API}


def now():
    return datetime.now(UTC)


def ready(api, value, name):
    check(name in WORKERS, "WorkerRecoveryTargetInvalid")
    row = value["deployments"][name]
    spec = row["original"]
    metadata = spec["template"]["metadata"]
    return supply.runtime._ready_evidence(
        api.base,
        value["target"]["namespace"],
        name,
        row["uid"],
        supply.runtime._image_rows(spec)[0][2],
        value["target"]["runtime_image_id"],
        metadata["labels"]["gpu-platform.example/release"],
        metadata["annotations"]["gpu-platform.dev/release-manifest-sha256"],
        value["target"]["node"],
        runner=api._run,
        expected_spec_sha256=digest(spec),
    )


def recover(
    api, history, value, name, directory, deadline, *, observe=False, clock=now, pause=time.sleep
):
    """Explicit one-shot DELETE, or read-only observation of the same durable intent.

    A lost response/timeout/child exit must use observe=True and the same directory.
    Even if the original Pod remains, observation never reissues DELETE. The
    application and physical/accounting invariants require separate checks.
    """
    check(name in WORKERS and type(observe) is bool, "WorkerRecoveryTargetInvalid")
    check(0 < (deadline - clock()).total_seconds() <= 120, "WorkerRecoveryDeadlineInvalid")
    directory = _directory(directory)
    with _lock(directory):
        step = "worker-pod-restart"
        path = directory / ("intent-" + step + ".json")
        api.guard(history.events)
        namespace = value["target"]["namespace"]
        if observe:
            intent = _unique_json(read_private(path, maximum=65536), "WorkerRecoveryIntentInvalid")
            check(
                set(intent) == {"contract", "operator_plan_sha256", "step", "body"}
                and intent["contract"] == CONTRACT
                and intent["operator_plan_sha256"] == value["plan_sha256"]
                and intent["step"] == step,
                "WorkerRecoveryIntentChanged",
            )
            body = intent["body"]
            check(
                set(body) == {"worker", "before", "path", "options"}
                and body["worker"] == name
                and body["before"]["deployment_uid"] == value["deployments"][name]["uid"]
                and body["before"]["image_id"] == value["target"]["runtime_image_id"]
                and body["options"]
                == dict(
                    apiVersion="v1",
                    kind="DeleteOptions",
                    preconditions=dict(
                        uid=body["before"]["pod_uid"],
                        resourceVersion=body["options"]
                        .get("preconditions", {})
                        .get("resourceVersion"),
                    ),
                )
                and isinstance(body["options"]["preconditions"]["resourceVersion"], str)
                and bool(body["options"]["preconditions"]["resourceVersion"])
                and body["path"].startswith(f"/api/v1/namespaces/{namespace}/pods/")
                and _name(body["path"].removeprefix(f"/api/v1/namespaces/{namespace}/pods/")),
                "WorkerRecoveryIntentChanged",
            )
            before = body["before"]
        else:
            check(not path.exists() and not path.is_symlink(), "WorkerRecoveryIntentExists")
            before = ready(api, value, name)
            check(before is not None, "WorkerRecoveryNotReady")
            pods = object_get(api.base, f"/api/v1/namespaces/{namespace}/pods", runner=api._run)[
                "items"
            ]
            found = [p for p in pods if p["metadata"]["uid"] == before["pod_uid"]]
            check(len(found) == 1, "WorkerRecoveryPodChanged")
            meta = found[0]["metadata"]
            native_path = f"/api/v1/namespaces/{namespace}/pods/{meta['name']}"
            check(
                command(
                    [*api.base, "auth", "can-i", "delete", "pod/" + meta["name"], "-n", namespace],
                    runner=api._run,
                )
                == b"yes\n",
                "WorkerRecoveryAccessDenied",
            )
            options = dict(
                apiVersion="v1",
                kind="DeleteOptions",
                preconditions=dict(uid=meta["uid"], resourceVersion=meta["resourceVersion"]),
            )
            body = dict(worker=name, before=before, path=native_path, options=options)
            _intent(directory, value, step, body, contract=CONTRACT)
            api.guard(history.events)
            current = object_get(api.base, native_path, runner=api._run)["metadata"]
            check(
                all(current.get(k) == meta[k] for k in ("uid", "resourceVersion"))
                and not current.get("deletionTimestamp")
                and clock() < deadline,
                "WorkerRecoveryPodChanged",
            )
            command(
                [*api.base, "delete", "--raw", native_path, "-f", "-"],
                body=canonical(options),
                runner=api._run,
            )
        while clock() < deadline:
            api.guard(history.events)
            after = ready(api, value, name)
            if after is not None and after["pod_uid"] != before["pod_uid"]:
                check(
                    all(
                        after[k] == before[k]
                        for k in ("deployment_uid", "replicaset_uid", "image_id")
                    ),
                    "WorkerRecoveryControllerChanged",
                )
                return dict(
                    contract=CONTRACT,
                    worker=name,
                    before=before,
                    after=after,
                    read_only_reconciliation=observe,
                    physical_or_accounting_authority=False,
                    in_flight_acceptance=False,
                )
            pause(0.25)
        raise ValueError("WorkerRecoveryObservationExpiredNotTerminal")
