"""A control-gateway worker must use the same pinned DB peer as its API."""

from types import SimpleNamespace

import pytest
from gpu_platform.entrypoints import main as entrypoint


class Catalog:
    def __init__(self):
        self.closed = False
        self.uow = None
        self.control_binding = None

    def close(self):
        self.closed = True


class Database:
    def __init__(self, dsn, *, max_size):
        self.dsn = dsn
        self.max_size = max_size
        self.uow = object()
        self.closed = False

    def close(self):
        self.closed = True


def test_control_worker_uses_derived_db_and_pins_catalog(monkeypatch):
    catalog = Catalog()
    database = Database("derived", max_size=4)
    calls = []

    def load_catalog(path, *, uow=None):
        calls.append(("catalog", path, uow))
        return catalog

    def load_control(values, selected):
        assert selected is catalog
        calls.append(("control", values))
        return SimpleNamespace(
            database_url="derived",
            binding=SimpleNamespace(model_dump=lambda **_: {"contract": "pinned"}),
        )

    def open_db(dsn, *, max_size):
        calls.append(("database", dsn, max_size))
        return database

    monkeypatch.setattr(entrypoint.UserServingCatalog, "load", load_catalog)
    monkeypatch.setattr(entrypoint.ServingControlTLS, "load", load_control)
    monkeypatch.setattr(entrypoint, "Database", open_db)
    result, selected = entrypoint._user_serving_worker_context(
        {"user_serving_catalog": "/private/catalog", "serving_control_tls": {"peer": "pinned"}}
    )
    assert result is database and selected is catalog
    assert calls == [
        ("catalog", "/private/catalog", None),
        ("control", {"peer": "pinned"}),
        ("database", "derived", 4),
    ]
    assert catalog.uow is database.uow
    assert catalog.control_binding == {"contract": "pinned"}
    assert not catalog.closed


@pytest.mark.parametrize("extra", ["database_url", "gateway_tls"])
def test_control_worker_rejects_ambiguous_db_before_open(monkeypatch, extra):
    monkeypatch.setattr(
        entrypoint.UserServingCatalog,
        "load",
        lambda *_args, **_kwargs: pytest.fail("catalog must not open"),
    )
    with pytest.raises(ValueError, match="derives its own database URL"):
        entrypoint._user_serving_worker_context(
            {"user_serving_catalog": "catalog", "serving_control_tls": {}, extra: "other"}
        )


def test_control_worker_closes_catalog_when_pin_or_db_open_fails(monkeypatch):
    catalogs = []

    def load_catalog(*_args, **_kwargs):
        value = Catalog()
        catalogs.append(value)
        return value

    monkeypatch.setattr(entrypoint.UserServingCatalog, "load", load_catalog)

    def bad_control(*_args):
        raise ValueError("control CA pin mismatch")

    monkeypatch.setattr(entrypoint.ServingControlTLS, "load", bad_control)
    config = {"user_serving_catalog": "catalog", "serving_control_tls": {}}
    with pytest.raises(ValueError, match="control CA pin mismatch"):
        entrypoint._user_serving_worker_context(config)
    assert catalogs[-1].closed

    monkeypatch.setattr(
        entrypoint.ServingControlTLS,
        "load",
        lambda *_args: SimpleNamespace(database_url="derived"),
    )

    def bad_db(*_args, **_kwargs):
        raise OSError("database unavailable")

    monkeypatch.setattr(entrypoint, "Database", bad_db)
    with pytest.raises(OSError, match="database unavailable"):
        entrypoint._user_serving_worker_context(config)
    assert catalogs[-1].closed


def test_legacy_worker_closes_db_when_catalog_invalid(monkeypatch):
    db = Database("legacy", max_size=4)
    monkeypatch.setattr(entrypoint, "Database", lambda *_args, **_kwargs: db)

    def bad_catalog(*_args, **_kwargs):
        raise ValueError("catalog invalid")

    monkeypatch.setattr(entrypoint.UserServingCatalog, "load", bad_catalog)
    with pytest.raises(ValueError, match="catalog invalid"):
        entrypoint._user_serving_worker_context(
            {"database_url": "legacy", "user_serving_catalog": "catalog"}
        )
    assert db.closed
