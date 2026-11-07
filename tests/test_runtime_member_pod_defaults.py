"""TEST graph/API shapes only; no allocation, native or actual TLS authority."""

from copy import deepcopy
from dataclasses import replace

import pytest
import test_runtime_cri as cri
from gpu_platform_agent.runtime_member_graph import (
    RuntimeMemberError,
    _pod_namespace_defaults,
    projected,
)
from gpu_platform_agent.runtime_member_preparation import PreparedRuntimeMember
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_evidence import canonical, digest
from runtime_member_fixture import member_fixture
from test_scoped_runtime_guard import target as target

FIELDS = ("hostNetwork", "hostPID", "hostIPC")


@pytest.fixture(params=["container", "sandbox"])
def graph_case(target, request):
    app = replace(
        cri.class_target(target), allocation_binding_profile="intent-v2", spec_sha256="0" * 64
    )
    original = (
        app
        if request.param == "container"
        else SandboxMemberTarget(
            app.binding,
            app.group_id,
            app.generation,
            app.rank,
            app.boot_id,
            app.pod_uid,
            app.start_before,
        )
    )
    member = member_fixture(original)[0].prepared.record()
    member["template"]["spec"].update({field: False for field in FIELDS})
    member["template_sha256"] = digest(member["template"])
    prepared = PreparedRuntimeMember(original.sha256, canonical(member).decode())
    graph, receipt, objects, calls = member_fixture(original, prepared)
    pod = next(value for value in objects.values() if value["kind"] == "Pod")
    lws = next(value for value in objects.values() if value["kind"] == "LeaderWorkerSet")
    for field in FIELDS:
        del pod["spec"][field]
    return graph, receipt, pod, lws, objects, calls


@pytest.mark.parametrize("omit_lws", [False, True])
def test_exact_three_missing_false_fields_bind_without_mutating_originals(graph_case, omit_lws):
    graph, receipt, pod, lws, objects, calls = graph_case
    if omit_lws:
        for role in ("leaderTemplate", "workerTemplate"):
            for field in FIELDS:
                del lws["spec"]["leaderWorkerTemplate"][role]["spec"][field]
    before, member = deepcopy(objects), graph.prepared.record()
    assert not projected(member["template"]["spec"], pod["spec"])
    graph.accept(receipt)
    graph.current()
    assert calls and objects == before and graph.prepared.record() == member
    assert not (set(FIELDS) & set(pod["spec"]))


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("value", [True, None, 0, "false", []])
def test_false_omission_does_not_accept_true_null_or_wrong_types(graph_case, field, value):
    graph, receipt, pod, _lws, _objects, _calls = graph_case
    pod["spec"][field] = value
    with pytest.raises(RuntimeMemberError):
        graph.accept(receipt)
    # A failed attempt is not revived by returning the field to safe False.
    pod["spec"][field] = False
    with pytest.raises(RuntimeMemberError):
        graph.accept(receipt)


@pytest.mark.parametrize("value", [True, False])
def test_two_actual_reads_still_reject_even_semantically_false_spec_change(graph_case, value):
    graph, receipt, pod, _lws, _objects, _calls = graph_case
    original, reads = graph.upstream.request, []

    def request(method, path, body=None):
        answer = original(method, path, body)
        if answer["kind"] == "Pod":
            reads.append(True)
            if len(reads) == 2:
                answer["spec"]["hostPID"] = value
        return answer

    graph.upstream.request = request
    with pytest.raises(RuntimeMemberError):
        graph.accept(receipt)
    assert len(reads) == 2 and "hostPID" not in pod["spec"]


@pytest.mark.parametrize(
    "field", ["shareProcessNamespace", "automountServiceAccountToken", "otherFalse"]
)
def test_no_default_for_pointer_or_arbitrary_booleans_or_missing_nonboolean(field):
    expected = {field: False}
    assert not projected(expected, _pod_namespace_defaults(expected, {}))
    assert not projected({"containers": []}, _pod_namespace_defaults({"containers": []}, {}))


@pytest.mark.parametrize("field", FIELDS)
def test_generic_projection_and_non_false_expectations_remain_strict(field):
    assert not projected({field: False}, {})
    for wanted in (True, None, 0):
        expected = {field: wanted}
        assert not projected(expected, _pod_namespace_defaults(expected, {}))
