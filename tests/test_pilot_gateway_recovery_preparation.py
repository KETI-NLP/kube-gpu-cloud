"""Local journal + synthetic live transport; not cluster or quiescence authority."""

import base64
import copy
import hashlib
import json
import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_evidence import canonical, digest
from test_pilot_database_restart import admitted as admitted
from test_pilot_gateway_bundle import GraphRemote, install_fixture
from test_pilot_gateway_bundle import prepared as prepared
from test_pilot_gateway_bundle import value as bundle_value
from test_pilot_gateway_scope_handoff import case as case

from scripts import install_release_pilot_bundle as install
from scripts import pilot_gateway_recovery as core
from scripts import prepare_pilot_gateway_recovery as preparation
from scripts import release_pilot_serving_gateway as gateway


def put(path, value):
    raw = canonical(value)
    path.write_bytes(raw)
    path.chmod(0o600)
    return hashlib.sha256(raw).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def successor_case(case):
    # Both original fixtures create their own journal named history. Keep the
    # independently rendered scope case and recovery graph in separate roots.
    original = case.prepared.tmp
    separate = original / "successor-recovery-inputs"
    separate.mkdir(mode=0o700)
    case.prepared.tmp = separate
    try:
        yield case
    finally:
        case.prepared.tmp = original


@pytest.fixture
def successor(successor_case, live, monkeypatch):
    from contextlib import contextmanager

    from scripts import pilot_gateway_scope_destinations as destinations

    case = successor_case
    assert case.parent == live.parent
    directory = case.prepared.tmp / "engine-destinations"
    directory.mkdir(mode=0o700)
    descriptor = dict(
        contract=destinations.CONTRACT,
        bundle=str(live.args.bundle),
        bundle_sha256=live.args.bundle_sha256,
        history=str(live.args.history),
        history_sha256=live.args.history_sha256,
        target=live.args.target,
        target_sha256=live.args.target_sha256,
        subject=live.args.expected_subject,
        handoff=case.value,
        objects_sha256=[digest(o) for o in destinations.selected(case.parent, case.value)],
    )
    descriptor["sha256"] = digest(descriptor)
    put(directory / destinations.PLAN, descriptor)
    monkeypatch.setattr(
        destinations, "_target", lambda _: dict(cluster_uid=case.parent["plan"]["cluster_uid"])
    )
    history = install.Installer(
        directory,
        dict(
            contract=destinations.CONTRACT,
            plan_sha256=descriptor["sha256"],
            namespace=case.parent["plan"]["namespace"],
        ),
    )
    for obj in destinations.selected(case.parent, case.value):
        history.create(obj, live.graph)
    history.close()
    old = case.parent["plan"]["execution_namespace"]["name"]
    for key in list(live.graph.objects):
        if key[1] == old or key == ("Namespace", "", old):
            live.graph.objects.pop(key)
    pin = case.value["execution_namespace"]
    live.graph.objects[("Namespace", "", pin["name"])] = dict(
        metadata=dict(name=pin["name"], uid=pin["uid"])
    )
    state = dict(guards=0, allowed=True)

    def guard(_):
        state["guards"] += 1
        preparation.check(state["allowed"], "TESTCurrentScopeRevoked")

    @contextmanager
    def current(*_):
        guard([])
        yield case.parent, SimpleNamespace(current_handoff=case.value, guard=guard)

    monkeypatch.setattr(destinations, "live", current)
    live.args.destinations_directory = directory
    live.args.destinations_history_sha256 = sha(directory / "install-history.sqlite")
    live.args.database_url_file = "TEST role path never a SQL writer"
    return SimpleNamespace(live=live, case=case, state=state, descriptor=descriptor)


def test_successor_recovery_preparation_uses_three_new_CREATE_proofs_and_never_old_namespace(
    successor,
):
    live = successor.live
    proof = preparation.prepare(live.args, remote_class=live.remote)
    value = core.validate(gateway.read(live.args.directory / "recovery-plan.json"))
    assert (
        value["current_plan"]["execution_namespace"] == successor.case.value["execution_namespace"]
    )
    assert (
        value["scope_handoff"] == successor.case.value
        and proof["current_scope_owner_and_approval_verified"]
    )
    assert proof["resource_writes"] == 0 and not proof["runtime_or_DB_quiescence"]
    assert successor.state["guards"] >= 4


@pytest.mark.parametrize("fault", ["missing-argument", "history-bytes", "UID", "current-approval"])
def test_successor_preparation_refuses_incomplete_or_stale_destination_authority(successor, fault):
    live = successor.live
    if fault == "missing-argument":
        live.args.database_url_file = None
    elif fault == "history-bytes":
        with (live.args.destinations_directory / "install-history.sqlite").open("ab") as stream:
            stream.write(b"changed")
    elif fault == "UID":
        from scripts import pilot_gateway_scope_destinations as destinations

        obj = destinations.selected(successor.case.parent, successor.case.value)[0]
        live.graph.objects[tuple(install.object_key(obj))]["metadata"]["uid"] = str(uuid4())
    else:
        successor.state["allowed"] = False
    with pytest.raises(ValueError):
        preparation.prepare(live.args, remote_class=live.remote)
    assert not (live.args.directory / "recovery-plan.json").exists()


@pytest.fixture
def live(prepared, monkeypatch, admitted):
    parent = bundle_value(prepared)
    parent.update(
        api_tls={k: base64.b64encode(v).decode() for k, v in prepared.api_tls.items()},
        engine_tls={k: base64.b64encode(v).decode() for k, v in prepared.engine_tls.items()},
        startup_source=prepared.source,
    )
    bundle = prepared.tmp / "bundle"
    bundle.mkdir(mode=0o700)
    bundle_sha = put(bundle / "bundle.json", parent)
    target = {"cluster_uid": parent["plan"]["cluster_uid"]}
    monkeypatch.setattr(preparation, "_target", lambda _: target)
    installer, graph = install_fixture(prepared)
    # Replace the TEST header with an independently created official header,
    # retaining this graph's CREATE identities and original event chain.
    installer.close()
    history_dir = prepared.tmp / "official-history"
    history_dir.mkdir(mode=0o700)
    gh = install.Installer(
        history_dir,
        dict(
            contract=gateway.CONTRACT,
            bundle_sha256=bundle_sha,
            target_sha256=digest(target),
            expected_subject="TEST-user",
            namespace=parent["plan"]["namespace"],
        ),
    )
    source = preparation.History(
        prepared.tmp / "history", sha(prepared.tmp / "history/install-history.sqlite")
    )
    for event in source.events[1:]:
        gh.record(event)
    old_session = source.session
    for obj in graph.objects.values():
        obj["metadata"]["annotations"]["gpu-platform.dev/fresh-install-session"] = gh.session
    assert old_session != gh.session
    gh.close()

    ph_dir = prepared.tmp / "product-history"
    ph_dir.mkdir(mode=0o700)
    product_sha = "d" * 64
    ph = install.Installer(
        ph_dir,
        dict(
            contract="gpu-platform-create-only-pilot-install/v1",
            bundle_sha256=product_sha,
            target_sha256=digest(target),
            namespace=parent["plan"]["product_namespace"]["name"],
            expected_subject="TEST-user",
        ),
    )
    documents = {"10-database": [], "15-identity": []}
    product = GraphRemote()
    peer_pods, replicas = {}, {r["metadata"]["name"]: r for r in graph.sets}
    for peer, kind, phase in (
        ("database", "StatefulSet", "10-database"),
        ("identity", "Deployment", "15-identity"),
    ):
        desired = dict(
            apiVersion="apps/v1",
            kind=kind,
            metadata=dict(name=peer, namespace=parent["plan"]["product_namespace"]["name"]),
            spec=dict(template=dict(spec=dict(containers=[dict(name=peer, image="TEST-image")]))),
        )
        if peer == "database":
            desired["spec"]["template"]["spec"] = copy.deepcopy(admitted[0])
            pvc = dict(
                apiVersion="v1",
                kind="PersistentVolumeClaim",
                metadata=dict(name="data", namespace=parent["plan"]["product_namespace"]["name"]),
                spec=dict(accessModes=["ReadWriteOnce"]),
            )
            documents[phase].append(pvc)
            live_pvc = ph.create(pvc, product)
            product.objects[tuple(install.object_key(pvc))].update(status=dict(phase="Bound"))
            product.objects[tuple(install.object_key(pvc))]["spec"]["volumeName"] = (
                "pvc-" + live_pvc["metadata"]["uid"]
            )
        documents[phase].append(desired)
        owner = ph.create(desired, product)
        pod = dict(
            metadata=dict(
                name=peer + "-replacement",
                uid=str(uuid4()),
                namespace=owner["metadata"]["namespace"],
                labels=parent["plan"][peer + "_selector"],
            ),
            spec=copy.deepcopy(desired["spec"]["template"]["spec"]),
            status=dict(
                phase="Running",
                podIP="10.42.1." + ("21" if peer == "database" else "31"),
                conditions=[dict(type="Ready", status="True")],
            ),
        )
        if peer == "database":
            pod["spec"] = copy.deepcopy(admitted[1])
        if kind == "Deployment":
            rs = dict(
                metadata=dict(
                    name="identity-set",
                    uid=str(uuid4()),
                    ownerReferences=[
                        dict(
                            controller=True,
                            kind=kind,
                            name=owner["metadata"]["name"],
                            uid=owner["metadata"]["uid"],
                        )
                    ],
                )
            )
            replicas[rs["metadata"]["name"]] = rs
            pod["metadata"]["ownerReferences"] = [
                dict(
                    controller=True,
                    kind="ReplicaSet",
                    name=rs["metadata"]["name"],
                    uid=rs["metadata"]["uid"],
                )
            ]
        else:
            pod["metadata"]["ownerReferences"] = [
                dict(
                    controller=True,
                    kind=kind,
                    name=owner["metadata"]["name"],
                    uid=owner["metadata"]["uid"],
                )
            ]
        peer_pods[peer] = pod
    ph.close()
    graph.objects.update(product.objects)
    for pin in (parent["plan"]["product_namespace"], parent["plan"]["execution_namespace"]):
        graph.objects[("Namespace", "", pin["name"])] = dict(
            metadata=dict(name=pin["name"], uid=pin["uid"])
        )
    node = dict(
        metadata=dict(name=parent["plan"]["node"]["name"], uid=parent["plan"]["node"]["uid"]),
        status=dict(
            nodeInfo=dict(bootID=str(uuid4())), conditions=[dict(type="Ready", status="True")]
        ),
    )
    graph.objects[("Node", "", node["metadata"]["name"])] = node
    monkeypatch.setattr(preparation.install.Kubernetes, "guard", lambda *_: None)
    monkeypatch.setattr(
        preparation.install,
        "load_retained_bundle",
        lambda *_: (
            dict(
                namespace=parent["plan"]["product_namespace"]["name"],
                cluster_uid=target["cluster_uid"],
            ),
            documents,
        ),
    )
    directory = prepared.tmp / "recovery-prepared"
    directory.mkdir(mode=0o700)
    kube = prepared.tmp / "kubeconfig"
    put(kube, {"TEST-only": True})
    args = SimpleNamespace(
        bundle=bundle,
        bundle_sha256=bundle_sha,
        history=history_dir,
        history_sha256=sha(history_dir / "install-history.sqlite"),
        target="TEST-target",
        target_sha256=digest(target),
        product_bundle="TEST-product-bundle",
        product_bundle_sha256=product_sha,
        product_history=ph_dir,
        product_history_sha256=sha(ph_dir / "install-history.sqlite"),
        kubeconfig=kube,
        expected_subject="TEST-user",
        directory=directory,
        generation=str(uuid4()),
    )

    class Remote:
        def __init__(self, *_, plan, **__):
            self.plan = plan

        def get(self, key):
            return copy.deepcopy(graph.objects[tuple(key)])

        def guard(self, events):
            return None

        def call(self, args):
            if args[1] == "pods":
                if args[3] == parent["plan"]["namespace"]:
                    return dict(items=copy.deepcopy(graph.pods))
                selector = args[5]
                peer = next(
                    p
                    for p in peer_pods
                    if selector
                    == ",".join(
                        k + "=" + v for k, v in sorted(parent["plan"][p + "_selector"].items())
                    )
                )
                return dict(items=[copy.deepcopy(peer_pods[peer])])
            assert args[1] == "replicaset"
            return copy.deepcopy(replicas[args[2]])

    return SimpleNamespace(
        args=args,
        remote=Remote,
        graph=graph,
        peers=peer_pods,
        replicas=replicas,
        documents=documents,
        parent=parent,
    )


def test_live_preparation_original_journals_unchanged_private_plan_and_offline_verify(live, capsys):
    before = {
        p: p.read_bytes()
        for p in (
            live.args.history / "install-history.sqlite",
            live.args.product_history / "install-history.sqlite",
        )
    }
    proof = preparation.prepare(live.args, remote_class=live.remote)
    assert proof["resource_writes"] == 0
    assert (
        proof["runtime_or_DB_quiescence"]
        is proof["TLS_handshake"]
        is proof["admission_or_GPU_or_accounting_authority"]
        is False
    )
    assert preparation.prepare(live.args, remote_class=live.remote) == proof
    path = live.args.directory / "recovery-plan.json"
    value = core.validate(json.loads(path.read_bytes()))
    assert value["current_plan"]["node"]["boot_id"] != live.parent["plan"]["node"]["boot_id"]
    assert (
        value["current_plan"]["peer_pods"]["database"]["uid"]
        == live.peers["database"]["metadata"]["uid"]
    )
    assert os.stat(path).st_mode & 0o777 == 0o600
    preparation.main(["verify-plan", "--plan", str(path), "--plan-file-sha256", sha(path)])
    assert json.loads(capsys.readouterr().out)["current_authority"] is False
    assert all(p.read_bytes() == raw for p, raw in before.items())


@pytest.mark.parametrize(
    "fault",
    [
        "history-hash",
        "header-subject",
        "bundle-hash",
        "target",
        "peer-owner",
        "peer-ready",
        "peer-template",
        "peer-namespace",
        "peer-deleting",
        "peer-replica-owner",
        "retired-owner",
        "retired-template",
        "retired-duplicate",
        "node-uid",
        "node-ready",
        "anchor-uid",
        "anchor-secret",
    ],
)
def test_changed_original_or_current_identity_never_publishes_plan(live, fault):
    if fault == "history-hash":
        live.args.history_sha256 = "0" * 64
    elif fault == "header-subject":
        live.args.expected_subject = "other"
    elif fault == "bundle-hash":
        live.args.bundle_sha256 = "0" * 64
    elif fault == "target":
        live.args.target_sha256 = "0" * 64
    elif fault == "peer-owner":
        live.peers["database"]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "peer-ready":
        live.peers["database"]["status"]["conditions"][0]["status"] = "False"
    elif fault == "peer-template":
        live.peers["database"]["spec"]["containers"][0]["image"] = "foreign"
    elif fault == "peer-namespace":
        live.peers["database"]["metadata"]["namespace"] = "foreign"
    elif fault == "peer-deleting":
        live.peers["identity"]["metadata"]["deletionTimestamp"] = "TEST"
    elif fault == "peer-replica-owner":
        live.replicas["identity-set"]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "retired-owner":
        live.graph.pods[0]["metadata"]["ownerReferences"][0]["uid"] = str(uuid4())
    elif fault == "retired-template":
        live.graph.pods[0]["spec"]["containers"][0]["image"] = "foreign"
    elif fault == "retired-duplicate":
        live.graph.pods.append(copy.deepcopy(live.graph.pods[0]))
    elif fault.startswith("node-"):
        node = next(o for k, o in live.graph.objects.items() if k[0] == "Node")
        if fault == "node-uid":
            node["metadata"]["uid"] = str(uuid4())
        else:
            node["status"]["conditions"][0]["status"] = "False"
    else:
        obj = next(o for k, o in live.graph.objects.items() if k[0] == "Secret")
        if fault == "anchor-uid":
            obj["metadata"]["uid"] = str(uuid4())
        else:
            obj["data"][next(iter(obj["data"]))] = "dGFtcGVy"
    with pytest.raises((ValueError, KeyError)):
        preparation.prepare(live.args, remote_class=live.remote)
    assert not (live.args.directory / "recovery-plan.json").exists()


def test_mid_preparation_peer_replacement_is_not_sealed(live):
    class Race(live.remote):
        def guard(self, events):
            live.peers["database"]["metadata"]["uid"] = str(uuid4())

    with pytest.raises(ValueError, match="PreparationRace"):
        preparation.prepare(live.args, remote_class=Race)
    assert not (live.args.directory / "recovery-plan.json").exists()


def test_active_original_writer_prevents_preparation(live):
    fd = os.open(live.args.history / "install.lock", os.O_RDWR)
    try:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            preparation.prepare(live.args, remote_class=live.remote)
    finally:
        os.close(fd)


@pytest.mark.parametrize("fault", ["bytes", "inode", "lock", "symlink", "mode"])
def test_original_history_current_checks_file_and_lock_custody(live, fault):
    with pytest.raises((ValueError, OSError)):
        with preparation.original_history(live.args.history, live.args.history_sha256) as (
            _,
            current,
        ):
            journal = live.args.history / "install-history.sqlite"
            if fault in ("inode", "symlink"):
                raw = journal.read_bytes()
                journal.rename(journal.with_suffix(".before"))
                if fault == "inode":
                    journal.write_bytes(raw)
                    journal.chmod(0o600)
                else:
                    journal.symlink_to(journal.with_suffix(".before"))
            elif fault == "lock":
                lock = live.args.history / "install.lock"
                lock.rename(lock.with_suffix(".before"))
                lock.write_bytes(b"")
                lock.chmod(0o600)
            elif fault == "mode":
                journal.chmod(0o644)
            else:
                with journal.open("ab") as stream:
                    stream.write(b"TEST")
            current()


@pytest.mark.parametrize(
    "args,body",
    [
        (["create", "-f", "-"], None),
        (["replace", "-f", "-"], None),
        (["delete", "pod", "x"], None),
        (["exec", "x", "--", "true"], None),
        (["get", "pods"], b"TEST"),
        (["config", "view", "--raw"], None),
    ],
)
def test_read_only_transport_cannot_send_mutations_or_exec(args, body):
    remote = object.__new__(preparation.ReadOnlyRemote)
    with pytest.raises(ValueError, match="PreparationWriteDenied"):
        remote.call(args, body)


def test_offline_verify_wrong_digest_is_generic_without_input_bytes(live, capsys):
    path = live.args.directory / "secret-plan.json"
    put(path, {"private": "TEST-DO-NOT-PRINT"})
    with pytest.raises(SystemExit) as error:
        preparation.main(["verify-plan", "--plan", str(path), "--plan-file-sha256", "0" * 64])
    assert error.value.code == 1
    output = capsys.readouterr()
    assert output.out == "" and "TEST-DO-NOT-PRINT" not in output.err


@pytest.mark.parametrize(
    "fault", ["namespace-absent", "PVC-UID", "PVC-unbound", "PVC-missing", "revoked"]
)
def test_missing_execution_scope_storage_or_current_authority_is_not_a_plan(live, fault):
    remote = live.remote
    if fault == "namespace-absent":

        class Missing(live.remote):
            def get(self, key):
                return None if key[0] == "Namespace" else super().get(key)

        remote = Missing
    elif fault == "revoked":

        class Revoked(live.remote):
            def guard(self, events):
                raise ValueError("TEST current subject revoked")

        remote = Revoked
    elif fault == "PVC-missing":
        live.documents["10-database"] = [
            o for o in live.documents["10-database"] if o["kind"] != "PersistentVolumeClaim"
        ]
    else:
        pvc = next(o for k, o in live.graph.objects.items() if k[0] == "PersistentVolumeClaim")
        if fault == "PVC-UID":
            pvc["metadata"]["uid"] = str(uuid4())
        else:
            pvc["status"]["phase"] = "Pending"
    with pytest.raises(ValueError):
        preparation.prepare(live.args, remote_class=remote)
    assert not (live.args.directory / "recovery-plan.json").exists()


def test_directory_swap_during_publish_cannot_redirect_private_plan(live, monkeypatch):
    original_write = gateway._preparation_write
    before = live.args.directory.with_name("original-output")

    def swap(fd, name, raw):
        live.args.directory.rename(before)
        live.args.directory.mkdir(mode=0o700)
        return original_write(fd, name, raw)

    monkeypatch.setattr(gateway, "_preparation_write", swap)
    with pytest.raises(ValueError, match="JournalDirectoryChanged"):
        preparation.prepare(live.args, remote_class=live.remote)
    assert list(live.args.directory.iterdir()) == []
    assert (before / "recovery-plan.json").exists()
    assert not (before / "preparation.json").exists()


def test_partial_publish_can_resume_exact_same_plan_without_overwrite(live, monkeypatch):
    original_write = gateway._preparation_write

    def interrupt(fd, name, raw):
        if name == "preparation.json":
            raise OSError("TEST fsync/creation interruption")
        return original_write(fd, name, raw)

    monkeypatch.setattr(gateway, "_preparation_write", interrupt)
    with pytest.raises(OSError):
        preparation.prepare(live.args, remote_class=live.remote)
    path = live.args.directory / "recovery-plan.json"
    before = path.stat().st_ino, path.read_bytes()
    monkeypatch.setattr(gateway, "_preparation_write", original_write)
    preparation.prepare(live.args, remote_class=live.remote)
    assert before == (path.stat().st_ino, path.read_bytes())


@pytest.mark.parametrize("fault", ["bytes", "symlink", "mode"])
def test_published_plan_cannot_be_overwritten_or_followed(live, fault):
    preparation.prepare(live.args, remote_class=live.remote)
    path = live.args.directory / "recovery-plan.json"
    if fault == "bytes":
        path.write_bytes(b"TEST-tamper")
    elif fault == "mode":
        path.chmod(0o644)
    else:
        path.rename(path.with_suffix(".before"))
        path.symlink_to(path.with_suffix(".before"))
    with pytest.raises((ValueError, OSError)):
        preparation.prepare(live.args, remote_class=live.remote)


def test_output_descriptor_cannot_be_bound_to_a_replacement_directory(live, monkeypatch):
    foreign = live.args.directory.with_name("foreign-output")
    foreign.mkdir(mode=0o700)
    original = os.open
    opens = []

    def redirect(path, flags, *args, **kwargs):
        if path == live.args.directory and flags & os.O_DIRECTORY:
            opens.append(path)
            if len(opens) == 2:  # guard's original FD first, output FD second
                return original(foreign, flags, *args, **kwargs)
        return original(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", redirect)
    with pytest.raises(ValueError, match="PreparationOutputDirectoryChanged"):
        preparation.prepare(live.args, remote_class=live.remote)
    assert list(foreign.iterdir()) == []
    assert not (live.args.directory / "recovery-plan.json").exists()


def test_oversized_output_is_rejected_before_open(live, monkeypatch):
    monkeypatch.setattr(core, "MAX_PRIVATE", 1)
    fd = os.open(live.args.directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(ValueError, match="PreparationTooLarge"):
            preparation.save_plan_file(fd, "large.json", {"TEST": "too large"})
    finally:
        os.close(fd)
    assert list(live.args.directory.iterdir()) == []
