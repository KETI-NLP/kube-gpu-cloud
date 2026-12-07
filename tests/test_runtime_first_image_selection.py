"""Explicit pre-reserve references; real local OCI/child, no actual GPU grant."""

import ast
import hashlib
import inspect
import json
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from gpu_platform_agent.runtime_kubelet_images import PreparedExecutionImages, PreparedKubeletChild
from gpu_platform_agent.runtime_member_compile import prepare_template
from gpu_platform_agent.runtime_node_image_session import prepare_once
from gpu_platform_evidence import canonical
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_kubelet_images import image_inputs as image_inputs
from test_runtime_operating_member_path import planned as planned
from test_runtime_original_installer_startup import factory as factory

from scripts import runtime_original_installer_startup as startup
from scripts import runtime_original_native_frame as frame


@pytest.fixture
def selected(image_inputs):
    uid = "11111111-1111-4111-8111-111111111111"
    return dict(
        target=dict(node_uid=uid),
        user_runtime=dict(nodes=[dict(uid=uid, architecture="amd64")]),
        source_inputs=dict(
            pause=deepcopy(image_inputs["sandbox"]),
            user_archive=dict(destination=image_inputs["application"]["archive"]),
        ),
        application_image=deepcopy(image_inputs["application"]),
        template=dict(create_config=dict(linux=dict(security_context={}))),
    )


def test_image_reference_never_read_from_forbidden_create_residue(selected, image_inputs):
    assert "image" not in selected["template"]["create_config"]
    assert frame.first_image_inputs(selected) == image_inputs
    # A different residue cannot silently replace the independent selection.
    selected["template"]["create_config"]["image"] = {"image": "foreign"}
    assert frame.first_image_inputs(selected) == image_inputs
    # Full prepare_template still rejects such an image field independently.


def test_pure_selection_is_detached_and_no_IO_or_child(selected, monkeypatch):
    before = canonical(selected)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    result = frame.first_image_inputs(selected)
    result["application"]["reference"] = "changed"
    assert canonical(selected) == before


def test_valid_full_operating_template_excludes_application_image(selected, planned):
    document = planned[0]
    assert canonical(prepare_template(document)) == canonical(document)
    assert "image" not in document["create_config"]
    selected["template"] = deepcopy(document)
    assert frame.first_image_inputs(selected)["application"] == selected["application_image"]
    document["create_config"]["image"] = {"image": selected["application_image"]["reference"]}
    with pytest.raises(ValueError):
        prepare_template(document)  # Never weaken the independent CRI policy gate.


def test_missing_explicit_selection_rejects_full_frame_before_private_writes(selected, monkeypatch):
    import hashlib

    del selected["application_image"]
    for name in ("first_driver", "bootstrap_journal", "driver_probe"):
        selected[name + "_code"] = "TEST-only-no-effects"
        selected[name + "_sha256"] = hashlib.sha256(b"TEST-only-no-effects").hexdigest()
    monkeypatch.setattr(frame, "stage_write", lambda *_a, **_kw: pytest.fail("private write"))
    with pytest.raises(KeyError, match="application_image"):
        frame._main(selected, None, None)


@pytest.mark.parametrize(
    "fault",
    [
        "missing-selection",
        "extra-selection-field",
        "missing-reference",
        "missing-archive",
        "missing-architecture",
        "different-archive",
        "relative-archive",
        "traversal-archive",
        "wrong-architecture",
        "bool-architecture",
        "missing-node",
        "duplicate-node",
        "unsupported-node-architecture",
        "missing-pause",
        "missing-original-destination",
        "floating-reference",
        "bad-digest",
        "uppercase-digest",
        "space-reference",
        "empty-name",
        "second-at",
        "second-digest",
        "pause-bad-digest",
    ],
)
def test_bad_independent_selection_denied_before_IO_or_bootstrap_packet(
    selected, fault, monkeypatch
):
    v = selected
    application = v["application_image"]
    if fault == "missing-selection":
        del v["application_image"]
    elif fault == "extra-selection-field":
        application["approved"] = True
    elif fault.startswith("missing-") and fault.split("missing-", 1)[1] in application:
        del application[fault.split("missing-", 1)[1]]
    elif fault == "different-archive":
        application["archive"] = "/TEST/foreign.tar"
    elif fault in {"relative-archive", "traversal-archive"}:
        path = "relative.tar" if fault == "relative-archive" else "/TEST/../foreign.tar"
        application["archive"] = v["source_inputs"]["user_archive"]["destination"] = path
    elif fault in {"wrong-architecture", "bool-architecture"}:
        application["architecture"] = "arm64" if fault == "wrong-architecture" else True
    elif fault == "missing-node":
        v["user_runtime"]["nodes"] = []
    elif fault == "duplicate-node":
        v["user_runtime"]["nodes"] *= 2
    elif fault == "unsupported-node-architecture":
        application["architecture"] = v["user_runtime"]["nodes"][0]["architecture"] = "ppc64le"
    elif fault == "missing-pause":
        del v["source_inputs"]["pause"]
    elif fault == "missing-original-destination":
        del v["source_inputs"]["user_archive"]["destination"]
    elif fault == "pause-bad-digest":
        v["source_inputs"]["pause"]["reference"] = "pause@sha256:bad"
    else:
        application["reference"] = {
            "floating-reference": "image:latest",
            "bad-digest": "image@sha256:bad",
            "uppercase-digest": "image@sha256:" + "A" * 64,
            "space-reference": "image x@sha256:" + "a" * 64,
            "empty-name": "@sha256:" + "a" * 64,
            "second-at": "foreign@image@sha256:" + "a" * 64,
            "second-digest": "image@sha256:" + "a" * 64 + "@sha256:" + "b" * 64,
        }[fault]
    before = canonical(v)
    monkeypatch.setattr(os, "open", lambda *_a, **_kw: pytest.fail("IO"))
    # The trusted packet codec still accepts legacy metadata-only packets;
    # the actual native frame requires this field before its first write.
    operations = (
        (frame.first_image_inputs,)
        if fault == "missing-selection"
        else (frame.first_image_inputs, startup.packet)
    )
    for operation in operations:
        with pytest.raises((ValueError, KeyError, TypeError)):
            operation(v)
    assert canonical(v) == before


def test_packet_checks_explicit_inputs_and_keeps_committed_frame(selected):
    raw = startup.packet(selected)
    loader, inputs, empty = raw.split(b"\n")
    import json

    assert not empty and json.loads(loader)["code"] == inspect.getsource(frame)
    assert json.loads(inputs)["application_image"] == selected["application_image"]


def test_competing_and_reopened_authoring_does_not_create_or_cache_approvals(selected):
    import json

    before = canonical(selected)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: frame.first_image_inputs(selected), range(32)))
    reopened = json.loads(before)
    assert frame.first_image_inputs(reopened) == results[0]
    assert canonical(selected) == before and len({id(r) for r in results}) == 32


def test_same_real_child_retains_full_OCI_approvals_before_member(selected):
    child = PreparedKubeletChild(frame.first_image_inputs(selected))
    try:
        child.prepare()
        first = child.child.pid, child.handle.fd, child.handle.inspect()
        child.check_images()
        assert (child.child.pid, child.handle.fd, child.handle.inspect()) == first
        assert not child.run_attempted
        with pytest.raises(ValueError):
            child.prepare()
    finally:
        child.close()


def test_later_reference_mismatch_does_not_replace_verified_original(selected):
    values = frame.first_image_inputs(selected)
    prepared = PreparedExecutionImages(values)
    original = prepared.image("application", **values["application"])
    wrong = values["application"] | dict(reference="foreign@sha256:" + "f" * 64)
    with pytest.raises(ValueError):
        prepared.image("application", **wrong)
    assert prepared.image("application", **values["application"]) is original


def test_original_child_reports_measured_archives_without_control_descriptors(selected):
    values = frame.first_image_inputs(selected)
    child = PreparedKubeletChild(values)
    try:
        child.prepare(report_images=True)
        wire = child.original_measurements()
        measured = json.loads(wire)
        startup.verify_prepared_images(measured, values)
        local = PreparedExecutionImages(values)
        assert measured == local.measurements()
        assert child.original_measurements() == wire
        assert not child.run_attempted and child.state == "ready"
        for field, wrong in (
            ("reference", "foreign"),
            ("architecture", "wrong"),
            ("tree_sha256", ""),
        ):
            changed = deepcopy(measured)
            changed["application"][field] = wrong
            with pytest.raises(ValueError):
                startup.verify_prepared_images(changed, values)
    finally:
        child.close()


def test_replayed_node_receipt_matches_only_the_same_native_image_measurements(selected, tmp_path):
    selection = frame.first_image_inputs(selected)
    now = datetime.now(UTC)
    approval = dict(
        state="StartInputVerified",
        session_opened=False,
        attempt_id="attempt",
        valid_until=(now + timedelta(minutes=1)).isoformat(),
    )
    report = dict(
        deployment_id="deployment",
        scope_id="scope",
        cluster_uid="cluster",
        workload_namespace_uid="namespace",
        node_uid=selected["target"]["node_uid"],
        boot_id="boot",
        service_account_uid="node-account",
        architecture="amd64",
        start_input=approval,
    )

    def prepare():
        return prepare_once(
            tmp_path / "node.sqlite", selection, report, lambda: now, lambda: approval
        )

    stored = prepare()
    pin = {
        "request_sha256": frame.digest(report),
        "images_sha256": hashlib.sha256(stored).hexdigest(),
    }
    child = PreparedKubeletChild(selection)
    try:
        child.prepare(report_images=True)
        measured = json.loads(child.original_measurements())
        assert frame.node_preparation_binding(pin, measurements=measured) == pin
        assert prepare() == stored == child.original_measurements()
        measured["application"]["tree_sha256"] = "0" * 64
        with pytest.raises(ValueError):
            frame.node_preparation_binding(pin, measurements=measured)
    finally:
        child.close()


@pytest.mark.parametrize("mismatch", [False, True])
def test_central_handshake_binds_measurements_to_original_selection(factory, selected, mismatch):
    measured = PreparedExecutionImages(frame.first_image_inputs(selected)).measurements()
    if mismatch:
        measured["application"]["reference"] = "foreign@sha256:" + "a" * 64
    run = factory(measurements=measured)
    run.inputs.update({k: selected[k] for k in ("application_image", "source_inputs")})
    run.inputs["user_runtime"]["nodes"] = [
        {"uid": run.expected["node_uid"], "architecture": "amd64"}
    ]
    run.start.send(startup.packet(run.inputs))
    if mismatch:
        with pytest.raises(ValueError):
            run.start.receive_ready()
        assert run.start.s1_wire is None
    else:
        run.start.receive_ready()
        assert json.loads(run.start.s1_wire)["originals"]["prepared_images"] == measured


@pytest.mark.parametrize("response", ["matched", "missing", "stale-request"])
def test_s1_requires_the_sent_start_commitment_even_with_identical_images(
    factory, selected, response
):
    measured = PreparedExecutionImages(frame.first_image_inputs(selected)).measurements()
    pin = dict(request_sha256="a" * 64, images_sha256=frame.digest(measured))
    returned = {
        "matched": pin,
        "missing": None,
        "stale-request": pin | {"request_sha256": "b" * 64},
    }[response]
    run = factory(measurements=measured, node_preparation=returned)
    run.inputs.update({k: selected[k] for k in ("application_image", "source_inputs")})
    run.inputs["user_runtime"]["nodes"] = [
        {"uid": run.expected["node_uid"], "architecture": "amd64"}
    ]
    run.inputs["node_preparation"] = pin
    run.start.send(startup.packet(run.inputs))
    if response == "matched":
        run.start.receive_ready()
        assert json.loads(run.start.s1_wire)["originals"]["node_preparation"] == pin
    else:
        with pytest.raises(ValueError):
            run.start.receive_ready()
        assert run.start.s1_wire is None


def test_original_frame_selection_precedes_private_writes_and_no_CRI_image_lookup():
    source = inspect.getsource(frame._main)
    tree = ast.parse(source)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    selection = next(n.lineno for n in calls if ast.unparse(n.func) == "first_image_inputs")
    first_write = min(n.lineno for n in calls if ast.unparse(n.func) == "write")
    assert selection < first_write
    assert 'document["create_config"]["image"]["image"]' not in source
    assert "PreparedKubeletChild(prepared_image_inputs)" in source
