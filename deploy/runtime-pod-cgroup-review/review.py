"""Read the cgroup-v2 population of an exact Pod on the systemd layout."""

import json
import os
import time
from pathlib import Path
from uuid import UUID


def population(root, uid):
    if str(UUID(uid)) != uid:
        raise ValueError("InvalidPodUID")
    suffix = "pod" + uid.replace("-", "_") + ".slice"
    paths = [root / ("kubepods-" + suffix)]
    for qos in ("burstable", "besteffort"):
        parent = "kubepods-" + qos
        paths.append(root / (parent + ".slice") / (parent + "-" + suffix))
    found = []
    for path in paths:
        try:
            path.stat()
        except FileNotFoundError:
            continue
        # A missing or unreadable events file for a present cgroup is inconclusive.
        fields = dict(line.split() for line in (path / "cgroup.events").read_text().splitlines())
        if fields.get("populated") not in {"0", "1"}:
            raise ValueError("InvalidCgroupEvents")
        found.append(fields["populated"])
    if len(found) > 1:
        raise ValueError("AmbiguousPodCgroup")
    return {"0": "empty", "1": "populated"}[found[0]] if found else "absent"


def sample(root, original, witness):
    if witness == original or population(root, witness) != "populated":
        raise ValueError("LiveWitnessMissing")
    return population(root, original)


def main():
    member = json.loads(os.environ["REVIEW"])
    if Path("/proc/sys/kernel/random/boot_id").read_text().strip() != member["boot"]:
        raise ValueError("BootChanged")
    witness = os.environ["POD_UID"]
    root = Path("/records/kubepods.slice")
    first = sample(root, member["podUID"], witness)
    time.sleep(1)
    if sample(root, member["podUID"], witness) != first:
        raise ValueError("CgroupChanged")
    result = dict(
        member=member,
        witnessPodUID=witness,
        originalCgroup=first,
        consistentSamples=2,
        physical_return_verified=False,
    )
    Path("/dev/termination-log").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
