import json
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import load
from test_pilot_deployment import deployment


@pytest.mark.parametrize(
    "process", ["api", "worker", "user-serving-worker", "serving-scope-worker", "check", "migrate"]
)
def test_archive_config_validates_identity_without_touching_storage(tmp_path, process):
    config, value = deployment(tmp_path)
    root = tmp_path / "not-yet-mounted" / "objects"
    archive = {"root": str(root), "store_id": str(uuid4())}
    value["observation_archive"] = archive
    config.write_text(json.dumps(value))
    assert load(config, process)["observation_archive"] == archive
    assert not root.parent.exists()


@pytest.mark.parametrize(
    "fault",
    [
        "relative",
        "traversal",
        "root",
        "trailing-slash",
        "wrong-uuid",
        "noncanonical-uuid",
        "extra",
        "missing",
        "list",
    ],
)
def test_archive_config_rejects_ambiguous_storage_before_any_mutation(tmp_path, fault):
    config, value = deployment(tmp_path)
    archive = {"root": str(tmp_path / "archive"), "store_id": str(uuid4())}
    if fault == "relative":
        archive["root"] = "archive"
    elif fault == "traversal":
        archive["root"] = str(tmp_path) + "/../archive"
    elif fault == "root":
        archive["root"] = "/"
    elif fault == "trailing-slash":
        archive["root"] += "/"
    elif fault == "wrong-uuid":
        archive["store_id"] = "invalid"
    elif fault == "noncanonical-uuid":
        archive["store_id"] = archive["store_id"].replace("-", "")
    elif fault == "extra":
        archive["assume_durable"] = True
    elif fault == "missing":
        archive.pop("store_id")
    value["observation_archive"] = [] if fault == "list" else archive
    config.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        load(config, "api")
    assert not (tmp_path / "archive").exists()
