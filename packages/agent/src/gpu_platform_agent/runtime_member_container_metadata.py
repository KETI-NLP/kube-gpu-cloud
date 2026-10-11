"""Pure first-Create metadata from independent central/Pod inputs, never RPC.

Kubelet 1.35 hashes only name/image, using Go JSON, Spew []byte and FNV-1a32.
This restart-diagnostic hash grants no image, allocation, fence or release rights.
"""

import json

RECIPE = "kubelet-v1.35"
PREFIX = "io.kubernetes."
OWNED = frozenset(
    PREFIX + key
    for key in (
        "container.hash",
        "container.restartCount",
        "container.terminationMessagePath",
        "container.terminationMessagePolicy",
        "pod.deletionGracePeriod",
        "pod.terminationGracePeriod",
        "container.preStopHandler",
        "container.ports",
    )
)


def check(value):
    if not value:
        raise ValueError("RuntimeMemberContainerMetadataRejected")


def container_hash(name, image):
    """Exact upstream diagnostic hash; no received packet or mutable cache."""
    for value in (name, image):
        check(type(value) is str and 0 < len(value) <= 8192 and "\0" not in value)
    try:
        raw = json.dumps(
            {"image": image, "name": name},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        for original, escaped in (
            ("<", r"\u003c"),
            (">", r"\u003e"),
            ("&", r"\u0026"),
            ("\u2028", r"\u2028"),
            ("\u2029", r"\u2029"),
        ):
            raw = raw.replace(original, escaped)
        payload = raw.encode("utf-8")
    except (UnicodeError, ValueError) as exc:
        raise ValueError("RuntimeMemberContainerMetadataRejected") from exc
    representation = "([]uint8)[" + " ".join(str(b) for b in payload) + "]"
    result = 2166136261
    for byte in representation.encode("ascii"):
        result = ((result ^ byte) * 16777619) & 0xFFFFFFFF
    return format(result, "x")


def first_create_metadata(template, spec, metadata):
    """Author only compiler-supported first attempt; API defaults checked exactly.

    Existing wire validation independently requires engine/attempt=0. Unexpected
    deletion, ports and lifecycle are rejected, not silently dropped or adopted.
    """
    check(metadata.get("deletionGracePeriodSeconds") is None)
    check(not metadata.get("deletionTimestamp"))
    check(len(template["containers"]) == len(spec["containers"]) == 1)
    expected, actual = template["containers"][0], spec["containers"][0]
    check(expected["name"] == actual["name"] == "engine")
    check(actual["image"] == expected["image"])
    check(not any(c.get(k) for c in (expected, actual) for k in ("ports", "lifecycle")))
    path = expected.get("terminationMessagePath", "/dev/termination-log")
    policy = expected.get("terminationMessagePolicy", "File")
    check(type(path) is str and path.startswith("/") and len(path) <= 4096 and "\0" not in path)
    check(policy in ("File", "FallbackToLogsOnError"))
    check(actual.get("terminationMessagePath") == path)
    check(actual.get("terminationMessagePolicy") == policy)
    grace = template.get("terminationGracePeriodSeconds", 30)
    check(type(grace) is int and 0 <= grace < 2**63)
    check(type(spec.get("terminationGracePeriodSeconds")) is int)
    check(spec["terminationGracePeriodSeconds"] == grace)
    annotations = {
        PREFIX + "container.hash": container_hash(actual["name"], actual["image"]),
        PREFIX + "container.restartCount": "0",
        PREFIX + "container.terminationMessagePath": path,
        PREFIX + "container.terminationMessagePolicy": policy,
        PREFIX + "pod.terminationGracePeriod": str(grace),
    }
    return "engine/0.log", annotations
