"""Pilot control transport pins and process-role wiring; no actual cluster authority."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform.adapters import pilot_serving_gateway as bridge
from gpu_platform.adapters.pilot_serving_gateway import PilotServingGateway
from gpu_platform.adapters.user_serving_catalog import UserServingCatalog
from gpu_platform.entrypoints import main as entrypoint
from gpu_platform.entrypoints.deployment_accounts import _Projection
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION, load
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from test_pilot_deployment import deployment, private
from test_serving_control_network import control_case
from test_user_gateway_https import engine_tls as engine_tls


@pytest.fixture
def pilot_gateway(tmp_path, engine_tls):
    _, _, _, engine, _ = engine_tls
    path, value = deployment(tmp_path)
    value["schema_version"] = SCHEMA_VERSION
    value["api_tls"].update(
        listen_host="0.0.0.0",
        certificate_file=engine["ca_file"],
        certificate_sha256=engine["ca_sha256"],
        private_key_file=str(tmp_path / "key.pem"),
    )
    group, _, _ = control_case()
    binding = group["binding"]["user_gateway"]
    binding["contract"] = "user-serving-control-gateway-binding-v2"
    control = binding["control_plane"]
    control["contract"] = "user-serving-control-plane-v2"
    control["identity"] = {
        "address": "10.42.1.30",
        "port": 443,
        "server_name": "identity.example.test",
        "ca_sha256": value["database"]["ca_sha256"],
    }
    value["oidc"].update(
        connect_address="10.42.1.30",
        ca_file=value["database"]["ca_file"],
        ca_sha256=value["database"]["ca_sha256"],
    )
    control.update(server_name="engine.unit.internal", ca_sha256=engine["ca_sha256"])
    control["database"].update(
        address="10.42.1.20",
        port=5432,
        server_name="database.example.test",
        ca_sha256=value["database"]["ca_sha256"],
    )
    control["kubernetes"]["ca_sha256"] = value["database"]["ca_sha256"]
    catalog = Path(value["user_serving_catalog"])
    document = json.loads(catalog.read_bytes())
    document["clusters"][0]["server"] = "https://10.1.92.12:6443"
    private(catalog, json.dumps(document))
    value["serving_control_gateway"] = {"binding": binding, "ca_file": engine["ca_file"]}
    private(path, json.dumps(value))
    return path, value


def gateway(config, catalog, *, api=True):
    return PilotServingGateway.load(
        config["serving_control_gateway"],
        catalog,
        database_url=config["database_url"],
        database_ca_file=config["database_ca_file"],
        oidc=config["oidc"],
        api_tls=config["api_tls"] if api else None,
    )


def test_api_and_worker_keep_their_original_separate_database_roles(pilot_gateway):
    path, value = pilot_gateway
    selected = []
    for role in ("api", "user-serving-worker"):
        config = load(path, role)
        catalog = UserServingCatalog.load(config["user_serving_catalog"])
        try:
            bound = gateway(config, catalog, api=role == "api")
            old, new = map(conninfo_to_dict, (config["database_url"], bound.database_url))
            assert new.pop("hostaddr") == "10.42.1.20"
            assert old == new
            assert new["sslmode"] == "verify-full"
            assert "private-password" not in repr(bound)
            selected.append(new["user"])
        finally:
            catalog.close()
    assert len(set(selected)) == 2
    assert (
        value["database"]["dsn_files"]["api"]
        != value["database"]["dsn_files"]["user-serving-worker"]
    )


@pytest.mark.parametrize("process", ("api", "user-serving-worker"))
@pytest.mark.parametrize("fault", ("api-ca", "db-ca", "kube-ca", "kube-origin", "empty-catalog"))
def test_changed_trust_or_kubernetes_peer_fails_closed(pilot_gateway, process, fault):
    path, _ = pilot_gateway
    config = load(path, process)
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    try:
        binding = config["serving_control_gateway"]["binding"]["control_plane"]
        if fault == "api-ca":
            binding["ca_sha256"] = "f" * 64
        elif fault == "db-ca":
            binding["database"]["ca_sha256"] = "f" * 64
        elif fault == "kube-ca":
            binding["kubernetes"]["ca_sha256"] = "f" * 64
        elif fault == "kube-origin":
            next(iter(catalog.transports.values())).http.base_url = "https://10.1.92.12:6444/"
        else:
            for transport in catalog.transports.values():
                transport.close()
            catalog.transports.clear()
        with pytest.raises(ValueError):
            gateway(config, catalog, api=process == "api")
    finally:
        catalog.close()


@pytest.mark.parametrize(
    "field,value",
    [
        ("host", "other.example.test"),
        ("hostaddr", "10.42.1.21"),
        ("port", "5433"),
        ("sslmode", "require"),
        ("sslrootcert", "/other.pem"),
        ("password", ""),
    ],
)
def test_selected_dsn_cannot_silently_switch_peer_or_disable_identity(pilot_gateway, field, value):
    path, _ = pilot_gateway
    config = load(path, "api")
    config["database_url"] = make_conninfo(config["database_url"], **{field: value})
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    try:
        with pytest.raises(ValueError, match="database credential differs"):
            gateway(config, catalog)
    finally:
        catalog.close()


@pytest.mark.parametrize("fault", ("port", "host", "certificate-pin", "DNS-name", "key"))
def test_api_listener_must_match_existing_pilot_tls(pilot_gateway, fault):
    path, _ = pilot_gateway
    config = load(path, "api")
    if fault == "port":
        config["api_tls"]["listen_port"] += 1
    elif fault == "host":
        config["api_tls"]["listen_host"] = "127.0.0.1"
    elif fault == "certificate-pin":
        config["api_tls"]["certificate_sha256"] = "f" * 64
    elif fault == "DNS-name":
        config["serving_control_gateway"]["binding"]["control_plane"]["server_name"] = (
            "wrong.invalid"
        )
    else:
        config["api_tls"]["key_file"] = "/missing-pilot-private-key"
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    try:
        with pytest.raises((ValueError, OSError)):
            gateway(config, catalog)
    finally:
        catalog.close()


@pytest.mark.parametrize("role", ("worker", "serving-scope-worker", "migrate"))
def test_other_pilot_roles_do_not_receive_control_gateway_configuration(pilot_gateway, role):
    path, _ = pilot_gateway
    assert "serving_control_gateway" not in load(path, role)


@pytest.mark.parametrize(
    "fault", ("extra", "missing-ca", "wrong-contract", "mixed-gateway", "changed-ca")
)
def test_loader_rejects_ambiguous_or_changed_control_inputs(pilot_gateway, fault):
    path, value = pilot_gateway
    if fault == "extra":
        value["serving_control_gateway"]["database_password_file"] = "/unapproved"
    elif fault == "missing-ca":
        del value["serving_control_gateway"]["ca_file"]
    elif fault == "wrong-contract":
        value["serving_control_gateway"]["binding"]["contract"] = "user-serving-gateway-binding-v1"
    elif fault == "mixed-gateway":
        value["gateway_tls"] = {"other": True}
    else:
        value["serving_control_gateway"]["binding"]["control_plane"]["ca_sha256"] = "f" * 64
    private(path, json.dumps(value))
    with pytest.raises(ValueError):
        load(path, "api")


class Database:
    def __init__(self, dsn, **_):
        self.dsn = dsn
        self.uow = lambda: None
        self.run = lambda *_: None
        self.ready = lambda: True


def test_actual_entrypoint_wiring_and_worker_need_no_API_private_material(
    pilot_gateway, monkeypatch
):
    path, value = pilot_gateway
    monkeypatch.setattr(entrypoint, "Database", Database)
    monkeypatch.setattr(entrypoint, "OidcVerifier", lambda *_: object())
    monkeypatch.setattr(
        entrypoint, "create_app", lambda *_args, **_kwargs: SimpleNamespace(state=SimpleNamespace())
    )
    api_config = load(path, "api")
    api_db, app = entrypoint.build(api_config)
    binding = value["serving_control_gateway"]["binding"]
    assert app.state.user_serving_catalog.control_binding == binding
    assert app.state.serving_control_tls is None  # Existing pilot listener remains authoritative.
    try:
        Path(value["api_tls"]["private_key_file"]).unlink()
        Path(value["cursor_secret_file"]).unlink()
        for role, dsn in value["database"]["dsn_files"].items():
            if role != "user-serving-worker":
                Path(dsn).unlink()
        worker_config = load(path, "user-serving-worker")
        assert "cursor_secret" not in worker_config
        assert not Path(worker_config["api_tls"]["private_key_file"]).exists()
        worker_db, catalog = entrypoint._user_serving_worker_context(worker_config)
        try:
            assert catalog.control_binding == binding
            assert catalog.uow is worker_db.uow
            assert conninfo_to_dict(worker_db.dsn)["user"] != conninfo_to_dict(api_db.dsn)["user"]
            assert conninfo_to_dict(worker_db.dsn)["hostaddr"] == "10.42.1.20"
        finally:
            catalog.close()
    finally:
        app.state.user_serving_catalog.close()


@pytest.mark.parametrize("fault", ("pin", "db-open"))
def test_worker_closes_catalog_on_failed_binding_or_DB_start(pilot_gateway, monkeypatch, fault):
    path, _ = pilot_gateway
    config = load(path, "user-serving-worker")
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    closed = []
    old_close = catalog.close

    def close():
        closed.append(True)
        old_close()

    catalog.close = close
    monkeypatch.setattr(entrypoint.UserServingCatalog, "load", lambda *_: catalog)
    if fault == "pin":
        config["serving_control_gateway"]["binding"]["control_plane"]["ca_sha256"] = "f" * 64
    else:

        def unavailable(*_args, **_kwargs):
            raise OSError("synthetic DB unavailable")

        monkeypatch.setattr(entrypoint, "Database", unavailable)
    with pytest.raises((ValueError, OSError)):
        entrypoint._user_serving_worker_context(config)
    assert closed == [True]


@pytest.mark.parametrize("extra", ("serving_control_tls", "gateway_tls"))
def test_worker_rejects_legacy_control_mixture_before_any_catalog(
    pilot_gateway, monkeypatch, extra
):
    path, _ = pilot_gateway
    config = load(path, "user-serving-worker")
    config[extra] = {}
    monkeypatch.setattr(
        entrypoint.UserServingCatalog, "load", lambda *_: pytest.fail("must not open")
    )
    with pytest.raises(ValueError, match="selected pilot worker role"):
        entrypoint._user_serving_worker_context(config)


def test_systemd_projection_retains_only_public_control_pins_for_consumer_roles(pilot_gateway):
    _, value = pilot_gateway
    for role in ("api", "worker", "user-serving-worker", "serving-scope-worker"):
        projection = _Projection(value["deployment_id"], role, "unit-" + role, copy.deepcopy(value))
        files, _, credentials = projection.build()
        config = json.loads(files["credential-" + role + "-pilot-config.json"])
        assert ("serving_control_gateway" in config) == (role in {"api", "user-serving-worker"})
        if role == "user-serving-worker":
            assert "api-private-key" not in credentials
            assert "cursor-secret" not in credentials
            assert config["serving_control_gateway"] == value["serving_control_gateway"]


def test_invalid_control_config_never_echoes_selected_password(pilot_gateway):
    path, _ = pilot_gateway
    config = load(path, "api")
    config["database_url"] = make_conninfo(config["database_url"], host="wrong.invalid")
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    try:
        with pytest.raises(ValueError) as failure:
            gateway(config, catalog)
        assert "private-password" not in str(failure.value)
        assert "private-password" not in repr(failure.value)
    finally:
        catalog.close()


def test_restart_rereads_CA_instead_of_reusing_previous_success(pilot_gateway):
    path, value = pilot_gateway
    config = load(path, "api")
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    try:
        gateway(config, catalog)
        Path(value["serving_control_gateway"]["ca_file"]).write_bytes(
            Path(value["database"]["ca_file"]).read_bytes()
        )
        with pytest.raises(ValueError, match="hash changed"):
            load(path, "api")
        with pytest.raises(ValueError, match="CA pin mismatch"):
            gateway(config, catalog)
    finally:
        catalog.close()


def test_certificate_change_during_startup_is_not_a_valid_listener(pilot_gateway, monkeypatch):
    path, _ = pilot_gateway
    config = load(path, "api")
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    original_read = bridge.private_read
    changed = []

    def racing_read(path, maximum, **kwargs):
        raw = original_read(path, maximum, **kwargs)
        if path == config["database_ca_file"] and not changed:
            Path(config["api_tls"]["cert_file"]).write_bytes(raw)
            changed.append(True)
        return raw

    monkeypatch.setattr(bridge, "private_read", racing_read)
    try:
        with pytest.raises(ValueError, match="certificate pin changed"):
            gateway(config, catalog)
        assert changed == [True]
    finally:
        catalog.close()


def test_concurrent_role_startup_does_not_mutate_private_configuration(pilot_gateway):
    path, _ = pilot_gateway
    before = path.read_bytes()

    def start(role):
        config = load(path, role)
        catalog = UserServingCatalog.load(config["user_serving_catalog"])
        try:
            bound = gateway(config, catalog, api=role == "api")
            return role, conninfo_to_dict(bound.database_url)["user"]
        finally:
            catalog.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(start, ["api", "user-serving-worker"] * 4))
    assert path.read_bytes() == before
    assert len({user for role, user in values if role == "api"}) == 1
    assert len({user for role, user in values if role == "user-serving-worker"}) == 1
    assert len({user for _, user in values}) == 2


@pytest.mark.parametrize("fault", ("pin", "db-open"))
def test_API_closes_loaded_catalog_if_gateway_or_database_fails(pilot_gateway, monkeypatch, fault):
    path, _ = pilot_gateway
    config = load(path, "api")
    catalog = UserServingCatalog.load(config["user_serving_catalog"])
    closed = []
    original_close = catalog.close

    def close():
        closed.append(True)
        original_close()

    monkeypatch.setattr(entrypoint.UserServingCatalog, "load", lambda *_: catalog)
    monkeypatch.setattr(entrypoint, "OidcVerifier", lambda *_: object())
    catalog.close = close
    if fault == "pin":
        config["serving_control_gateway"]["binding"]["control_plane"]["ca_sha256"] = "f" * 64
    else:

        def unavailable(*_args, **_kwargs):
            raise OSError("synthetic DB unavailable")

        monkeypatch.setattr(entrypoint, "Database", unavailable)
    with pytest.raises((ValueError, OSError)):
        entrypoint.build(config)
    assert closed == [True]


@pytest.mark.parametrize("role", ("api", "user-serving-worker"))
@pytest.mark.parametrize("fault", ("address", "TLS-name", "port", "CA-pin", "no-pin", "legacy-v1"))
def test_pilot_cannot_start_without_exact_OIDC_control_peer(pilot_gateway, role, fault):
    path, value = pilot_gateway
    if fault == "address":
        value["oidc"]["connect_address"] = "10.42.1.31"
    elif fault == "TLS-name":
        value["oidc"]["jwks_url"] = "https://wrong.invalid/keys"
    elif fault == "port":
        value["oidc"]["jwks_url"] = "https://identity.example.test:9443/keys"
    elif fault == "CA-pin":
        value["oidc"]["ca_sha256"] = "f" * 64
    elif fault == "no-pin":
        for field in ("ca_file", "ca_sha256", "connect_address"):
            del value["oidc"][field]
    else:
        binding = value["serving_control_gateway"]["binding"]
        binding["contract"] = "user-serving-control-gateway-binding-v1"
        binding["control_plane"]["contract"] = "user-serving-control-plane-v1"
        del binding["control_plane"]["identity"]
    private(path, json.dumps(value))
    with pytest.raises(ValueError):
        load(path, role)
