"""Actual-shaped quantity/controller metadata regressions; no native authority."""

import base64
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from uuid import UUID

import pytest
from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph, projected
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_member_sandbox_policy import (
    CONTROLLER_PROFILE,
    LWS,
    compile_opaque,
)
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.runtime_cri_policy import sandbox_policy
from gpu_platform_evidence.runtime_cri_wire import message
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_member_program_fields import bind, case
from test_runtime_member_sandbox_policy import BASE, RECIPE, setup_case


@pytest.mark.parametrize("rank", [0, 1])
def test_sandbox_quantity_spelling_uses_original_pod_field_path(declaration, rank):
    _, member, raw, graph, pod, *_ = setup_case(declaration, rank)
    resources = pod["spec"]["containers"][0]["resources"]
    for field in ("requests", "limits"):
        resources[field].update(cpu="1", memory="268435456")
    before = canonical((pod, graph.prepared.record(), RECIPE))
    output = compile_opaque(
        RECIPE, raw, target=member, prepared=graph.prepared, pod=pod, pod_name="original-pod"
    )
    assert canonical((pod, graph.prepared.record(), RECIPE)) == before
    assert message("RunPodSandboxRequest").FromString(output).config.hostname == "original-pod"


@pytest.mark.parametrize("field", ["requests", "limits"])
@pytest.mark.parametrize("bad", ["1001m", "0", "-1", "1e31", "nan", None, 1, True])
def test_normalization_never_approves_changed_or_malformed_resources(declaration, field, bad):
    _, member, raw, graph, pod, *_ = setup_case(declaration)
    pod["spec"]["containers"][0]["resources"][field]["cpu"] = bad
    with pytest.raises(ValueError):
        compile_opaque(
            RECIPE, raw, target=member, prepared=graph.prepared, pod=pod, pod_name="original-pod"
        )


def scratch_spelling_case(rank):
    c = case(rank)
    record = c["prepared"].record()
    scratch = next(v for v in record["template"]["spec"]["volumes"] if v["name"] == "scratch")
    assert scratch["emptyDir"]["sizeLimit"] == "33554432"
    scratch["emptyDir"]["sizeLimit"] = "32Mi"
    record["template_sha256"] = digest(record["template"])
    prepared = PreparedRuntimeMember(c["target"].sha256, canonical(record).decode())
    c["prepared"] = prepared
    c["graph"] = OriginalMemberGraph(c["target"], prepared, c["graph"].upstream)
    resolve = c["remote"].resolve_member

    def same_resolve(selector, *, current):
        resolved, _ = resolve(selector, current=current)
        return resolved, prepared

    c["remote"].resolve_member = same_resolve
    c["remote"].prepare_member = lambda *_a, **_kw: prepared
    return c


@pytest.mark.parametrize("rank", [0, 1])
def test_whole_program_binding_accepts_only_equal_scratch_quantity(monkeypatch, rank):
    c = scratch_spelling_case(rank)
    scratch = next(v for v in c["pod"]["spec"]["volumes"] if v["name"] == "scratch")
    assert scratch["emptyDir"]["sizeLimit"] == "33554432"
    before = canonical((c["value"], c["pod"], c["prepared"].record()))
    bound = bind(c, monkeypatch)
    assert bound["gpu"]["runtime_environment"]["LWS_WORKER_INDEX"] == str(rank)
    assert canonical((c["value"], c["pod"], c["prepared"].record())) == before


@pytest.mark.parametrize("bad", ["67108865", "0", None, 67108864, True])
def test_scratch_quantity_changes_still_reject_whole_binding(monkeypatch, bad):
    c = case()
    scratch = next(v for v in c["pod"]["spec"]["volumes"] if v["name"] == "scratch")
    scratch["emptyDir"]["sizeLimit"] = bad
    with pytest.raises(ValueError):
        bind(c, monkeypatch)


def controller_case(declaration, rank):
    _, member, raw, graph, pod, *_ = setup_case(declaration, rank)
    lws = "gp-group-" + UUID(member.group_id).hex
    leader = lws + "-0"
    pod["metadata"]["name"] = leader if rank == 0 else leader + "-1"
    pod["metadata"]["labels"].update(
        {
            LWS + "name": lws,
            LWS + "group-index": "0",
            LWS + "worker-index": str(rank),
            LWS + "template-revision-hash": "6498b847c6",
        }
    )
    derived = {LWS + "size": "2", "scheduling.k8s.io/group-name": leader + "-6498b847c6"}
    if rank == 1:
        derived[LWS + "leader-name"] = leader
    pod["metadata"]["annotations"].update(derived)
    recipe = RECIPE | {"controller_metadata": CONTROLLER_PROFILE}
    return member, raw, graph.prepared, pod, recipe, derived


def compile_case(c):
    member, raw, prepared, pod, recipe, _ = c
    return compile_opaque(
        recipe, raw, target=member, prepared=prepared, pod=pod, pod_name=pod["metadata"]["name"]
    )


@pytest.mark.parametrize("rank", [0, 1])
def test_opted_in_exact_controller_metadata_and_raw_inputs_immutable(declaration, rank):
    c = controller_case(declaration, rank)
    before = canonical((c[3], c[4], c[2].record()))
    raw = c[1]
    output = compile_case(c)
    config = message("RunPodSandboxRequest").FromString(output).config
    assert dict(config.annotations) == c[3]["metadata"]["annotations"]
    assert all(config.annotations[k] == v for k, v in c[5].items())
    assert canonical((c[3], c[4], c[2].record())) == before and c[1] == raw
    assert (
        dict(message("RunPodSandboxRequest").FromString(raw).config.annotations)
        == BASE["annotations"]
    )


@pytest.mark.parametrize("rank", [0, 1])
@pytest.mark.parametrize(
    "fault",
    [
        "opt-out",
        "profile",
        "size",
        "leader",
        "group",
        "extra",
        "revision",
        "missing-revision",
        "rank",
        "lws",
        "index",
        "name",
    ],
)
def test_controller_diagnostics_cannot_self_approve_foreign_metadata(declaration, rank, fault):
    c = controller_case(declaration, rank)
    pod, recipe = c[3], c[4]
    m = pod["metadata"]
    if fault == "opt-out":
        del recipe["controller_metadata"]
    elif fault == "profile":
        recipe["controller_metadata"] = "foreign"
    elif fault in {"size", "leader", "group"}:
        key = {
            "size": LWS + "size",
            "leader": LWS + "leader-name",
            "group": "scheduling.k8s.io/group-name",
        }[fault]
        m["annotations"][key] = "foreign"
    elif fault == "extra":
        m["annotations"]["operator.example/self-approve"] = "yes"
    elif fault == "revision":
        m["labels"][LWS + "template-revision-hash"] = "../foreign"
    elif fault == "missing-revision":
        del m["labels"][LWS + "template-revision-hash"]
    elif fault in {"rank", "lws", "index"}:
        key = {"rank": "worker-index", "lws": "name", "index": "group-index"}[fault]
        m["labels"][LWS + key] = "foreign"
    else:
        m["name"] = "other-pod"
    with pytest.raises(ValueError):
        compile_case(c)


@pytest.mark.parametrize("key", [LWS + "size", LWS + "leader-name", "scheduling.k8s.io/group-name"])
def test_independent_runtime_metadata_is_not_overwritten_by_opt_in(declaration, key):
    c = list(controller_case(declaration, 0))
    config = deepcopy(BASE)
    config["annotations"][key] = "independent"
    c[1] = sandbox_policy(config)
    with pytest.raises(ValueError):
        compile_case(c)


@pytest.mark.parametrize(
    "revision", [None, False, 1, [], {}, "", "a" * 64, "-hash", "hash-", "h.x"]
)
def test_controller_revision_is_a_bounded_label_not_arbitrary_input(declaration, revision):
    c = controller_case(declaration, 0)
    c[3]["metadata"]["labels"][LWS + "template-revision-hash"] = revision
    with pytest.raises(ValueError):
        compile_case(c)


@pytest.mark.parametrize("revision", ["a", "dd6699c7c", "6498b847c6", "a" * 63])
def test_no_fixed_hash_length_assumption_for_supported_controller_label(declaration, revision):
    c = controller_case(declaration, 0)
    metadata = c[3]["metadata"]
    metadata["labels"][LWS + "template-revision-hash"] = revision
    metadata["annotations"]["scheduling.k8s.io/group-name"] = metadata["name"] + "-" + revision
    compile_case(c)


@pytest.mark.parametrize("rank", [0, 1])
def test_pure_compiler_concurrency_and_serialized_recipe_never_mutate_originals(declaration, rank):
    c = list(controller_case(declaration, rank))
    c[4] = json.loads(canonical(c[4]))
    before = canonical((c[3], c[4], c[2].record()))
    expected = compile_case(c)
    with ThreadPoolExecutor(max_workers=3) as executor:
        results = list(executor.map(lambda _: compile_case(c), range(6)))
    assert results == [expected] * 6
    assert canonical((c[3], c[4], c[2].record())) == before


def test_numeric_strings_outside_pod_quantity_paths_stay_byte_exact():
    assert not projected({"cpu": "1000m"}, {"cpu": "1"})
    assert not projected({"labels": {"sizeLimit": "64Mi"}}, {"labels": {"sizeLimit": "67108864"}})
    assert not projected(
        {"volumeMounts": [{"mountPath": "64Mi"}]}, {"volumeMounts": [{"mountPath": "67108864"}]}
    )


def normalized_controller_case(rank):
    c = scratch_spelling_case(rank)
    c["value"]["sandbox_member_fields"]["controller_metadata"] = CONTROLLER_PROFILE
    pod = c["pod"]
    old_name = pod["metadata"]["name"]
    lws = "gp-group-" + UUID(c["target"].group_id).hex
    leader = lws + "-0"
    pod["metadata"]["name"] = leader if rank == 0 else leader + "-1"
    c["value"]["rpc"]["pod_name"] = pod["metadata"]["name"]
    path = "/api/v1/namespaces/" + c["target"].binding.namespace.name + "/pods/"
    c["objects"][path + pod["metadata"]["name"]] = c["objects"].pop(path + old_name)
    pod["metadata"]["labels"][LWS + "template-revision-hash"] = "6498b847c6"
    pod["metadata"]["annotations"].update(
        {LWS + "size": "2", "scheduling.k8s.io/group-name": leader + "-6498b847c6"}
    )
    if rank == 1:
        pod["metadata"]["annotations"][LWS + "leader-name"] = leader
    for resources in pod["spec"]["containers"][0]["resources"].values():
        resources.update(cpu="1", memory="268435456")
    return c


@pytest.mark.parametrize("rank", [0, 1])
def test_actual_shaped_server_graph_full_resolution_and_raw_request(monkeypatch, rank):
    from gpu_platform_agent.runtime_member_requests import validate_requests
    from test_runtime_member_requests import packet_pair

    c = normalized_controller_case(rank)
    before = canonical((c["value"], c["pod"], c["prepared"].record()))
    bound = bind(c, monkeypatch)
    config = (
        message("RunPodSandboxRequest")
        .FromString(base64.b64decode(bound["rpc"]["sandbox_opaque_base64"]))
        .config
    )
    assert dict(config.annotations) == c["pod"]["metadata"]["annotations"]
    env = {
        item["name"]: item["value"].replace("$$", "$")
        for item in c["pod"]["spec"]["containers"][0]["env"]
    }
    validate_requests(
        c["target"],
        c["prepared"],
        c["pod"],
        *packet_pair(c["target"], c["pod"], env),
        bound["gpu"]["runtime_environment"],
        api=c["graph"].upstream,
    )
    assert canonical((c["value"], c["pod"], c["prepared"].record())) == before
    assert not c["graph"].attempted and c["graph"].receipt is None


@pytest.mark.parametrize("rank", [0, 1])
def test_same_graph_controller_label_drift_cannot_enter_bound_frame(monkeypatch, rank):
    c = normalized_controller_case(rank)
    prepared = c["remote"].prepare_member

    def drift(*args, **kwargs):
        c["pod"]["metadata"]["labels"][LWS + "template-revision-hash"] = "changed"
        return prepared(*args, **kwargs)

    c["remote"].prepare_member = drift
    with pytest.raises(ValueError):
        bind(c, monkeypatch)
    assert not c["graph"].attempted and c["graph"].receipt is None
