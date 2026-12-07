"""Local CPU pipes with synthetic S1 replies and real ephemeral certificates."""

import hashlib
import json
import os
import stat
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.workload_bindings import ObjectRef
from test_author_original_native_template import authoring as authoring
from test_author_original_native_template import root_pins
from test_prepare_original_native_inputs import now
from test_prepare_original_native_inputs import preparation as preparation
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_operating_member_path import planned as planned
from test_runtime_operator_native_pair_owner import rows as pair_rows

from scripts import author_original_native_template as author
from scripts import runtime_operator_native_session as module
from scripts import runtime_ssh_installer_transport as ssh
from scripts.runtime_operator_execution_current import ExecutionCurrent
from scripts.runtime_original_installer_startup import OriginalInstallerStartup
from scripts.runtime_sudo_authentication import markers

PEER = """
import hashlib,json,os,sys,time
def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
os.write(2,bytes.fromhex(sys.argv[1]))
assert sys.stdin.buffer.readline()==b'TEST-password\\n'
os.write(1,bytes.fromhex(sys.argv[2]))
if not sys.stdin.buffer.readline():sys.exit(0)
v=json.loads(sys.stdin.buffer.readline())
assert v['native_token']=='TEST-native'
assert v['operating_tls']['hostname']=='original-operating-'+v['target']['node']+'.local'
t=v['target']
j=dict(directory='/TEST/private/'+v['attempt_id'],attempt_id=v['attempt_id'],host_bootstrap=dict(target=t))
def peer(pid):
    return dict(pid=pid,parent_pid=1 if pid!=1 else 0,start_ticks=pid,boot_id=t['boot_id'],
        uid=0,gid=0,executable_sha256='a'*64,cgroup='/',namespaces=[[1,2],[3,4],[5,6]])
r=dict(actor=peer(120),init=peer(1),kubelet=peer(121),primary=peer(122),startup=dict(journal=j),
    original_route_prepared_before_reserve=True,original_child_images_prepared_before_reserve=True,
    prepared_images={role:dict(reference=image['reference'],architecture=v['application_image']['architecture'],
        manifest_sha256=image['reference'].rsplit(':',1)[1],config_sha256='b'*64,tree_sha256='c'*64)
        for role,image in [('application',v['application_image']),('sandbox',v['source_inputs']['pause'])]},
    native_kubernetes={k:v['template']['execution']['kubernetes'][k] for k in ('cluster_uid','namespace','namespace_uid')},
    executor_subject=v['executor_subject'],prepared_template=v['template'],prepared_template_sha256=digest(v['template']),
    bootstrap_journal=dict(contract='runtime-first-pre-admission-s1-journal/v1',directory=j['directory'],
        directory_pin=dict(device=1,inode=2,owner=0,mode=16832),
        header_sha256=digest(dict(attempt_id=j['attempt_id'],manifest_digest=digest(j['host_bootstrap']),
            host_bootstrap=j['host_bootstrap'],**{k:t[k] for k in ('cluster_uid','node_uid','boot_id')})),
        event_head='a'*64,runtime_attempted=False,allocation_fence_release_accounting_authority=False))
if 'node_preparation' in v:
    r['node_preparation']=v['node_preparation']
ready = json.dumps(dict(event='NativeExecutionBootstrapRetained',originals=r,originals_sha256=digest(r),
    same_private_FDs=True,originals_alive=True,prepared_before_reserve=True,
    bootstrap_journal_prepared=True,no_runtime_attempt=True,physical_or_settlement_authority=False))
print(ready,flush=True)
for line in sys.stdin.buffer:
    assert json.loads(line) == {"operation":"read-s1"}
    print(ready,flush=True)
"""


@pytest.fixture
def rows(tmp_path):
    selected = pair_rows.__wrapped__(tmp_path)
    for row in selected:
        row["plan"]["prefix"] = "/var/lib/gpu-platform/runtime-pilot-" + "a" * 32
    return selected


@pytest.fixture
def run(authoring, tmp_path, monkeypatch):
    from scripts.runtime_first_bootstrap_journal import PROFILE

    # The child is a synthetic Python peer. Model the owner of its TEST
    # transport binary even when the test runner remaps the system UID.
    class FixturePath(type(tmp_path)):
        def lstat(self):
            info = super().lstat()
            if str(self) == "/usr/bin/ssh":
                fields = list(info)
                fields[stat.ST_UID] = 0
                return os.stat_result(fields)
            return info

    monkeypatch.setattr(ssh, "Path", FixturePath)
    for row in authoring["rows"]:
        FixturePath(row["plan"]["known_hosts_file"]).chmod(0o600)
    root_pins(authoring)
    boot_ca, native_ca = b"TEST-bootstrap-ca", b"TEST-native-ca"
    for node in authoring["nodes"].values():
        node["target"]["ca_sha256"] = hashlib.sha256(boot_ca).hexdigest()
        node["native"]["ca_sha256"] = hashlib.sha256(native_ca).hexdigest()
    started = now(authoring)
    prepared = author.author_pair(authoring, observed_at=started, remote_root=True)
    processes, issued, validity = [], [], [True]
    response = [
        module.BootstrapCredentials(
            boot_ca,
            "TEST-bootstrap",
            "TEST-operator",
            native_ca,
            "TEST-native",
            started + timedelta(minutes=5),
        )
    ]
    popen = subprocess.Popen

    def launch(_argv, **kwargs):
        transport = list(session._pair.transports.values())[-1]
        prompt, ready = markers(transport.sudo_token)
        code = PEER.replace("runtime-first-pre-admission-s1-journal/v1", PROFILE)
        child = popen([sys.executable, "-I", "-B", "-c", code, prompt.hex(), ready.hex()], **kwargs)
        processes.append(child)
        return child

    def issue(placement, executor):
        issued.append((placement.profile_id, executor.uid))
        return response[0]

    monkeypatch.setattr(ssh, "_spawn", launch)
    session = module.OriginalNativeOperatorSession(
        prepared,
        tmp_path / "session",
        management=SimpleNamespace(native_current=lambda row: True),
        check_execution=lambda placement, executor: validity[0],
        issue_credentials=issue,
        fresh_identity=lambda row: None,
        observer=SimpleNamespace(
            preflight=lambda: None,
            prepare=lambda: None,
            ready=lambda: False,
            advance_once=lambda uid: None,
        ),
        password_reader=lambda _: "TEST-password",
        clock=lambda: started,
    )
    yield SimpleNamespace(
        session=session,
        declaration=prepared,
        processes=processes,
        issued=issued,
        validity=validity,
        response=response,
    )
    for child in processes:
        child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()
        child.stderr.close()


def auth(run):
    for _ in range(2):
        assert "authenticated_node" in run.session.terminal_step("authenticate")


def test_operator_real_pipes_issue_after_two_auth_and_retain_same_driver(run, tmp_path):
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert not run.issued
    auth(run)
    assert len(run.processes) == 2 and not run.issued
    assert run.session.terminal_step("bootstrap") == {"bootstrap_packets_sent": 2}
    with pytest.raises(ValueError):
        run.session.driver_for_admission()
    result = run.session.terminal_step("observe-s1")
    assert len(result["ready"]) == 2 and all(
        not result[k] for k in ("pending", "unsent", "uncertain")
    )
    driver = run.session.driver_for_admission()
    reports = run.session.original_s1_reports()
    for uid, startup in driver.startups.items():
        path = driver.directory / ("s1-" + uid + ".json")
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.read_bytes() == startup.s1_wire
        assert startup.s1_wire == (json.dumps(startup.ready) + "\n").encode()
        assert json.loads(startup.s1_wire) == reports[uid]
        assert b"TEST-native" not in startup.s1_wire
    assert [startup.port.child for startup in driver.startups.values()] == run.processes
    assert not driver.admission_attempted
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert len(run.issued) == 1
    for path in (tmp_path / "session").rglob("*.json"):
        assert b"TEST-native" not in path.read_bytes()


@pytest.mark.parametrize("fault", ["revoked", "wrong-ca", "expired"])
def test_failed_current_or_credentials_cannot_send_or_reissue(run, fault):
    from dataclasses import replace

    auth(run)
    if fault == "revoked":
        run.validity[0] = False
    elif fault == "wrong-ca":
        run.response[0] = replace(run.response[0], native_ca=b"wrong")
    else:
        run.response[0] = replace(
            run.response[0], expires_at=run.response[0].expires_at - timedelta(minutes=6)
        )
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    run.validity[0] = True
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert len(run.issued) == (0 if fault == "revoked" else 1)
    assert all(not v.write_attempted for v in run.session._pair.startups.values())


def test_partial_send_retains_first_pipe_and_reports_uncertain_second(run, monkeypatch):
    auth(run)
    first, second = run.session._pair.startups.values()
    original_send = OriginalInstallerStartup.send

    def fail_second(startup, raw):
        if startup is second:
            startup.write_attempted = True
            raise TimeoutError("TEST second send")
        original_send(startup, raw)

    monkeypatch.setattr(OriginalInstallerStartup, "send", fail_second)
    with pytest.raises(ValueError, match="RejectedOrUncertain"):
        run.session.bootstrap_once()
    assert run.session.observe_s1_once() == dict(
        ready=[first.expected["node_uid"]],
        pending=[],
        unsent=[],
        uncertain=[second.expected["node_uid"]],
    )
    with pytest.raises(ValueError):
        run.session.driver_for_admission()
    directory = run.session._driver.directory
    assert [p.read_bytes() for p in directory.glob("s1-*.json")] == [first.s1_wire]
    with pytest.raises(ValueError):
        run.session.bootstrap_once()
    assert len(run.issued) == 1 and first.port.child is run.processes[0]


@pytest.mark.parametrize("remove", [False, True])
def test_changed_original_on_volume_cannot_be_published(run, remove):
    auth(run)
    run.session.bootstrap_once()
    assert len(run.session.observe_s1_once()["ready"]) == 2
    directory = run.session._driver.directory
    path = next(directory.glob("s1-*.json"))
    if remove:
        path.unlink()
    else:
        path.write_bytes(b"{}\n")
    with pytest.raises((ValueError, FileNotFoundError)):
        run.session.original_s1_reports()
    with pytest.raises((ValueError, FileNotFoundError)):
        run.session.driver_for_admission()
    assert not path.exists() if remove else path.read_bytes() == b"{}\n"
    assert not run.session._driver.admission_attempted


def test_retry_s1_directory_sync_preserves_the_original_file(run, monkeypatch):
    auth(run)
    run.session.bootstrap_once()
    sync = os.fsync

    def interrupt_directory_sync(fd):
        if run.session._s1_inodes and stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("directory sync interrupted")
        sync(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", interrupt_directory_sync)
        with pytest.raises(OSError, match="directory sync"):
            run.session.observe_s1_once()
    (path,) = run.session._driver.directory.glob("s1-*.json")
    original = path.stat()
    assert len(run.session.observe_s1_once()["ready"]) == 2
    assert os.path.samestat(original, path.stat())
    replacement = path.with_suffix(".copy")
    replacement.write_bytes(path.read_bytes())
    replacement.chmod(0o600)
    replacement.replace(path)
    with pytest.raises(ValueError, match="ExactArtifactFileChanged"):
        run.session.original_s1_reports()
    assert len(run.issued) == 1 and len(run.processes) == 2


@pytest.mark.parametrize(
    "fault",
    [None, "absent", "expired-policy", "reserved", "generation", "scope-pin", "replaced-executor"],
)
def test_execution_current_checks_pinned_central_and_kubernetes_identity(authoring, fault):
    node = next(iter(authoring["nodes"].values()))
    start = datetime.now(UTC)
    node["placement"]["runtime"].update(
        issued_at=(start - timedelta(minutes=1)).isoformat(),
        expires_at=(start + timedelta(minutes=10)).isoformat(),
    )
    profile = ServingPlacementProfile.model_validate(node["placement"])
    executor = ObjectRef.model_validate(node["executor_service_account"])
    rt = profile.runtime
    draft = dict(
        id=str(profile.deployment_id),
        state="Draft",
        revision=profile.revision - 1,
        reservation_created=False,
        plan=dict(revision_sha256=rt.revision_sha256),
    )
    scope = dict(
        scope_id=str(rt.scope_id),
        cluster_uid=str(rt.cluster_uid),
        state="Ready",
        executor_service_account=executor.name,
        expires_at=rt.expires_at.isoformat(),
        objects=[
            dict(kind=kind, name=ref.name, state="Ready", observed_uid=str(ref.uid))
            for kind, ref in (("Namespace", rt.namespace), ("ServiceAccount", executor))
        ],
    )
    policy = dict(policy_sha256=rt.policy_sha256, policy=dict(expires_at=rt.expires_at.isoformat()))
    approval = dict(state="Approved", generation=2, profile=profile.model_dump(mode="json"))
    ns = "/api/v1/namespaces/" + rt.namespace.name
    account = ns + "/serviceaccounts/" + executor.name
    objects = {
        ns: dict(kind="Namespace", metadata=rt.namespace.model_dump(mode="json")),
        account: dict(
            kind="ServiceAccount",
            metadata=executor.model_dump(mode="json") | dict(namespace=rt.namespace.name),
        ),
    }
    if fault == "absent":
        scope["state"] = "Absent"
    elif fault == "expired-policy":
        policy["policy"]["expires_at"] = start.isoformat()
    elif fault == "reserved":
        draft["reservation_created"] = True
    elif fault == "generation":
        approval["generation"] = 3
    elif fault == "scope-pin":
        scope["objects"][1]["observed_uid"] = str(rt.namespace.uid)
    elif fault == "replaced-executor":
        objects[account]["metadata"]["uid"] = str(rt.namespace.uid)
    guard = ExecutionCurrent(
        SimpleNamespace(serving_deployment=lambda _: draft),
        SimpleNamespace(serving_scope=lambda *_: scope, user_workload_policy=lambda *_: policy),
        SimpleNamespace(user_serving_placement=lambda *_: approval),
        objects.__getitem__,
        generation=2,
    )
    if fault is None:
        assert guard(profile, executor) is True
    else:
        with pytest.raises(ValueError, match="NotCurrent"):
            guard(profile, executor)


@pytest.mark.parametrize(
    "change",
    [
        "attempt",
        "boot",
        "deployment",
        "scope_id",
        "namespace_uid",
        "cluster_uid",
        "expired",
        "replacement",
        "different-measurement",
        "unmeasured",
        "pending",
        None,
    ],
)
def test_native_start_is_bound_to_the_two_original_node_requests(
    run, change, tmp_path, monkeypatch
):
    session = run.session
    now = session._clock()
    starts = {}
    for row in json.loads(session._rows):
        expected = row["expected"]
        uid = expected["node_uid"]
        inputs = json.loads(session._inputs)[row["name"]]
        measurements = {
            role: dict(
                reference=image["reference"],
                architecture=inputs["application_image"]["architecture"],
                manifest_sha256=image["reference"].rsplit(":", 1)[1],
                config_sha256="b" * 64,
                tree_sha256="c" * 64,
            )
            for role, image in (
                ("application", inputs["application_image"]),
                ("sandbox", inputs["source_inputs"]["pause"]),
            )
        }
        starts[uid] = {
            "action": "StartOriginalSession",
            "request_uid": "request",
            "review_uid": "review",
            "node_uid": uid,
            "boot_id": expected["boot_id"],
            "attempt_id": row["plan"]["attempt_id"],
            "deployment_id": str(session._placement.deployment_id),
            "scope_id": str(session._placement.runtime.scope_id),
            "namespace_uid": str(session._placement.runtime.namespace.uid),
            "cluster_uid": str(session._placement.runtime.cluster_uid),
            "sender_pod_uid": "pod-" + uid,
            "prepared_images_sha256": module.digest(measurements),
            "valid_until": (now + timedelta(seconds=60)).isoformat(),
        }
    # Generate original-format test frames independently of the node-owned reader.
    auth(run)
    session.bootstrap_once()
    session.observe_s1_once()
    reports = session.original_s1_reports()
    wires = {}
    for uid, report in reports.items():
        report["originals"]["node_preparation"] = {
            "request_sha256": module.digest(starts[uid]),
            "images_sha256": module.digest(report["originals"]["prepared_images"]),
        }
        report["originals_sha256"] = module.digest(report["originals"])
        wires[uid] = json.dumps(report).encode() + b"\n"

    declaration = json.loads(json.dumps(run.declaration))
    starter = "system:serviceaccount:test:node-starter"
    relays = {}
    for row in declaration["rows"]:
        node = row["name"]
        row["plan"] = {
            k: row["plan"][k]
            for k in ("host", "attempt_id", "boot_id", "prefix", "manifest_sha256")
        }
        row["expected"]["executor_subject"] = json.loads(session._inputs)[node]["executor_subject"]
        declaration["nodes"][node]["expected_subject"] = starter
        relays[node] = {"port": 8443, "hostname": node + ".test", "server_sha256": "c" * 64}
        for key in ("ca", "certificate", "key"):
            path = tmp_path / (node + "-" + key)
            path.write_bytes(b"TEST")
            path.chmod(0o600)
            relays[node][key] = str(path)

    def forbidden(*args, **kwargs):
        pytest.fail("a node-owned observation must not issue credentials or launch a session")

    reads = []
    waiting = change == "pending"

    def read(plan, relay, policy):
        assert module.relay.command(plan, relay) == policy
        (uid,) = [uid for uid, start in starts.items() if start["attempt_id"] == plan["attempt_id"]]
        reads.append(uid)
        if waiting and len(reads) == 2:
            raise module.relay.OriginalHostS1Pending("test pending")
        return wires[uid]

    monkeypatch.setattr(module.relay, "read_s1", read)
    reader = module.OriginalNativeOperatorSession(
        declaration,
        tmp_path / "reader",
        management=SimpleNamespace(native_current=lambda _: True),
        check_execution=lambda *_: True,
        issue_credentials=forbidden,
        fresh_identity=forbidden,
        observer=session._pair.observer,
        password_reader=forbidden,
        clock=lambda: now,
        starter_subject=starter,
        host_relays=relays,
        read_node_starts=lambda: starts,
    )
    if change is None:
        reader._prepared_hosts = {uid: object() for uid in wires}
        with pytest.raises(ValueError, match="OriginalNativeOperatorSessionRejected"):
            reader.observe_s1_once()
        assert not reader._s1_observed
        reader._prepared_hosts.clear()
        reads.clear()
    first = next(iter(starts.values()))
    for action in ("authenticate", "bootstrap"):
        with pytest.raises(ValueError):
            reader.terminal_step(action)
    fields = {"attempt": "attempt_id", "boot": "boot_id", "deployment": "deployment_id"}
    fields.update({key: key for key in ("scope_id", "namespace_uid", "cluster_uid")})
    if change in fields:
        first[fields[change]] = "different"
    elif change == "expired":
        first["valid_until"] = now.isoformat()
    elif change == "different-measurement":
        first["prepared_images_sha256"] = "0" * 64
    elif change == "unmeasured":
        del first["prepared_images_sha256"]
    if change and change not in {"replacement", "pending"}:
        with pytest.raises(ValueError):
            reader.observe_s1_once()
        assert not reader._s1_observed
        return
    if change == "pending":
        result = reader.observe_s1_once()
        assert len(result["ready"]) == len(result["pending"]) == 1
        assert set(result["ready"] + result["pending"]) == set(wires)
        with pytest.raises(ValueError):
            reader.original_s1_frames()
        reads.clear()
        waiting = False
    assert set(reader.observe_s1_once()["ready"]) == set(wires)
    assert reader.original_s1_frames() == wires
    assert len(reads) == 4
    assert not reader.bootstrap_may_have_sent
    with pytest.raises(ValueError):
        reader.driver_for_admission()
    if change == "replacement":
        first["sender_pod_uid"] = "replacement"
    else:
        # Same decoded report, different original bytes.
        wires[first["node_uid"]] = b" " + wires[first["node_uid"]]
    with pytest.raises(ValueError):
        reader.original_s1_frames()


@pytest.mark.parametrize("lost", [False, True])
def test_reviewed_close_retains_each_original_and_never_resends(run, lost):
    session = run.session
    session._read_node_starts = lambda: {}
    calls = []
    uids = [row["expected"]["node_uid"] for row in json.loads(session._rows)]

    def host(uid):
        def close():
            calls.append(uid)
            if lost and uid == uids[-1]:
                raise TimeoutError
            return dict(event="RuntimeHostRelayTerminal", exit_code=0, terminal_sha256="a" * 64)

        return SimpleNamespace(close=close, resources=SimpleNamespace(close=lambda: None))

    session._prepared_hosts = {uid: host(uid) for uid in uids}
    assert session.bootstrap_may_have_sent
    with pytest.raises(ValueError):
        session.terminal_step("observe-closed")
    if lost:
        with pytest.raises(TimeoutError):
            session.terminal_step("close")
        for action in ("close", "observe-closed"):
            with pytest.raises(ValueError):
                session.terminal_step(action)
        assert (session._pair.directory / ("preparation-terminal-" + uids[0] + ".json")).is_file()
    else:
        assert session.terminal_step("close") == session.terminal_step("close")
        observed = session.terminal_step("observe-closed")
        assert observed.keys() == set(uids)
        assert all(
            row["terminal_exit_code"] == 0 and row["GPU_return_or_settlement"] is False
            for row in observed.values()
        )
        (session._pair.directory / ("preparation-terminal-" + uids[0] + ".json")).write_bytes(b"{}")
        with pytest.raises(ValueError):
            session.terminal_step("observe-closed")
    assert sorted(calls) == sorted(uids)


@pytest.mark.parametrize(
    "fault", [None, "replaced-owner", "sealed-result", "lost-after-api", "changed-wire"]
)
def test_admission_handoff_keeps_both_live_streams(run, fault):
    session = run.session
    session._read_node_starts = lambda: {}
    session._authorized_node_starts = lambda: {}
    session._execution_current = lambda: None
    session._s1_observed = True
    uids = [row["expected"]["node_uid"] for row in json.loads(session._rows)]
    wires = {uid: json.dumps({"node": uid}).encode() for uid in uids}
    for uid in uids:
        session._keep_wire(session._pair.directory, uid, wires[uid], True)
        session._prepared_hosts[uid] = SimpleNamespace(read_owner_s1=lambda uid=uid: wires[uid])
    session.original_s1_reports = lambda: {uid: json.loads(wires[uid]) for uid in uids}
    receipt = dict(request_uid="pinned", result_sha256="a" * 64)

    def verify():
        return {"state": "OriginalPairPublished", **receipt}

    accepted = session.handoff_prepared_pair(receipt, verify)
    assert accepted["state"] == "OriginalPairRetained" and accepted["nodes"] == sorted(uids)
    if fault == "replaced-owner":
        session._prepared_hosts[uids[0]] = SimpleNamespace(read_owner_s1=lambda: wires[uids[0]])
    elif fault == "changed-wire":
        wires[uids[0]] += b" "
    elif fault == "lost-after-api":

        def verify():
            session._prepared_hosts[uids[1]] = None
            return {"state": "OriginalPairPublished", **receipt}
    elif fault == "sealed-result":

        def verify():
            return {**receipt, "result_sha256": "f" * 64}

    if fault:
        with pytest.raises(ValueError):
            session.handoff_prepared_pair(receipt, verify)
    else:
        assert session.handoff_prepared_pair(receipt, verify) == accepted
        with pytest.raises(module.NodeSessionExecutionUnavailable):
            session.driver_for_admission()
