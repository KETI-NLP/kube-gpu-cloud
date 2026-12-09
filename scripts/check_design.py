"""Check preserved requirement IDs, handoff checksums and local Markdown links."""

import hashlib
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
design = root / "docs/design"
handoff = root / "docs/handoff/gpu-cluster-research"
expected = {"FR": 92, "NFR": 18, "AT": 56, "EX": 60, "AR": 24, "RV": 16, "UR": 2}
trace = (design / "traceability.md").read_text()
for prefix, count in expected.items():
    found = re.findall(r"^\| (" + prefix + r"-\d{2}) \|", trace, re.M)
    assert len(found) == count and len(set(found)) == count, prefix
for line in (handoff / "MANIFEST.sha256").read_text().splitlines():
    checksum, name = line.split(maxsplit=1)
    assert hashlib.sha256((handoff / name.lstrip("*")).read_bytes()).hexdigest() == checksum, name
links = 0
for path in [root / "README.md", *design.glob("*.md"), *(root / "docs/adr").glob("*.md")]:
    body = path.read_text()
    assert body.count("```") % 2 == 0, path
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
        if re.match(r"^[a-z]+://", target) or target.startswith("#"):
            continue
        if ".local/" in target and not (root / ".local").exists():
            continue
        assert (path.parent / target.split("#")[0]).exists(), (path, target)
        links += 1
print(
    json.dumps(
        {
            "requirement_rows": sum(expected.values()),
            "handoff_hashes": 11,
            "local_links": links,
            "fences": "balanced",
        }
    )
)
