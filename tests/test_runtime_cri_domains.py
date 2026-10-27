"""Frozen descriptor and deny-only domain policy; no allocation/fence grants."""

from dataclasses import replace

import pytest
import test_runtime_gpu_host_execution as fixtures
import test_runtime_kubelet_queries as queries
from google.protobuf import message_factory
from gpu_platform_evidence import runtime_cri_domains as policy
from gpu_platform_evidence.runtime_cri_wire import method_descriptor

target = fixtures.target
declaration = fixtures.declaration
R = "/runtime.v1.RuntimeService/"
IMAGE = "/runtime.v1.ImageService/"
RUNTIME = (
    "Version RunPodSandbox StopPodSandbox RemovePodSandbox PodSandboxStatus ListPodSandbox "
    "CreateContainer StartContainer StopContainer RemoveContainer ListContainers ContainerStatus "
    "UpdateContainerResources ReopenContainerLog ExecSync Exec Attach PortForward ContainerStats "
    "ListContainerStats PodSandboxStats ListPodSandboxStats UpdateRuntimeConfig Status "
    "CheckpointContainer GetContainerEvents ListMetricDescriptors ListPodSandboxMetrics "
    "RuntimeConfig UpdatePodSandboxResources"
).split()
METHODS = tuple(R + n for n in RUNTIME) + tuple(
    IMAGE + n for n in "ListImages ImageStatus PullImage RemoveImage ImageFsInfo".split()
)
MERGED = {
    "Status",
    "ListPodSandbox",
    "ListContainers",
    "ListImages",
    "ListContainerStats",
    "ListPodSandboxStats",
    "GetContainerEvents",
    "ListMetricDescriptors",
    "ListPodSandboxMetrics",
}


@pytest.fixture
def scope(declaration):
    return policy.DomainScope(queries.scope(declaration), ("sha256:" + "a" * 64,))


def query(method):
    return message_factory.GetMessageClass(method_descriptor(method).input_type)()


def raw(q):
    return q.SerializeToString(deterministic=True)


@pytest.mark.parametrize("method", METHODS)
def test_every_frozen_method_default_selects_primary_or_explicit_global_merge(scope, method):
    q = query(method)
    for field in ("container_id", "pod_sandbox_id"):
        if field in q.DESCRIPTOR.fields_by_name:
            setattr(q, field, "f" * 64)
    if method.startswith(IMAGE) and "image" in q.DESCRIPTOR.fields_by_name:
        q.image.image = "TEST-foreign-image"
    wire = raw(q)
    result = policy.select(scope, method, wire)
    assert result.kind == ("merge" if method.rsplit("/", 1)[1] in MERGED else "primary")
    assert result.raw is wire and result.method == method


@pytest.mark.parametrize(
    "method",
    [
        m
        for m in METHODS
        if m.rsplit("/", 1)[1]
        in {
            "StartContainer",
            "StopContainer",
            "RemoveContainer",
            "ContainerStatus",
            "ExecSync",
            "Exec",
            "Attach",
            "UpdateContainerResources",
            "ReopenContainerLog",
            "ContainerStats",
            "CheckpointContainer",
            "StopPodSandbox",
            "RemovePodSandbox",
            "PodSandboxStatus",
            "PortForward",
            "PodSandboxStats",
            "UpdatePodSandboxResources",
        }
    ],
)
@pytest.mark.parametrize("identifier", ["1" * 64, "2" * 64])
def test_any_original_signed_ID_reserves_domain_even_wrong_kind_or_unsupported_method(
    scope, method, identifier
):
    q = query(method)
    field = "container_id" if "container_id" in q.DESCRIPTOR.fields_by_name else "pod_sandbox_id"
    setattr(q, field, identifier)
    result = policy.select(scope, method, raw(q))
    assert result.kind == "scoped" and result.scoped_raw == result.raw


@pytest.mark.parametrize(
    "name,hint",
    [
        ("RunPodSandbox", "namespace"),
        ("RunPodSandbox", "uid"),
        ("RunPodSandbox", "handler"),
        ("CreateContainer", "namespace"),
        ("CreateContainer", "uid"),
        ("CreateContainer", "id"),
    ],
)
def test_any_original_scope_hint_never_falls_back_when_other_fields_are_foreign(scope, name, hint):
    q = query(R + name)
    original, _ = scope.original.original()
    metadata = q.config.metadata if name == "RunPodSandbox" else q.sandbox_config.metadata
    metadata.namespace, metadata.uid = "TEST-other", "TEST-other-uid"
    if name == "RunPodSandbox":
        q.runtime_handler = "TEST-other-handler"
    else:
        q.pod_sandbox_id = "f" * 64
    if hint == "namespace":
        metadata.namespace = original.config.metadata.namespace
    elif hint == "uid":
        metadata.uid = original.config.metadata.uid
    elif hint == "handler":
        q.runtime_handler = original.runtime_handler
    elif hint == "id":
        q.pod_sandbox_id = scope.original.sandbox_id
    assert policy.select(scope, R + name, raw(q)).kind == "scoped"


@pytest.mark.parametrize("name", ["ImageStatus", "PullImage", "RemoveImage", "ListImages"])
@pytest.mark.parametrize("which", ["sandbox", "application", "verified-config"])
def test_original_image_refs_and_verified_config_ID_never_default_to_primary(scope, name, which):
    _, create = scope.original.original()
    ref = {
        "sandbox": scope.original.sandbox_image,
        "application": create.config.image.image,
        "verified-config": scope.image_aliases[0],
    }[which]
    q = query(IMAGE + name)
    (q.filter.image if name == "ListImages" else q.image).image = ref
    assert policy.select(scope, IMAGE + name, raw(q)).kind == (
        "merge" if name in {"ImageStatus", "ListImages"} else "scoped"
    )


@pytest.mark.parametrize(
    "name", ["ListPodSandbox", "ListContainers", "ListPodSandboxStats", "ListContainerStats"]
)
def test_list_prefix_is_merge_and_only_scoped_read_is_narrowed_first_raw_preserved(scope, name):
    q = query(R + name)
    own = (
        scope.original.sandbox_id
        if name in {"ListPodSandbox", "ListPodSandboxStats"}
        else scope.original.container_id
    )
    q.filter.id = own[:7]
    wire = raw(q)
    result = policy.select(scope, R + name, wire)
    assert result.kind == "merge" and result.raw is wire
    assert query(R + name).FromString(result.scoped_raw).filter.id == own
    assert q.filter.id == own[:7]
    q.filter.id = "f" * 64
    assert policy.select(scope, R + name, raw(q)).kind == "primary"


@pytest.mark.parametrize(
    "name", ["ListPodSandbox", "ListContainers", "ListPodSandboxStats", "ListContainerStats"]
)
def test_labels_are_not_exclusive_ownership_and_nonmatching_filter_excludes_scoped_view(
    scope, name
):
    sandbox, create = scope.original.original()
    labels = (
        sandbox.config.labels
        if name in {"ListPodSandbox", "ListPodSandboxStats"}
        else create.config.labels
    )
    q = query(R + name)
    q.filter.label_selector.update(labels)
    assert policy.select(scope, R + name, raw(q)).kind == "merge"
    q.filter.label_selector["TEST-foreign-label"] = "not-original"
    assert policy.select(scope, R + name, raw(q)).kind == "primary"


@pytest.mark.parametrize("own_first", [True, False])
def test_duplicate_ID_can_never_hide_original_domain_through_protobuf_merge(scope, own_first):
    q, other = query(R + "StartContainer"), query(R + "StartContainer")
    q.container_id, other.container_id = scope.original.container_id, "f" * 64
    wire = raw(q) + raw(other) if own_first else raw(other) + raw(q)
    with pytest.raises(ValueError):
        policy.select(scope, R + "StartContainer", wire)


def test_duplicate_nested_namespace_or_enclosing_config_is_not_primary(scope):
    q, other = query(R + "RunPodSandbox"), query(R + "RunPodSandbox")
    q.config.metadata.namespace = scope.original.original()[0].config.metadata.namespace
    other.config.metadata.namespace = "TEST-foreign"
    with pytest.raises(ValueError):
        policy.select(scope, R + "RunPodSandbox", raw(q) + raw(other))


def test_large_ordinary_primary_unknown_fields_preserved_but_not_scope_approval(scope):
    q = query(R + "ExecSync")
    q.container_id = "f" * 64
    q.cmd.append("x" * 70000)
    # Unknown field100 varint1: preserved for the original backend, no new authority.
    wire = raw(q) + b"\xa0\x06\x01"
    result = policy.select(scope, R + "ExecSync", wire)
    assert result.kind == "primary" and result.raw is wire


@pytest.mark.parametrize(
    "method,wire",
    [
        (R + "Foreign", b""),
        ("/debug.Service/Run", b""),
        (R + "StartContainer", b"\xff"),
        (R + "StartContainer", b"\x08\x01"),
        pytest.param(R + "StartContainer", b"x" * (policy.MAX_PRIMARY_WIRE + 1), id="oversized"),
    ],
)
def test_invalid_service_wire_or_ambiguous_identity_fails_closed(scope, method, wire):
    with pytest.raises(ValueError):
        policy.select(scope, method, wire)


def test_unissued_ids_are_only_metadata_and_invalid_colliding_scope_rejected(scope):
    unissued = replace(scope, original=replace(scope.original, sandbox_id=None, container_id=None))
    assert policy.select(unissued, R + "ListContainers", b"").kind == "primary"
    bad = replace(scope, original=replace(scope.original, container_id=scope.original.sandbox_id))
    with pytest.raises(ValueError):
        policy.select(bad, R + "ListContainers", b"")


@pytest.mark.parametrize(
    "name", ["ContainerStatus", "RemoveContainer", "Exec", "StopPodSandbox", "CreateContainer"]
)
@pytest.mark.parametrize("identifier", ["1" * 64, "2" * 64])
def test_direct_short_original_ID_never_defaults_to_primary(scope, name, identifier):
    q = query(R + name)
    field = "container_id" if "container_id" in q.DESCRIPTOR.fields_by_name else "pod_sandbox_id"
    setattr(q, field, identifier[:8])
    result = policy.select(scope, R + name, raw(q))
    assert result.kind == "scoped" and result.scoped_raw == raw(q)


@pytest.mark.parametrize("name", ["ListContainers", "ListContainerStats"])
def test_foreign_list_sandbox_constraint_does_not_merge_unrelated_scoped_container(scope, name):
    q = query(R + name)
    q.filter.pod_sandbox_id = "f" * 64
    assert policy.select(scope, R + name, raw(q)).kind == "primary"


@pytest.mark.parametrize("name", ["ListContainers", "ListContainerStats"])
def test_short_original_sandbox_list_constraint_only_narrows_scoped_read(scope, name):
    q = query(R + name)
    q.filter.pod_sandbox_id = scope.original.sandbox_id[:8]
    wire = raw(q)
    result = policy.select(scope, R + name, wire)
    assert result.kind == "merge" and result.raw is wire
    assert (
        query(R + name).FromString(result.scoped_raw).filter.pod_sandbox_id
        == scope.original.sandbox_id
    )


@pytest.mark.parametrize("name", ["ImageStatus", "PullImage", "RemoveImage", "ListImages"])
@pytest.mark.parametrize("token", ["sha256:" + "a" * 64, "sha256:" + "a" * 8, "a" * 64, "a" * 8])
def test_verified_config_ID_short_and_algorithmless_forms_never_default_primary(scope, name, token):
    q = query(IMAGE + name)
    (q.filter.image if name == "ListImages" else q.image).image = token
    assert policy.select(scope, IMAGE + name, raw(q)).kind == (
        "merge" if name in {"ImageStatus", "ListImages"} else "scoped"
    )
