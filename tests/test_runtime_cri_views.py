"""TEST protobuf lists only: never cluster, ownership or physical authority."""

from dataclasses import replace

import pytest
import test_runtime_gpu_host_execution as fixtures
import test_runtime_kubelet_queries as queries
from gpu_platform_evidence import runtime_cri_packets as packet
from gpu_platform_evidence import runtime_cri_queries as query
from gpu_platform_evidence import runtime_cri_views as view
from gpu_platform_evidence.runtime_cri_domains import DomainScope
from gpu_platform_evidence.runtime_cri_wire import message

target = fixtures.target
declaration = fixtures.declaration


@pytest.fixture
def scope(declaration):
    original = queries.scope(declaration)
    sandbox, create = original.original()
    sandbox.config.labels["TEST-team"] = "original"
    create.sandbox_config.CopyFrom(sandbox.config)
    create.config.labels["TEST-team"] = "original"
    return DomainScope(
        replace(original, sandbox_raw=query.wire(sandbox), create_raw=query.wire(create))
    )


def scoped_reply(scope, name, request=b""):
    method = next(m for m in view.METHODS if m.endswith("/" + name))
    plan = query.prepare(scope.original, method, request)
    return query.result(
        plan,
        tuple(
            query.wire(queries.reply(name, raw, scope.original, dict(sandbox=1, container=3)))
            for raw in plan.requests
        ),
    )


def records(raw, name):
    return getattr(message(name + "Response").FromString(raw), view.FIELDS[name])


@pytest.mark.parametrize("method", view.METHODS)
def test_union_preserves_primary_order_unknown_fields_and_identical_dedup(scope, method):
    name = method.rsplit("/", 1)[1]
    scoped = scoped_reply(scope, name)
    primary = message(name + "Response").FromString(scoped)
    row = getattr(primary, view.FIELDS[name]).add()
    row.id = "foreign"
    if name == "ListContainers":
        row.pod_sandbox_id = "foreign-parent"
    # Ordinary extension remains present, not silently removed by composition.
    result = view.compose(scope, method, b"", query.wire(primary) + b"\xa0\x06\x01", scoped)
    assert [r.id for r in records(result, name)] == [
        r.id for r in getattr(primary, view.FIELDS[name])
    ]
    assert result.endswith(b"\xa0\x06\x01")
    assert query.wire(primary) != result


@pytest.mark.parametrize("method", view.METHODS)
def test_missing_primary_records_appended_without_synthesizing_states(scope, method):
    name = method.rsplit("/", 1)[1]
    scoped = scoped_reply(scope, name)
    assert view.compose(scope, method, b"", b"", scoped) == scoped


@pytest.mark.parametrize("method", view.METHODS)
@pytest.mark.parametrize("failure", ["duplicate", "conflict", "malformed", "oversize"])
def test_invalid_or_conflicting_primary_never_returns_partial_view(scope, method, failure):
    name = method.rsplit("/", 1)[1]
    scoped = scoped_reply(scope, name)
    primary = message(name + "Response").FromString(scoped)
    rows = getattr(primary, view.FIELDS[name])
    if failure == "duplicate":
        rows.add().CopyFrom(rows[0])
    elif failure == "conflict":
        if name == "ListImages":
            rows[0].size += 1
        else:
            rows[0].state = 0
    raw = query.wire(primary)
    if failure == "malformed":
        raw = b"\x0a\xff"
    elif failure == "oversize":
        raw = b"x" * ((16 << 20) + 1)
    with pytest.raises(ValueError):
        view.compose(scope, method, b"", raw, scoped)


@pytest.mark.parametrize("name", ["ListPodSandbox", "ListContainers"])
@pytest.mark.parametrize(
    "failure", ["identity", "same-owner-foreign-id", "state", "labels", "prefix"]
)
def test_original_identity_filter_and_ambiguous_prefix(scope, name, failure):
    method = next(m for m in view.METHODS if m.endswith("/" + name))
    scoped = scoped_reply(scope, name)
    primary = message(name + "Response").FromString(scoped)
    row = getattr(primary, view.FIELDS[name])[0]
    request = message(name + "Request")()
    if failure == "identity":
        row.metadata.name = "forged"
    elif failure == "same-owner-foreign-id":
        row.id = "foreign"
    elif failure == "state":
        request.filter.state.state = 0
    elif failure == "labels":
        original = row.labels
        key, value = next(iter(original.items()), ("TEST-label", "TEST-original"))
        request.filter.label_selector[key] = value
        row.labels[key] = "wrong"
    else:
        request.filter.id = row.id[:8]
        foreign = getattr(primary, view.FIELDS[name]).add()
        foreign.id = row.id[:8] + "f" * 56
        if name == "ListContainers":
            foreign.pod_sandbox_id = "foreign-parent"
    with pytest.raises(ValueError):
        view.compose(scope, method, query.wire(request), query.wire(primary), scoped)


@pytest.mark.parametrize("method", view.METHODS)
def test_scoped_reply_cannot_inject_foreign_record(scope, method):
    name = method.rsplit("/", 1)[1]
    raw = message(name + "Response").FromString(scoped_reply(scope, name))
    getattr(raw, view.FIELDS[name])[0].id = "foreign"
    with pytest.raises(ValueError):
        view.compose(scope, method, b"", b"", query.wire(raw))


def test_image_config_alias_is_verified_not_adopted_from_backend(scope):
    method = "/runtime.v1.ImageService/ListImages"
    raw = scoped_reply(scope, "ListImages")
    pinned = replace(scope, image_aliases=tuple(r.id for r in records(raw, "ListImages")))
    assert view.compose(pinned, method, b"", raw, raw) == raw
    with pytest.raises(ValueError):
        view.compose(replace(scope, image_aliases=("sha256:" + "e" * 64,)), method, b"", raw, raw)


def test_repeated_wire_identity_cannot_be_hidden_by_protobuf_last_value(scope):
    method = "/runtime.v1.RuntimeService/ListContainers"
    scoped = scoped_reply(scope, "ListContainers")
    row = records(scoped, "ListContainers")[0].SerializeToString(deterministic=True)
    row = b"\x0a\x07foreign" + row
    # Two-byte length for this TEST record.
    primary = b"\x0a" + bytes([(len(row) & 127) | 128, len(row) >> 7]) + row
    with pytest.raises(ValueError):
        view.compose(scope, method, b"", primary, scoped)


def test_same_image_reference_different_config_ids_is_a_conflict(scope):
    method = "/runtime.v1.ImageService/ListImages"
    scoped = scoped_reply(scope, "ListImages")
    primary = message("ListImagesResponse").FromString(scoped)
    primary.images[0].id = "sha256:" + "b" * 64
    with pytest.raises(ValueError):
        view.compose(scope, method, b"", primary.SerializeToString(), scoped)


def test_original_pause_and_application_config_aliases_cannot_be_swapped(scope):
    method = "/runtime.v1.ImageService/ListImages"
    raw = scoped_reply(scope, "ListImages")
    aliases = tuple(r.id for r in records(raw, "ListImages"))
    assert len(aliases) == 2 and aliases[0] != aliases[1]
    with pytest.raises(ValueError):
        view.compose(replace(scope, image_aliases=aliases[::-1]), method, b"", raw, raw)


def test_old_single_phase_packet_cannot_be_interpreted_as_a_new_request_or_reply():
    raw = packet.encode(b"TEST-correlation", packet.PRIMARY_REPLY, 0, 0, b"")
    assert raw[:8] == b"GPCRID05"
    with pytest.raises(ValueError):
        packet.decode(b"GPCRID02" + raw[8:])
