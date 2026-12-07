"""Real original S1/leases/journal, TEST immutable/root-owner/host/CUDA ports."""

# ruff: noqa: F811
import base64
import copy
import hashlib
import json
from contextlib import contextmanager
from dataclasses import asdict
from uuid import uuid4

import pytest
import test_incident_native_retirement as retirement_tests
from gpu_platform_agent import incident_pre_native as native
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import incident_pre_native_closure as closure
from test_incident_native_retirement import prepared as base_prepared
from test_incident_pre_native import producer as producer
from test_incident_pre_native import run, state
from test_incident_s1_write_fence import case as case


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    previous_case = retirement_tests.case

    def current_case(path):
        startup, parent, pin = previous_case(path)
        startup["journal"]["host_bootstrap"]["target"].update(
            contract="gpu-platform-nri-s1-pilot-target/v3",
            architecture="amd64",
            node="workstation1",
        )
        return startup, parent, pin

    monkeypatch.setattr(retirement_tests, "case", current_case)
    original = base_prepared.__wrapped__(tmp_path, monkeypatch)
    s = next(original)
    root = tmp_path / "TEST-native-root"
    root.mkdir(mode=0o700)
    root_pin = native.DirectoryPin.capture(str(root))
    declared_root = dict(
        path="/var/lib/gpu-platform/TEST-native-root", pin=asdict(root_pin) | dict(owner=0)
    )
    old_ready = json.loads(s.ready)
    originals = old_ready["originals"]
    template = dict(
        execution=dict(
            native=dict(root=declared_root["path"], root_pin=declared_root["pin"]), rpc={}
        )
    )
    originals.update(
        startup=s.startup,
        native_root=declared_root,
        prepared_template=template,
        prepared_template_sha256=digest(template),
        original_child_images_prepared_before_reserve=True,
    )
    old_ready.update(
        originals_sha256=digest(originals),
        same_private_FDs=True,
        originals_alive=True,
        prepared_before_reserve=True,
        bootstrap_journal_prepared=True,
        physical_or_settlement_authority=False,
    )
    s.ready = canonical(old_ready)
    node = s.view["custody"]["custody"]["custody"]["nodes"][0]
    node["bootstrap_ready_sha256"] = hashlib.sha256(s.ready).hexdigest()
    node["prepared_template_sha256"] = digest(template)
    header_target = s.startup["journal"]["host_bootstrap"]["target"]
    node["node"]["name"] = header_target["node"]
    request = s.view["incident"]["incident"]
    s.view["incident"]["execution_retirement"]["incident_request_sha256"] = digest(request)
    s.view["custody"]["custody"]["request_sha256"] = digest(request)
    terminal = canonical(
        {
            node["node"]["name"]: dict(
                GPU_return_or_settlement=False, record=node["terminal"], terminal_exit_code=0
            )
        }
    )
    node["terminal_artifact_sha256"] = hashlib.sha256(terminal).hexdigest()
    s.view["custody"]["custody"]["custody_sha256"] = digest(s.view["custody"]["custody"]["custody"])
    s.terminal, s.test_root = terminal, root
    real_opened, real_pin = native.opened, native.DirectoryPin

    @contextmanager
    def opened(path, **kwargs):
        with real_opened(str(root) if path == declared_root["path"] else path, **kwargs) as fd:
            yield fd

    def projected_pin(**kwargs):
        if kwargs == declared_root["pin"]:
            return root_pin  # TEST root-owned projection, actual inode/path checks.
        return real_pin(**kwargs)

    monkeypatch.setattr(native, "opened", opened)
    monkeypatch.setattr(native, "DirectoryPin", projected_pin)
    try:
        yield s
    finally:
        next(original, None)


def execute(f, create=False):
    return native.probe(
        f.directory,
        f.binding,
        f.key,
        f.remote,
        f.case.journal,
        f.case.original.ready,
        create=create,
        terminal=f.case.original.terminal,
    )


def test_complete_original_capture_and_durable_qualification_replays_without_GPU(producer):
    f = producer
    value = execute(f, True)
    assert len(value["records"]) == 4 and state(f)["qualification"] is not None
    assert execute(f) == value and len(f.calls) == 1
    assert not state(f)["release_verified"]
    with pytest.raises(ValueError):
        run(f)  # Qualified replay cannot omit the original terminal.


def test_nonempty_original_native_root_refuses_before_dispatch(producer):
    f = producer
    (f.case.original.test_root / "TEST-container").touch()
    with pytest.raises(ValueError):
        execute(f, True)
    assert not f.calls and state(f)["sequence"] == 0


def test_bad_positive_terminal_bytes_refuse_before_effect(producer):
    f = producer
    f.case.original.terminal = b"{}"
    with pytest.raises(ValueError):
        execute(f, True)
    assert not f.calls and state(f)["sequence"] == 0


def test_interrupted_exit_is_bound_to_the_exact_incident_and_empty_runtime_cut():
    holder = dict(
        unit="gpu-platform-runtime@1-2-0.service",
        invocation_id="a" * 32,
        wrapper_pid=100,
        wrapper_start_ticks=10,
        worker_pid=101,
        worker_start_ticks=20,
        prepared_image_child=None,
    )
    boot_id, incident_id, cluster_uid, node_uid, attempt = [str(uuid4()) for _ in range(5)]
    original = dict(
        S1_head="1" * 64,
        S1_metadata_sha256="2" * 64,
        bootstrap_ready_sha256="3" * 64,
        native_attempt_id=attempt,
        original_holder=holder,
        boot_id=boot_id,
    )
    scope = dict(
        boot_id=boot_id, incident_id=incident_id, cluster_uid=cluster_uid, node_uid=node_uid
    )
    binding = dict(**scope, original=original)
    held = closure.OriginalSystemdHolder.model_validate(holder)
    ready = dict(
        originals=dict(
            actor=dict(boot_id=boot_id, pid=101, parent_pid=100, start_ticks=20, cgroup=held.cgroup)
        )
    )
    groups = ({"cgroup": "/parent"}, {"cgroup": "/parent/creator"})
    witness = dict(
        profile=closure.INTERRUPTION_PROFILE,
        dispatch=dict(
            **scope,
            **{k: v for k, v in original.items() if k not in {"boot_id", "original_holder"}},
            holder=holder,
            handle_inventory_sha256="4" * 64,
            host_cut=dict(
                parent_sha256=digest(groups[0]),
                creator_sha256=digest(groups[1]),
                parent_empty=True,
                creator_absent=True,
                daemon_log_absent=True,
                daemon_socket_absent=True,
            ),
        ),
        systemd_exit=closure.systemd_exit_document(held, boot_id),
    )
    assert closure.interrupted_exit(witness, binding, ready, groups) == digest(witness)
    for section, field, value in (
        ("dispatch", "incident_id", str(uuid4())),
        ("dispatch", "S1_head", "5" * 64),
        ("systemd_exit", "original_processes_exited", False),
    ):
        forged = copy.deepcopy(witness)
        forged[section][field] = value
        with pytest.raises(ValueError):
            closure.interrupted_exit(forged, binding, ready, groups)
    forged = copy.deepcopy(witness)
    forged["dispatch"]["host_cut"]["daemon_log_absent"] = False
    with pytest.raises(ValueError):
        closure.interrupted_exit(forged, binding, ready, groups)


def test_closed_stream_code_one_needs_matching_original_replies_and_pid1_exit():
    def wire(value):
        return canonical(value) + b"\n"

    unit = "gpu-platform-runtime@1-2-0.service"
    group = r"/system.slice/system-gpu\x2dplatform\x2druntime.slice/" + unit
    boot = str(uuid4())
    profile = "gpu-platform-retained-installer-stream/v1"
    ready = dict(originals=dict(actor=dict(boot_id=boot, cgroup=group, pid=101, parent_pid=100)))
    ready_raw = wire(ready)
    ready_sha = hashlib.sha256(ready_raw).hexdigest()
    launch = dict(
        boot_id=boot,
        wrapper_pid=100,
        automatic_retry=False,
        credentials_recorded=False,
        physical_authority=False,
    )
    stream = dict(
        profile=profile,
        original_wrapper_pid=100,
        original_child_pid=101,
        directory_pin=[1, 2, 0, 0o40700],
        automatic_retry=False,
        physical_return_or_settlement_authority=False,
    )
    terminal = dict(
        profile=profile,
        stream_intent_sha256=hashlib.sha256(wire(stream)).hexdigest(),
        reply_inventory_sha256=hashlib.sha256(wire([ready_sha])).hexdigest(),
        original_child_exit_code=1,
        replies=1,
        response_bytes=len(ready_raw),
        delivery_lost=False,
        input_uncertain=False,
        input_closed=True,
        physical_return_or_settlement_authority=False,
    )
    facts = dict(
        Id=unit,
        InvocationID="a" * 32,
        ActiveState="failed",
        ControlGroup="",
        MainPID="0",
        ExecMainPID="100",
        ExecMainCode="1",
        ExecMainStatus="1",
        ExecMainStartTimestampMonotonic="1000",
        ExecMainExitTimestampMonotonic="2000",
        Result="exit-code",
    )
    proof = dict(
        launch_base64=base64.b64encode(wire(launch)).decode(),
        stream_base64=base64.b64encode(wire(stream)).decode(),
        terminal_base64=base64.b64encode(wire(terminal)).decode(),
        reply_sha256=[ready_sha],
        reply_sizes=[len(ready_raw)],
        systemd=facts,
    )
    assert closure.stream_terminal(proof, ready, ready_sha) == digest(proof)
    for field, change in (
        ("ExecMainPID", "102"),
        ("ExecMainStatus", "0"),
        ("ActiveState", "active"),
    ):
        with pytest.raises(ValueError):
            closure.stream_terminal(
                dict(proof, systemd=dict(facts, **{field: change})), ready, ready_sha
            )
    for field, change in (
        ("input_uncertain", True),
        ("original_child_exit_code", 0),
        ("physical_return_or_settlement_authority", True),
    ):
        raw = base64.b64encode(wire(dict(terminal, **{field: change}))).decode()
        with pytest.raises(ValueError):
            closure.stream_terminal(dict(proof, terminal_base64=raw), ready, ready_sha)
    with pytest.raises(ValueError):
        closure.stream_terminal(dict(proof, reply_sha256=["f" * 64]), ready, ready_sha)


def test_root_drift_after_child_cannot_qualify_and_resume_never_repeats_GPU(producer, monkeypatch):
    f = producer
    child = native.run_child
    leaf = f.case.original.test_root / "TEST-concurrent-state"

    def changed(fd, binding):
        result = child(fd, binding)
        leaf.touch()
        return result

    with monkeypatch.context() as p:
        p.setattr(native, "run_child", changed)
        with pytest.raises(ValueError):
            execute(f, True)
    assert state(f)["sequence"] == 3 and len(f.calls) == 1
    with pytest.raises(ValueError):
        execute(f)
    leaf.unlink()  # Own local TEST leaf, never a host runtime cleanup.
    assert len(execute(f)["records"]) == 4 and len(f.calls) == 1


@pytest.mark.parametrize("when", ["before-commit", "lost-reply"])
def test_qualification_append_restart_is_metadata_only_not_another_probe(
    producer, monkeypatch, when
):
    f = producer
    append = SignedDispatchJournal.append

    def fail(self, kind, *a, **kw):
        if kind == "PreNativeNonAcquisitionQualified" and when == "before-commit":
            raise RuntimeError("TEST interrupted")
        answer = append(self, kind, *a, **kw)
        if kind == "PreNativeNonAcquisitionQualified":
            raise RuntimeError("TEST reply lost")
        return answer

    with monkeypatch.context() as p:
        p.setattr(SignedDispatchJournal, "append", fail)
        with pytest.raises(RuntimeError):
            execute(f, True)
    assert state(f)["sequence"] == (3 if when == "before-commit" else 4)
    assert len(execute(f)["records"]) == 4 and len(f.calls) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "extra-table",
        "view",
        "bad-SQLite",
        "oversize",
        "duplicate-json",
        "wrong-profile",
        "wrong-root-owner",
        "root-replacement",
        "template-member",
        "startup-execution",
        "changed-header",
    ],
)
def test_complete_byte_parser_rejects_invalid_or_inapplicable_originals(producer, fault):
    f = producer
    witness = native.observe(f.case.journal, f.binding, f.case.original.ready)
    proof = native.qualify(
        f.case.journal, f.binding, f.case.original.ready, f.case.original.terminal, witness
    )
    binding = copy.deepcopy(f.binding)
    if fault in {"wrong-profile", "wrong-root-owner", "root-replacement"}:
        if fault == "wrong-profile":
            proof["profile"] = "fixture/v1"
        else:
            proof["native_root"]["pin"]["owner" if fault == "wrong-root-owner" else "inode"] += 1
    elif fault in {"template-member", "startup-execution", "duplicate-json"}:
        ready = json.loads(base64.b64decode(proof["ready_base64"]))
        if fault == "template-member":
            ready["originals"]["prepared_template"]["execution"]["member_selector"] = {
                "TEST": "bound"
            }
        elif fault == "startup-execution":
            ready["originals"]["startup"]["execution"] = {"TEST": "started"}
        raw = canonical(ready) if fault != "duplicate-json" else b'{"event":1,"event":2}'
        proof["ready_base64"] = base64.b64encode(raw).decode()
        binding["original"]["bootstrap_ready_sha256"] = hashlib.sha256(raw).hexdigest()
    else:
        import sqlite3

        raw = base64.b64decode(proof["S1_base64"])
        if fault in {"bad-SQLite", "oversize"}:
            raw = b"{}" if fault == "bad-SQLite" else b"X" * 65537
        else:
            with sqlite3.connect(":memory:") as db:
                db.deserialize(raw)
                if fault == "extra-table":
                    db.execute("CREATE TABLE extra(x)")
                elif fault == "view":
                    db.execute("CREATE VIEW not_a_table AS SELECT 1")
                else:
                    header = json.loads(db.execute("SELECT body FROM scope").fetchone()[0])
                    header["node_uid"] = str(uuid4())
                    db.execute("DROP TRIGGER scope_update")  # Forged isolated TEST copy only.
                    db.execute("UPDATE scope SET body=?", (canonical(header).decode(),))
                db.commit()
                raw = db.serialize()
        proof["S1_base64"] = base64.b64encode(raw).decode()
        binding["original"].update(
            S1_metadata_sha256=hashlib.sha256(raw).hexdigest(), S1_metadata_bytes=len(raw)
        )
    with pytest.raises((ValueError, KeyError)):
        closure.validate(proof, binding, witness)
