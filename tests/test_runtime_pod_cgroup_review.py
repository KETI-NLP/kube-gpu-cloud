import runpy
from pathlib import Path
from uuid import uuid4

import pytest

probe = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "deploy/runtime-pod-cgroup-review/review.py")
)


def pod(root, uid, qos, populated):
    prefix = "kubepods" + ("-" + qos if qos else "")
    parent = root / (prefix + ".slice") if qos else root
    path = parent / (prefix + "-pod" + uid.replace("-", "_") + ".slice")
    path.mkdir(parents=True)
    (path / "cgroup.events").write_text(f"populated {populated}\nfrozen 0\n")
    return path


@pytest.mark.parametrize("qos", ["", "burstable", "besteffort"])
def test_exact_uid_and_independent_live_witness(tmp_path, qos):
    target, witness = (str(uuid4()) for _ in range(2))
    check = probe["sample"]
    with pytest.raises(ValueError, match="LiveWitnessMissing"):
        check(tmp_path, target, witness)
    pod(tmp_path, witness, "burstable", 1)
    assert check(tmp_path, target, witness) == "absent"
    path = pod(tmp_path, target, qos, 0)
    assert check(tmp_path, target, witness) == "empty"
    (path / "cgroup.events").write_text("populated 1\n")
    assert check(tmp_path, target, witness) == "populated"
    (path / "cgroup.events").unlink()
    with pytest.raises(FileNotFoundError):
        check(tmp_path, target, witness)
    with pytest.raises(ValueError, match="LiveWitnessMissing"):
        check(tmp_path, witness, witness)


def test_ambiguous_or_invalid_evidence_fails(tmp_path):
    target = str(uuid4())
    path = pod(tmp_path, target, "besteffort", 3)
    with pytest.raises(ValueError, match="InvalidCgroupEvents"):
        probe["population"](tmp_path, target)
    (path / "cgroup.events").write_text("populated 0\n")
    pod(tmp_path, target, "", 0)
    with pytest.raises(ValueError, match="AmbiguousPodCgroup"):
        probe["population"](tmp_path, target)
