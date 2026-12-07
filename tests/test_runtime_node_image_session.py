from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event

import pytest
from gpu_platform_agent import runtime_node_image_session as session
from gpu_platform_agent.runtime_kubelet_images import PreparedExecutionImages
from gpu_platform_evidence import canonical
from test_runtime_kubelet_images import image_inputs as image_inputs


def test_node_prepares_once_on_concurrent_and_repeated_requests(
    tmp_path, image_inputs, monkeypatch
):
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
        node_uid="node",
        boot_id="boot",
        service_account_uid="account",
        architecture="amd64",
        start_input=approval,
    )
    expected = canonical(PreparedExecutionImages(image_inputs).measurements())
    entered, release = Event(), Event()
    calls = []

    def prepare(inputs):
        calls.append(1)
        entered.set()
        assert release.wait(5)
        return PreparedExecutionImages(inputs)

    def invoke():
        return session.prepare_once(
            tmp_path / "state.db", image_inputs, report, lambda: now, lambda: approval
        )

    monkeypatch.setattr(session, "PreparedExecutionImages", prepare)
    with ThreadPoolExecutor() as pool:
        first = pool.submit(invoke)
        try:
            assert entered.wait(5)
            with pytest.raises(ValueError, match="incomplete"):
                invoke()
        finally:
            release.set()
        assert first.result() == expected
    assert invoke() == expected
    report["workload_namespace_uid"] = "replacement"
    with pytest.raises(ValueError, match="already bound"):
        invoke()
    assert len(calls) == 1


def test_original_start_belongs_to_the_first_pod_and_survives_reopen(tmp_path, image_inputs):
    now = datetime.now(UTC)
    start = dict(
        state="StartInputVerified",
        session_opened=False,
        attempt_id="attempt",
        review_uid="review",
        request_uid="request",
        valid_until=(now + timedelta(minutes=1)).isoformat(),
    )
    report = dict(
        deployment_id="deployment",
        scope_id="scope",
        cluster_uid="cluster",
        workload_namespace_uid="ns",
        node_uid="node",
        boot_id="boot",
        service_account_uid="account",
        architecture="amd64",
        reporter_pod_uid="original-pod",
        start_input=start,
    )
    database = tmp_path / "node preparation.db"

    def prepare(row):
        return session.prepare_once(database, image_inputs, row, lambda: now, lambda: start)

    receipt = prepare(report)
    expected = session.original_start(report, receipt)
    wire = session.read_original_start(database, expected, lambda: now, lambda: start)
    assert wire == canonical(expected)
    assert prepare(report) == receipt
    with pytest.raises(ValueError, match="already bound"):
        prepare(report | {"reporter_pod_uid": "replacement"})
    with pytest.raises(ValueError, match="changed"):
        session.read_original_start(
            database, expected | {"sender_pod_uid": "replacement"}, lambda: now, lambda: start
        )
    with pytest.raises(ValueError, match="approval changed"):
        session.read_original_start(
            database, expected, lambda: now + timedelta(minutes=1), lambda: start
        )


@pytest.mark.parametrize("lose_child", [False, True])
def test_reviewed_entry_binds_live_node_rights_placement_and_committed_request(
    tmp_path, image_inputs, monkeypatch, lose_child
):
    now = datetime.now(UTC)
    start = dict(
        state="StartInputVerified",
        session_opened=False,
        attempt_id="attempt",
        request_uid="request",
        review_uid="review",
        valid_until=(now + timedelta(minutes=1)).isoformat(),
    )
    placement = dict(
        runtime_class_uid="runtime",
        handler="handler",
        issued_at=now.isoformat(),
        expires_at=start["valid_until"],
        attempt_id=start["attempt_id"],
        system_pod_create=False,
    )
    report = dict(
        deployment_id="deployment",
        scope_id="scope",
        node="spark",
        node_uid="node",
        boot_id="boot",
        cluster_uid="cluster",
        architecture="amd64",
        workload_namespace_uid="namespace",
        service_account_uid="account",
        service_account="system:serviceaccount:ns:node",
        reporter_pod_uid="pod",
        preparation=placement,
        start_input=start,
    )
    db = tmp_path / "review.db"

    def open_request(initial, live):
        return session.prepare_reviewed_start(db, image_inputs, initial, lambda: now, lambda: live)

    for changed in (
        {"reporter_pod_uid": "new-pod"},
        {"service_account_uid": "new-account"},
        {"preparation": placement | {"system_pod_create": True}},
    ):
        with pytest.raises(ValueError):
            open_request(report, report | changed)
    assert not db.exists()
    seen = []

    from gpu_platform_agent import runtime_kubelet_images

    children = []
    child_type = runtime_kubelet_images.PreparedKubeletChild

    def create_child(selection):
        child = child_type(selection)
        children.append(child)
        return child

    monkeypatch.setattr(runtime_kubelet_images, "PreparedKubeletChild", create_child)

    def serve(read):
        (child,) = children
        handle = child.handle
        original = handle.inspect()
        seen.append(read())
        if lose_child:
            child.request_stop()
            child.child.wait(timeout=5)
            read()  # A committed database receipt cannot replace the live child.
            pytest.fail("read returned after original child exit")
        seen.append(read())
        assert child.handle is handle and handle.inspect() == original

    def invoke():
        return session.prepare_reviewed_start(
            db, image_inputs, report, lambda: now, lambda: report, serve=serve
        )

    if lose_child:
        with pytest.raises(ValueError):
            invoke()
        assert len(seen) == 1
        with pytest.raises(ValueError, match="process is no longer available"):
            invoke()
        assert len(children) == 1 and children[0].closed
        return

    first = invoke()
    assert len(children) == 1 and children[0].closed and children[0].child.poll() is not None
    assert seen == [first, first]
    with pytest.raises(ValueError, match="process is no longer available"):
        session.prepare_reviewed_start(
            db, image_inputs, report, lambda: now, lambda: report, serve=serve
        )
    assert len(seen) == 2
    assert first == open_request(report, report)
    assert (
        first["prepared_images_sha256"]
        == session.hashlib.sha256(
            canonical(PreparedExecutionImages(image_inputs).measurements())
        ).hexdigest()
    )
    changed = report | {"preparation": placement | {"runtime_class_uid": "another-runtime"}}
    with pytest.raises(ValueError, match="already bound"):
        open_request(changed, changed)
