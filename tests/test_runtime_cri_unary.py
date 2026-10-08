"""Frozen CRI health/stats/metrics/image metadata; all records here are TEST."""

from dataclasses import replace

import pytest
import test_runtime_cri_views as old
import test_runtime_kubelet_queries as qtests
from gpu_platform_evidence import runtime_cri_packets as packet
from gpu_platform_evidence import runtime_cri_queries as q
from gpu_platform_evidence import runtime_cri_views as views
from gpu_platform_evidence.runtime_cri_wire import message

target = old.target
declaration = old.declaration
scope = old.scope
R = "/runtime.v1.RuntimeService/"
IMAGE = "/runtime.v1.ImageService/"
NAMES = [m.rsplit("/", 1)[1] for m in q.ADDITIONAL_METHODS]


def reply(scope, name, ready=True):
    value = message(name + "Response")()
    sandbox, create = scope.original.original()
    if name == "Status":
        for kind in ("RuntimeReady", "NetworkReady"):
            c = value.status.conditions.add()
            c.type, c.status = kind, ready
        value.features.supplemental_groups_policy = ready
        return value
    if name in {"ImageStatus", "ListImages"}:
        plan = q.prepare(scope.original, IMAGE + name, image_request(scope, name))
        return qtests.reply(name, plan.requests[0], scope.original, {})
    if name == "ListMetricDescriptors":
        d = value.descriptors.add()
        d.name, d.help = "TEST_total", "TEST usage, not accounting"
        d.label_keys.append("TEST_rank")
    elif name == "ListPodSandboxMetrics":
        pod = value.pod_metrics.add()
        pod.pod_sandbox_id = scope.original.sandbox_id
        metric = pod.metrics.add()
        metric.name = "TEST_total"
        metric.value.value = 1
        metric.label_values.append("0")  # Live timestamp=0 is explicitly valid CRI.
    else:
        record = value.stats if not name.startswith("List") else value.stats.add()
        pod = "PodSandbox" in name
        record.attributes.id = scope.original.sandbox_id if pod else scope.original.container_id
        template = sandbox.config if pod else create.config
        record.attributes.metadata.CopyFrom(template.metadata)
        record.attributes.labels.update(template.labels)
        record.attributes.annotations.update(template.annotations)
        (record.linux.cpu if pod else record.cpu).timestamp = 1
    return value


def image_request(scope, name, token=None):
    request = message(name + "Request")()
    image = request.image if name == "ImageStatus" else request.filter.image
    image.image = token or scope.original.sandbox_image
    return q.wire(request)


@pytest.mark.parametrize("name", NAMES)
def test_bound_new_query_verifies_original_records_without_authority(scope, name):
    request = message(name + "Request")()
    if name == "ContainerStats":
        request.container_id = scope.original.container_id
    elif name == "PodSandboxStats":
        request.pod_sandbox_id = scope.original.sandbox_id
    plan = q.prepare(scope.original, R + name, q.wire(request))
    raw = q.wire(reply(scope, name))
    assert q.result(plan, (raw,)) == raw
    if name.startswith("List") and name.endswith("Stats"):
        assert message(name + "Request").FromString(plan.requests[0]).filter.id


@pytest.mark.parametrize(
    "name", ["ContainerStats", "PodSandboxStats", "ListContainerStats", "ListPodSandboxStats"]
)
@pytest.mark.parametrize("change", ["id", "metadata", "label", "timestamp", "nested"])
def test_stats_cannot_adopt_foreign_attributes_or_invalid_sample(scope, name, change):
    value = reply(scope, name)
    record = value.stats[0] if name.startswith("List") else value.stats
    if change == "id":
        record.attributes.id = "foreign"
    elif change == "metadata":
        record.attributes.metadata.name = "foreign"
    elif change == "label":
        record.attributes.labels["TEST-inject"] = "foreign"
    elif change == "timestamp":
        (record.linux.cpu if "PodSandbox" in name else record.cpu).timestamp = 0
    elif "PodSandbox" in name:
        record.linux.containers.add().attributes.id = "foreign"
    else:
        record.attributes.annotations["TEST-inject"] = "foreign"
    with pytest.raises(ValueError):
        q.stats_record(record, scope.original, pod="PodSandbox" in name)


@pytest.mark.parametrize(
    "name",
    ["ListContainerStats", "ListPodSandboxStats", "ListMetricDescriptors", "ListPodSandboxMetrics"],
)
@pytest.mark.parametrize("failure", ["duplicate", "conflict", "foreign-scoped"])
def test_common_new_lists_reject_duplicates_conflicts_and_foreign_scoped(scope, name, failure):
    scoped = reply(scope, name)
    field = (
        "stats"
        if name.endswith("Stats")
        else ("descriptors" if name == "ListMetricDescriptors" else "pod_metrics")
    )
    primary = message(name + "Response").FromString(q.wire(scoped))
    record = getattr(primary, field)[0]
    if failure == "duplicate":
        getattr(primary, field).add().CopyFrom(record)
    elif failure == "conflict":
        if name.endswith("Stats"):
            (record.linux.cpu if "PodSandbox" in name else record.cpu).timestamp = 2
        elif name == "ListMetricDescriptors":
            record.help = "different"
        else:
            scoped.pod_metrics[0].metrics[0].timestamp = 1
            record.metrics[0].timestamp = 1
            record.metrics[0].value.value = 2
    else:
        row = getattr(scoped, field)[0]
        if name.endswith("Stats"):
            row.attributes.id = "foreign"
        elif name == "ListPodSandboxMetrics":
            row.container_metrics.add().container_id = "foreign"
        else:
            # Descriptors are global metadata, not owned IDs; malformed definitions reject.
            row.label_keys.append(row.label_keys[0])
    with pytest.raises(ValueError):
        views.compose(scope, R + name, b"", q.wire(primary), q.wire(scoped))


@pytest.mark.parametrize("left,right", [(True, True), (True, False), (False, True), (False, False)])
def test_global_status_readiness_is_AND_not_primary_only_or_allocation(scope, left, right):
    primary, scoped = reply(scope, "Status", left), reply(scope, "Status", right)
    if not right:
        scoped.status.conditions[0].reason = "TESTScopedNotReady"
    value = message("StatusResponse").FromString(
        views.compose(scope, R + "Status", b"", q.wire(primary), q.wire(scoped))
    )
    assert all(c.status == (left and right) for c in value.status.conditions)
    assert value.features.supplemental_groups_policy == (left and right)
    if not right:
        assert value.status.conditions[0].reason == "TESTScopedNotReady"


@pytest.mark.parametrize("failure", ["info", "missing", "duplicate"])
def test_status_invalid_side_never_synthesizes_ready(scope, failure):
    primary, scoped = reply(scope, "Status"), reply(scope, "Status")
    if failure == "info":
        primary.info["TEST-secret"] = "do-not-expose"
    elif failure == "missing":
        scoped.status.conditions.pop()
    else:
        scoped.status.conditions.add().CopyFrom(scoped.status.conditions[0])
    with pytest.raises(ValueError):
        views.compose(scope, R + "Status", b"", q.wire(primary), q.wire(scoped))


def test_metrics_unfiltered_foreign_store_is_not_disclosed(scope):
    plan = q.prepare(scope.original, R + "ListPodSandboxMetrics", b"")
    value = reply(scope, "ListPodSandboxMetrics")
    value.pod_metrics.add().pod_sandbox_id = "TEST-foreign"
    result = message("ListPodSandboxMetricsResponse").FromString(q.result(plan, (q.wire(value),)))
    assert [r.pod_sandbox_id for r in result.pod_metrics] == [scope.original.sandbox_id]


@pytest.mark.parametrize(
    "name", ["ListContainerStats", "ListPodSandboxStats", "ListPodSandboxMetrics"]
)
def test_locally_unissued_metadata_does_not_query_or_release(scope, name):
    original = replace(scope.original, sandbox_id=None, container_id=None)
    plan = q.prepare(original, R + name, b"")
    assert plan.requests == () and q.result(plan, ()) == b""


@pytest.mark.parametrize("name", ["ImageStatus", "ListImages"])
@pytest.mark.parametrize("form", ["full", "no-algorithm", "prefix", "algorithm-prefix"])
def test_verified_config_ID_maps_to_original_reference_before_IO(scope, name, form):
    original = qtests.reply("ImageStatus", image_request(scope, "ImageStatus"), scope.original, {})
    alias = original.image.id
    aliases = (alias, "sha256:" + "e" * 64)
    token = {
        "full": alias,
        "no-algorithm": alias[7:],
        "prefix": alias[7:15],
        "algorithm-prefix": alias[:15],
    }[form]
    raw = image_request(scope, name, token)
    plan = q.prepare(scope.original, IMAGE + name, raw, image_aliases=aliases)
    assert plan.images == (scope.original.sandbox_image,) and plan.image_ids == (alias,)
    bound = message(name + "Request").FromString(plan.requests[0])
    assert (
        bound.image if name == "ImageStatus" else bound.filter.image
    ).image == scope.original.sandbox_image
    response = original if name == "ImageStatus" else message("ListImagesResponse")()
    if name == "ListImages":
        response.images.add().CopyFrom(original.image)
    assert q.result(plan, (q.wire(response),)) == q.wire(response)
    protected = replace(scope, image_aliases=aliases)
    assert views.compose(protected, IMAGE + name, raw, b"", q.wire(response)) == q.wire(response)


def test_image_short_prefix_ambiguity_or_config_lie_rejected(scope):
    aliases = ("sha256:" + "a" * 64, "sha256:" + "a" * 8 + "b" * 56)
    with pytest.raises(ValueError):
        q.prepare(
            scope.original,
            IMAGE + "ImageStatus",
            image_request(scope, "ImageStatus", "a" * 8),
            image_aliases=aliases,
        )
    plan = q.prepare(
        scope.original,
        IMAGE + "ImageStatus",
        image_request(scope, "ImageStatus", aliases[0]),
        image_aliases=aliases,
    )
    value = qtests.reply("ImageStatus", plan.requests[0], scope.original, {})
    with pytest.raises(ValueError):
        q.result(plan, (q.wire(value),))


@pytest.mark.parametrize("name", ["ListContainerStats", "ListPodSandboxStats"])
def test_distinct_stat_sampling_time_is_not_an_identity_conflict(scope, name):
    primary, scoped = reply(scope, name), reply(scope, name)
    record = scoped.stats[0]
    cpu = record.linux.cpu if "PodSandbox" in name else record.cpu
    cpu.timestamp = 2
    cpu.usage_core_nano_seconds.value = 5
    assert views.compose(scope, R + name, b"", q.wire(primary), q.wire(scoped)) == q.wire(scoped)


def test_live_metric_samples_may_change_without_duplicate_accounting(scope):
    primary, scoped = reply(scope, "ListPodSandboxMetrics"), reply(scope, "ListPodSandboxMetrics")
    scoped.pod_metrics[0].metrics[0].value.value = 8
    assert views.compose(
        scope, R + "ListPodSandboxMetrics", b"", q.wire(primary), q.wire(scoped)
    ) == q.wire(scoped)


@pytest.mark.parametrize("change", ["name", "arity"])
def test_metric_values_must_match_live_native_descriptor_definitions(scope, change):
    values, definitions = (
        reply(scope, "ListPodSandboxMetrics"),
        reply(scope, "ListMetricDescriptors"),
    )
    q.metric_definitions(q.wire(values), q.wire(definitions))
    if change == "name":
        values.pod_metrics[0].metrics[0].name = "TEST-undefined"
    else:
        values.pod_metrics[0].metrics[0].label_values.append("extra")
    with pytest.raises(ValueError):
        q.metric_definitions(q.wire(values), q.wire(definitions))


@pytest.mark.parametrize("old_magic", [b"GPCRID02", b"GPCRID03"])
def test_old_whole_policy_cannot_return_primary_only_health_in_new_mode(old_magic):
    raw = packet.encode(b"TEST-correlation", 1, 0, 0, b"")
    assert raw[:8] == b"GPCRID04"
    with pytest.raises(ValueError):
        packet.decode(old_magic + raw[8:])
