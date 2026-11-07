"""Local same-gateway recovery plan and durable CAS core, not a live CLI.

The live adapter MUST verify original CREATE/CAS custody, current identity and
permissions, peer ownership/TLS, and positive retired runtime/DB-consumer
quiescence. A saved plan, API404 or TEST adapter is not that authority. This
module never rotates credentials, deletes projections or performs accounting.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import os
from contextlib import contextmanager
from uuid import UUID

from gpu_platform_evidence import canonical, digest

from scripts import release_pilot_serving_gateway as gateway
from scripts.exact_artifact_files import read_private
from scripts.install_release_pilot_bundle import accepted, object_key, unique_json
from scripts.release_pilot_kubernetes_bundle import _write_new
from scripts.run_release_pilot_credential_operator import (
    _fsync_directory,
    _intent,
    _lock,
)
from scripts.run_release_pilot_scope_operator import _existing_directory

CONTRACT = "gpu-platform-pilot-gateway-recovery-core/v1"
MARKER = "gpu-platform.dev/gateway-recovery"
ROLES = ("api", "user-serving-worker")
ORDER = ("pause-api", "pause-worker", "policy", "resume-api", "resume-worker")
MAX_PRIVATE = 16 * 1048576


def _directory(path):
    """Gateway journals may be durable; retain canonical owner-only inode rules."""
    value = _existing_directory(path)
    check(value.resolve() == value, "PrivateDirectoryRequired")
    return value


def check(condition, code):
    if not condition:
        raise ValueError("GatewayRecovery" + code)


def startup_source(value):
    """Only the bounded pre-config CPU wait differs from the original source."""
    source = value["parent"]["startup_source"]
    update = value.get("runtime_update", {})
    if "startup_wait_seconds" in update:
        seconds = update["startup_wait_seconds"]
        check(type(seconds) is int and 300 <= seconds <= 1800, "StartupBudgetInvalid")
        before = ("wait_seconds=240", "1 <= wait_seconds <= 300")
        check(all(source.count(fragment) == 1 for fragment in before), "StartupSourceUnsupported")
        source = source.replace(before[0], "wait_seconds=" + str(seconds)).replace(
            before[1], "1 <= wait_seconds <= " + str(seconds)
        )
    if "schema_version" in update:
        from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION

        version = update["schema_version"]
        original = value["parent"]["configuration"]["schema_version"]
        check(
            type(version) is int
            and version == SCHEMA_VERSION
            and type(original) is int
            and 66 <= original <= version,
            "StartupSchemaInvalid",
        )
        schema_before = 'config["schema_version"] == ' + str(original)
        check(source.count(schema_before) == 1, "StartupSourceUnsupported")
        source = source.replace(schema_before, 'config["schema_version"] == ' + str(version))
    return source


def build(
    parent,
    current_plan,
    originals,
    retired_uids,
    generation,
    *,
    scope_handoff=None,
    maintenance_resume=None,
    partial_resume=None,
    runtime_update=None,
):
    """Declared, offline transition only; actual authorization belongs to adapter.

    originals are live objects independently matched to the original CREATE
    journal by the future adapter, not operator-supplied ownership assertions.
    New settings retain role inputs, TLS, gateway identity and old projections.
    """
    original = parent["plan"]
    check(
        not (maintenance_resume is not None and partial_resume is not None), "ResumeSourceAmbiguous"
    )
    resume = maintenance_resume is not None or partial_resume is not None
    check(resume == (runtime_update is not None), "ResumeInputsIncomplete")
    if resume:
        from scripts import pilot_gateway_maintenance as maintenance
        from scripts.update_release_pilot_runtime import _manifest

        resume_record = maintenance_resume if maintenance_resume is not None else partial_resume
        source_key = "maintenance" if maintenance_resume is not None else "retirement"
        check(
            set(resume_record) == {source_key, "predecessor", "activation", "policy"}
            and set(runtime_update)
            in (
                {"image", "release_manifest"},
                {"image", "release_manifest", "startup_wait_seconds"},
                {"image", "release_manifest", "schema_version"},
                {"image", "release_manifest", "schema_version", "startup_wait_seconds"},
            )
            and set(runtime_update["image"]) == {"reference", "config_id"}
            and all(c in "0123456789abcdef" for c in runtime_update["image"]["config_id"][7:]),
            "ResumeInputsInvalid",
        )
        prior = validate(resume_record["predecessor"])
        stopped = resume_record[source_key]
        if source_key == "maintenance":
            maintenance.validate(stopped, prior, resume_record["activation"])
        else:
            from scripts import retire_partial_gateway as retirement

            check(
                stopped
                == retirement.build(
                    prior,
                    resume_record["activation"],
                    stopped["origin"],
                    stopped["configurations"],
                    stopped["CPU_target"],
                    stopped["generation"],
                ),
                "PartialRetirementChanged",
            )
        check(
            prior["parent"] == parent
            and scope_handoff is not None
            and retired_uids == stopped["CPU_target"]["retired_uids"],
            "ResumeLineageChanged",
        )
        if source_key == "maintenance" and stopped.get("closed_scope", False):
            check(
                scope_handoff.get("predecessor_handoff") == prior["scope_handoff"]
                and scope_handoff["original_core"] == prior["scope_handoff"]["next_owner"][0],
                "ClosedScopeSuccessorRequired",
            )
        release_raw = base64.b64decode(runtime_update["release_manifest"], validate=True)
        _manifest(release_raw)
        startup_source(dict(parent=parent, runtime_update=runtime_update))
    gateway.validate(original)
    gateway.validate(current_plan)
    check(str(UUID(generation)) == generation, "GenerationInvalid")
    check(
        str(UUID(current_plan["node"]["boot_id"])) == current_plan["node"]["boot_id"], "BootInvalid"
    )
    allowed = copy.deepcopy(original)
    allowed["node"]["boot_id"] = current_plan["node"]["boot_id"]
    if resume:
        allowed["image"] = copy.deepcopy(runtime_update["image"])
    for peer in ("database", "identity"):
        allowed[peer]["address"] = current_plan[peer]["address"]
        allowed["peer_pods"][peer] = current_plan["peer_pods"][peer]
    desired_initial = parent["initial"]
    if scope_handoff is not None:
        from scripts import pilot_gateway_scope_handoff as handoff

        handoff.validate(parent, scope_handoff)
        allowed["execution_namespace"] = scope_handoff["execution_namespace"]
        desired_initial = handoff.initial_objects(parent, scope_handoff)
    check(allowed == current_plan, "PeerRefreshDrift")
    check(
        len(retired_uids) == 2
        and len(set(retired_uids)) == 2
        and all(str(UUID(uid)) == uid for uid in retired_uids),
        "RetiredIdentityInvalid",
    )
    check(
        len(originals) == len(parent["initial"])
        and len({tuple(object_key(o)) for o in originals}) == len(originals),
        "AnchorCoverageInvalid",
    )
    anchors = {tuple(object_key(o)): o for o in originals}
    for desired in desired_initial:
        live = anchors[tuple(object_key(desired))]
        expected = copy.deepcopy(desired)
        if resume and desired["kind"] == "Deployment":
            step = "pause-" + (
                "api" if desired["metadata"]["name"] == "gpu-platform-api" else "worker"
            )
            anchor = stopped["changes"][step]
            check(live["metadata"].get("uid") == anchor["uid"], "ResumeAnchorChanged")
            expected["spec"] = anchor["desired"]
        if resume and object_key(desired) == prior["changes"]["policy"]["key"]:
            policy = resume_record["policy"]
            check(
                object_key(policy) == object_key(desired)
                and policy["metadata"]["uid"] == prior["changes"]["policy"]["uid"]
                and live["metadata"]["uid"] == policy["metadata"]["uid"],
                "ResumePolicyChanged",
            )
            expected["spec"] = policy["spec"]
        check(
            live["metadata"].get("uid")
            and live["metadata"].get("resourceVersion")
            and not live["metadata"].get("deletionTimestamp")
            and accepted(live, expected),
            "AnchorChanged",
        )
    check(
        parent["initial"]
        == gateway.initial(
            original,
            {
                r: {k: base64.b64decode(v, validate=True) for k, v in files.items()}
                for r, files in parent["role_inputs"].items()
            },
            {k: base64.b64decode(v, validate=True) for k, v in parent["api_tls"].items()},
            {k: base64.b64decode(v, validate=True) for k, v in parent["engine_tls"].items()},
            parent["startup_source"],
        ),
        "ParentInvalid",
    )
    ns = original["namespace"]
    names = {
        key: gateway.names(original)[key + "-config"] + "-" + UUID(generation).hex[:12]
        for key in ("api", "worker")
    }
    input_names = {
        key: gateway.names(original)[key + "-input"] + "-" + UUID(generation).hex[:12]
        for key in ("api", "worker")
    }
    startup_name = (
        gateway.names(original)["startup"] + "-" + UUID(generation).hex[:12]
        if resume and ({"startup_wait_seconds", "schema_version"} & runtime_update.keys())
        else None
    )
    changes = {}
    for role in ROLES:
        key = "api" if role == "api" else "worker"
        obj_key = ("Deployment", ns, "gpu-platform-" + role)
        source = anchors[obj_key]
        check(source["spec"].get("replicas") == (0 if resume else 1), "ReplicaChanged")
        staged = copy.deepcopy(source["spec"])
        staged["replicas"] = 0
        spec = staged["template"]["spec"]
        previous_name = (
            prior["config_names"][key] if resume else gateway.names(original)[key + "-config"]
        )
        sources = [
            s["secret"]
            for v in spec["volumes"]
            for s in v.get("projected", {}).get("sources", [])
            if s.get("secret", {}).get("name") == previous_name
        ]
        check(len(sources) == 1 and sources[0].get("optional") is True, "ProjectionChanged")
        sources[0]["name"] = names[key]
        if resume:
            check(len(spec["containers"]) == 1, "ResumeCPUChanged")
            spec["containers"][0]["image"] = current_plan["image"]["reference"]
            previous_input = prior.get("input_names", {}).get(
                key, gateway.names(original)[key + "-input"]
            )
            inputs = [
                s["secret"]
                for v in spec["volumes"]
                for s in v.get("projected", {}).get("sources", [])
                if s.get("secret", {}).get("name") == previous_input
            ]
            check(len(inputs) == 1 and not inputs[0].get("optional"), "ResumeInputChanged")
            inputs[0]["name"] = input_names[key]
            if startup_name is not None:
                previous_startup = prior.get("startup_name", gateway.names(original)["startup"])
                volumes = [
                    v["configMap"]
                    for v in spec["volumes"]
                    if v.get("name") == "startup"
                    and v.get("configMap", {}).get("name") == previous_startup
                ]
                check(len(volumes) == 1, "StartupProjectionChanged")
                volumes[0]["name"] = startup_name
        staged["template"]["metadata"].setdefault("annotations", {})[MARKER] = generation
        resumed = copy.deepcopy(staged)
        resumed["replicas"] = 1
        for step, before, after in (
            ("pause-" + key, source["spec"], staged),
            ("resume-" + key, staged, resumed),
        ):
            changes[step] = dict(
                key=list(obj_key),
                uid=source["metadata"]["uid"],
                original=copy.deepcopy(before),
                desired=copy.deepcopy(after),
            )
    policy_key = ("NetworkPolicy", ns, gateway.names(original)["policy"])
    policy = anchors[policy_key]
    check(
        policy["spec"]
        == (
            resume_record["policy"]["spec"]
            if resume
            else gateway.bootstrap_policy(original)["spec"]
        ),
        "PolicyChanged",
    )
    changes["policy"] = dict(
        key=list(policy_key),
        uid=policy["metadata"]["uid"],
        original=copy.deepcopy(policy["spec"]),
        desired=gateway.bootstrap_policy(current_plan)["spec"],
    )
    value = dict(
        contract=CONTRACT,
        parent=copy.deepcopy(parent),
        current_plan=copy.deepcopy(current_plan),
        originals=copy.deepcopy(originals),
        retired_uids=list(retired_uids),
        generation=generation,
        config_names=names,
        changes=changes,
    )
    if scope_handoff is not None:
        value["scope_handoff"] = copy.deepcopy(scope_handoff)
    if resume:
        value["maintenance_resume" if maintenance_resume is not None else "partial_resume"] = (
            copy.deepcopy(resume_record)
        )
        value["runtime_update"] = copy.deepcopy(runtime_update)
        value["input_names"] = input_names
        inputs = []
        for key in ("api", "worker"):
            rows = [
                copy.deepcopy(o)
                for o in parent["initial"]
                if o["kind"] == "Secret"
                and o["metadata"]["namespace"] == ns
                and o["metadata"]["name"] == gateway.names(original)[key + "-input"]
            ]
            check(len(rows) == 1 and rows[0].get("immutable") is True, "ResumeInputChanged")
            obj = rows[0]
            obj["metadata"]["name"] = input_names[key]
            obj["metadata"].setdefault("annotations", {})[MARKER] = generation
            obj["data"]["release.json"] = runtime_update["release_manifest"]
            inputs.append(obj)
        value["input_objects"] = inputs
        if startup_name is not None:
            maps = [
                copy.deepcopy(o)
                for o in parent["initial"]
                if o["kind"] == "ConfigMap"
                and o["metadata"]["namespace"] == ns
                and o["metadata"]["name"] == gateway.names(original)["startup"]
            ]
            check(
                len(maps) == 1
                and maps[0].get("immutable") is True
                and maps[0]["data"] == {"startup.py": parent["startup_source"]},
                "StartupAnchorChanged",
            )
            obj = maps[0]
            obj["metadata"]["name"] = startup_name
            obj["metadata"].setdefault("annotations", {})[MARKER] = generation
            obj["data"]["startup.py"] = startup_source(value)
            inputs.append(obj)
            value["startup_name"] = startup_name
    value["plan_sha256"] = digest(value)
    return value


def validate(value):
    check(
        value.get("contract") == CONTRACT
        and value
        == build(
            value["parent"],
            value["current_plan"],
            value["originals"],
            value["retired_uids"],
            value["generation"],
            scope_handoff=value.get("scope_handoff"),
            maintenance_resume=value.get("maintenance_resume"),
            partial_resume=value.get("partial_resume"),
            runtime_update=value.get("runtime_update"),
        ),
        "PlanChanged",
    )
    return value


def save_once(directory, name, value):
    path = directory / name
    if os.path.lexists(path):
        check(unique_json(read_private(path, maximum=MAX_PRIVATE)) == value, "HistoryChanged")
    else:
        _write_new(path, canonical(value), 0o600)
    _fsync_directory(directory)


def _done(directory, value, step):
    return cas_done(directory, value, step, contract=CONTRACT)


def cas_done(directory, value, step, *, contract):
    path = directory / ("done-" + step + ".json")
    if not os.path.lexists(path):
        return False
    expected = dict(
        contract=contract,
        plan_sha256=value["plan_sha256"],
        step=step,
        change_sha256=digest(value["changes"][step]),
    )
    check(unique_json(read_private(path, maximum=65536)) == expected, "HistoryChanged")
    return True


def _is_desired(row, value, change):
    return cas_desired(row, value, change, marker=MARKER)


def cas_desired(row, value, change, *, marker):
    return (
        row["metadata"].get("uid") == change["uid"]
        and not row["metadata"].get("deletionTimestamp")
        and row.get("spec") == change["desired"]
        and row["metadata"].get("annotations", {}).get(marker) == value["generation"]
    )


@contextmanager
def journal_guard(directory):
    """Keep the original directory inode through every external-effect boundary."""
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        original = os.fstat(descriptor)

        def current():
            live = os.lstat(directory)
            check(
                (live.st_dev, live.st_ino) == (original.st_dev, original.st_ino)
                and live.st_uid == original.st_uid
                and live.st_mode == original.st_mode,
                "JournalDirectoryChanged",
            )

        current()
        yield current
    finally:
        os.close(descriptor)


def cas_step(api, directory, value, step):
    """One durable CAS; a lost response never permits reissuing the old request.

    api.guard validates live original custody/current permissions/peer identity.
    api.require_quiescence MUST raise unless retired runtime AND DB consumers
    are positively gone; an API-zero sample alone cannot implement that method.
    There is intentionally no live adapter or automatic retry hidden here.
    """
    validate(value)
    return guarded_cas_step(
        api,
        directory,
        value,
        step,
        order=ORDER,
        contract=CONTRACT,
        marker=MARKER,
        quiescence_steps=("policy", "resume-api", "resume-worker"),
    )


def guarded_cas_step(
    api,
    directory,
    value,
    step,
    *,
    order,
    contract,
    marker,
    quiescence_steps=(),
    before_intent=None,
):
    """Shared journal/CAS mechanics; callers validate their own bounded contract.

    This is not a plan validator or an authority. The original gateway entry
    point still validates its exact contract before reaching this function.
    """
    check(step in order, "StepInvalid")
    directory = _directory(directory)
    with journal_guard(directory) as directory_current, _lock(directory):

        def current():
            directory_current()
            api.guard(value)
            if "scope_handoff" in value:
                # A generic old recovery adapter must not silently authorize a
                # new destination from saved JSON alone.
                api.guard_scope_handoff(value)
            directory_current()

        def done(name):
            return cas_done(directory, value, name, contract=contract)

        def desired(row, change):
            return cas_desired(row, value, change, marker=marker)

        for prior in order[: order.index(step)]:
            check(done(prior), "PreviousStepIncomplete")
        current()
        change = value["changes"][step]
        row = api.get(change["key"])
        directory_current()
        check(
            row
            and row["metadata"].get("uid") == change["uid"]
            and not row["metadata"].get("deletionTimestamp"),
            "TargetChanged",
        )
        if done(step):
            later = [
                value["changes"][s]
                for s in order[order.index(step) + 1 :]
                if value["changes"][s]["key"] == change["key"] and done(s)
            ]
            check(any(desired(row, c) for c in [change, *later]), "CompletedStateChanged")
            return dict(
                step=step, CAS=0, completed_replay=True, accounting_or_fence_authority=False
            )
        if step in quiescence_steps:
            api.require_quiescence(value)
        intent_path = directory / ("intent-" + step + ".json")
        if os.path.lexists(intent_path):
            intent = unique_json(read_private(intent_path, maximum=MAX_PRIVATE))
            request = intent.get("body")
            check(
                intent
                == dict(
                    contract=contract,
                    operator_plan_sha256=value["plan_sha256"],
                    step=step,
                    body=request,
                )
                and isinstance(request, dict)
                and object_key(request) == change["key"]
                and request.get("spec") == change["desired"]
                and request["metadata"].get("uid") == change["uid"]
                and request["metadata"].get("resourceVersion")
                and request["metadata"].get("annotations", {}).get(marker) == value["generation"],
                "IntentChanged",
            )
            check(desired(row, change), "OutcomeUnknownNoResend")
            count = 0
        else:
            check(row.get("spec") == change["original"], "SpecChanged")
            request = copy.deepcopy(row)
            request.pop("status", None)
            request["metadata"].pop("managedFields", None)
            request["metadata"].setdefault("annotations", {})[marker] = value["generation"]
            request["spec"] = copy.deepcopy(change["desired"])
            check(request["metadata"].get("resourceVersion"), "VersionMissing")
            current()
            api.dry_run(request)
            directory_current()
            if before_intent is not None:
                before_intent()
                current()
            _intent(directory, value, step, request, contract=contract)
            current()
            if step in quiescence_steps:
                api.require_quiescence(value)
            before = api.get(change["key"])
            check(
                before
                and before["metadata"].get("uid") == change["uid"]
                and before["metadata"].get("resourceVersion")
                == request["metadata"]["resourceVersion"]
                and not before["metadata"].get("deletionTimestamp")
                and before.get("spec") == change["original"],
                "CASChanged",
            )
            current()
            api.replace(request)
            count = 1
        current()
        after = api.get(change["key"])
        directory_current()
        check(after and desired(after, change), "ReadbackChanged")
        save_once(
            directory,
            "done-" + step + ".json",
            dict(
                contract=contract,
                plan_sha256=value["plan_sha256"],
                step=step,
                change_sha256=digest(change),
            ),
        )
        directory_current()
        return dict(
            step=step, CAS=count, completed_replay=False, accounting_or_fence_authority=False
        )


def fresh_activation(value, selected, sets):
    """Pure new-generation binding/config; no cluster, credential or DB effects."""
    validate(value)
    check(len(selected) == 2, "PodCoverageChanged")
    check(all(p["metadata"]["uid"] not in value["retired_uids"] for p in selected), "RetiredPod")
    originals = {tuple(object_key(o)): copy.deepcopy(o) for o in value["originals"]}
    for key in ("api", "worker"):
        change = value["changes"]["resume-" + key]
        originals[tuple(change["key"])]["spec"] = copy.deepcopy(change["desired"])
    bound, pods = gateway.bind_current_pods(value["current_plan"], originals, selected, sets)
    config = copy.deepcopy(value["parent"]["configuration"])
    config["oidc"]["connect_address"] = value["current_plan"]["identity"]["address"]
    roles = {
        r: {k: base64.b64decode(raw, validate=True) for k, raw in files.items()}
        for r, files in value["parent"]["role_inputs"].items()
    }
    if "runtime_update" in value:
        raw = base64.b64decode(value["runtime_update"]["release_manifest"], validate=True)
        config["release"]["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
        for role in roles.values():
            role["release.json"] = raw
        if "schema_version" in value["runtime_update"]:
            config["schema_version"] = value["runtime_update"]["schema_version"]
    documents = gateway.activate(value["current_plan"], config, roles, bound, pods)
    for obj, key in zip(documents, ("api", "worker"), strict=True):
        obj["metadata"]["name"] = value["config_names"][key]
        obj["metadata"].setdefault("annotations", {})[MARKER] = value["generation"]
    return dict(
        contract=CONTRACT,
        plan_sha256=value["plan_sha256"],
        binding=bound,
        documents=documents,
        Pod_UIDs={r: p["metadata"]["uid"] for r, p in pods.items()},
        execution_or_release_or_accounting_authority=False,
    )
