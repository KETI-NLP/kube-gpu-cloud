"""Real source/SQLite/DB reads; Kubernetes/NRI/native positives remain TEST."""

import copy
import json
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform_agent import nri_canary, nri_identity
from gpu_platform_agent.nri_identity import NODE_SCOPED_IDENTITY, SourceIdentity
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import digest
from test_nri_canary import material as material
from test_nri_node_scoped_identity import pair
from test_observation_ingest import admin, batches
from test_observation_ingest import obs as obs
from test_observation_outbox import Remote, put


def test_rendered_node_profiles_reach_real_canary_identity_preflight_on_both_architectures(
    tmp_path, monkeypatch
):
    rows = pair(tmp_path)
    try:
        for target, options, _, _, journal, api, _ in rows:
            arguments = journal.plan[6]["spec"]["containers"][0]["args"]
            assert arguments[-2:] == ["--identity-profile", NODE_SCOPED_IDENTITY]
            captured = {}

            def capture(_registration, _key, _outbox, identity, _captured=captured, **_options):
                _captured.update(identity)
                return {"TEST": True}

            monkeypatch.setattr(nri_canary, "run_s1", capture)
            nri_canary.main(arguments)
            assert captured["identity_profile"] == NODE_SCOPED_IDENTITY
            api.subject = captured["principal"]
            monkeypatch.setattr(nri_identity, "KubernetesHTTPS", lambda _, client=api: client)
            identity = SourceIdentity.connect(captured)
            identity.boot_reader = lambda boot=target["boot_id"]: boot
            monkeypatch.setattr(nri_canary, "current_boot_id", lambda boot=target["boot_id"]: boot)
            source = options["source_directory"]
            _, box = nri_canary.open_source(
                source / "registration.json",
                source / "private.key",
                source / "outbox",
                identity=identity,
            )
            try:
                assert box.status()["retained"] == 0
                assert len(api.calls) == 3  # same SSR / cluster GET / exact node GET
            finally:
                box.close()
    finally:
        for row in rows:
            row[4].close()


@pytest.mark.parametrize("profile", [None, [], True, "unknown", "shared-observer-v1"])
def test_node_principal_needs_explicit_correct_profile_before_transport(profile, monkeypatch):
    monkeypatch.setattr(nri_identity, "KubernetesHTTPS", lambda _: pytest.fail("transport"))
    values = dict(
        server="https://kubernetes.default.svc",
        ca_file="/private/ca",
        ca_sha256="a" * 64,
        token_file="/private/token",
        node_name="spark-6bd6",
        principal="system:serviceaccount:system:boundary-observer-" + uuid4().hex,
    )
    if profile is not None:
        values["identity_profile"] = profile
    with pytest.raises(ValueError, match="InvalidSourceIdentityConfig"):
        SourceIdentity.connect(values)


@pytest.mark.parametrize(
    "fault", ["node", "registered-principal", "current-principal", "current-node"]
)
def test_scoped_canary_never_opens_outbox_for_other_node_or_identity(material, fault):
    source, key, outbox, registered, _, legacy = material
    node_uid = registered["registration"]["scope"]["node_uid"]
    principal = "system:serviceaccount:system:boundary-observer-" + node_uid.replace("-", "")
    registered["registration"]["principal"] = principal
    api = legacy.api
    who = api.responses["/apis/authentication.k8s.io/v1/selfsubjectreviews"]["status"]["userInfo"]
    who["username"] = principal
    if fault == "node":
        principal = "system:serviceaccount:system:boundary-observer-" + uuid4().hex
        registered["registration"]["principal"] = principal
    elif fault == "registered-principal":
        registered["registration"]["principal"] = "other-observer"
    elif fault == "current-principal":
        who["username"] = "other"
    else:
        api.responses["/api/v1/nodes/workstation1"]["metadata"]["uid"] = str(uuid4())
    source.write_text(json.dumps(registered))
    identity = SourceIdentity(
        api,
        "workstation1",
        principal,
        identity_profile=NODE_SCOPED_IDENTITY,
        boot_reader=legacy.boot_reader,
    )
    with pytest.raises(ValueError):
        nri_canary.open_source(source, key, outbox, identity=identity)
    assert not outbox.exists()
    assert len(api.calls) == (0 if fault in {"node", "registered-principal"} else 3)


@pytest.fixture
def prefix(h, obs, tmp_path):
    key, reg, _, _ = obs
    box = ObservationOutbox(tmp_path / "outbox", reg, key)
    rows = batches(reg)
    for body in rows[:2]:
        put(box, body)
    remote = Remote(h, obs)
    assert box.flush(remote)["acknowledged"] == 2
    try:
        yield box, rows, remote
    finally:
        box.close()


def check_prefix(box, rows, remote):
    return box.synchronized_prefix_current(remote, rows[0]["session_id"], 2, digest(rows[1]))


@pytest.mark.parametrize(
    "race", ["none", "ordinary-callback", "local-gap", "central-gap", "revoke", "read-loss"]
)
def test_existing_real_api_prefix_checks_read_only_and_does_not_chase_moving_tail(
    h, obs, prefix, race
):
    box, rows, remote = prefix
    before_db = {
        table: query(h, "SELECT * FROM control." + table)
        for table in ("ledger", "credit_holds", "reservations", "usage_intervals")
    }
    original = remote.get_receipt

    def receipt(sid, seq):
        value = original(sid, seq)
        if seq == 1:
            if race == "ordinary-callback":
                put(box, rows[2])
            elif race == "local-gap":
                put(box, rows[2])
                put(box, rows[3])
            elif race == "central-gap":
                put(box, rows[2])
                put(box, rows[3])
                # Don't recursively invoke the test read hook from flush.
                remote.get_receipt = original
                box.flush(remote)
            elif race == "revoke":
                reply = h.client.post(
                    "/api/v1/observation-sources/"
                    + obs[1]["registration"]["source_id"]
                    + ":revoke",
                    json={"reason": "TEST current revocation"},
                    headers=admin(h, "ready-revoke", 1),
                )
                assert reply.status_code == 200
            elif race == "read-loss":
                raise OSError("TEST read loss")
        return value

    remote.get_receipt = receipt
    if race in {"revoke", "read-loss"}:
        with pytest.raises(AssertionError if race == "revoke" else OSError):
            check_prefix(box, rows, remote)
    else:
        result = check_prefix(box, rows, remote)
        assert result["synchronized_prefix_current"] is (race in {"none", "ordinary-callback"})
        assert result["uploaded"] == result["local_ACK_writes"] == 0
        assert result["accounting_eligible"] is result["execution_enabled"] is False
    assert before_db == {t: query(h, "SELECT * FROM control." + t) for t in before_db}
    assert not box.status()["quarantined"]


def test_lost_upload_reply_and_publisher_restart_use_existing_lookup_not_second_post(
    h, obs, tmp_path
):
    key, reg, _, _ = obs
    rows = batches(reg)[:2]
    directory = tmp_path / "outbox"
    box = ObservationOutbox(directory, reg, key)
    remote = Remote(h, obs)
    calls = []
    original = remote.append_batch

    def lose(envelope):
        calls.append(envelope)
        reply = original(envelope)
        if envelope["body"]["batch"]["sequence"] == 2:
            raise OSError("TEST reply lost after existing intake commit")
        return reply

    remote.append_batch = lose
    try:
        for body in rows:
            put(box, body)
        with pytest.raises(OSError):
            box.flush(remote)
        assert not check_prefix(box, rows, remote)["synchronized_prefix_current"]
        assert len(calls) == 2
    finally:
        box.close()
    reopened = ObservationOutbox(
        directory, reg
    )  # publisher only, no observer/native FD reconstruction
    try:
        remote.append_batch = lambda _: pytest.fail("duplicate POST")
        assert reopened.flush(remote)["delivered"] == 1
        state = reopened.status()
        assert check_prefix(reopened, rows, remote)["synchronized_prefix_current"]
        assert reopened.status() == state
        assert len(query(h, "SELECT * FROM control.observation_batches")) == 2
    finally:
        reopened.close()


@pytest.mark.parametrize(
    "fault",
    [
        "head-hash",
        "source",
        "epoch",
        "gap",
        "missing",
        "ahead",
        "authority",
        "receipt",
        "bad-prefix",
    ],
)
def test_ready_readback_mismatch_never_uploads_or_writes_ack_or_quarantine(prefix, fault):
    box, rows, remote = prefix
    before = box.status()
    original = remote.get_session

    def session(sid):
        value = copy.deepcopy(original(sid))
        if fault == "missing":
            return None
        if fault == "head-hash":
            value["head_hash"] = "0" * 64
        elif fault in {"source", "epoch"}:
            value["source_id" if fault == "source" else "epoch"] = str(uuid4())
        elif fault == "gap":
            value["state"] = "Gap"
        elif fault == "ahead":
            value["head_sequence"] = value["maximum_sequence"] = 9
        elif fault == "authority":
            value["execution_enabled"] = True
        return value

    remote.get_session = session
    if fault == "receipt":
        remote.get_receipt = lambda *_: {"decision": "Accepted"}
    remote.append_batch = lambda _: pytest.fail("POST from Ready")
    if fault in {"head-hash", "authority", "receipt", "bad-prefix"}:
        with pytest.raises(ValueError):
            if fault == "bad-prefix":
                box.synchronized_prefix_current(remote, rows[0]["session_id"], 2, "0" * 64)
            else:
                check_prefix(box, rows, remote)
    else:
        assert not check_prefix(box, rows, remote)["synchronized_prefix_current"]
    assert box.status() == before
