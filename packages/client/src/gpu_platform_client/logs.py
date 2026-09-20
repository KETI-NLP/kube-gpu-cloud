"""Strict bounded log envelopes. Caller must preserve JSON escaping when displaying text."""

import json


def decode(chunks, pod_uid):
    pending = bytearray()
    sequence, total, end, container = 0, 0, None, None
    for chunk in chunks:
        total += len(chunk)
        if total > 262144:
            raise ValueError("log byte budget exceeded")
        pending.extend(chunk)
        while b"\n" in pending:
            line, _, rest = pending.partition(b"\n")
            pending = bytearray(rest)
            if len(line) + 1 > 65536 or end is not None:
                raise ValueError("invalid log framing")
            value = json.loads(line)
            if (
                not isinstance(value, dict)
                or type(value.get("version")) is not int
                or value["version"] != 1
                or type(value.get("sequence")) is not int
                or value["sequence"] != sequence
                or value.get("pod_uid") != str(pod_uid)
                or value.get("container") not in ("cpu", "gpu", "workload")
            ):
                raise ValueError("invalid log scope/sequence")
            if container is not None and value["container"] != container:
                raise ValueError("log container changed")
            container = value["container"]
            sequence += 1
            common = {"version", "type", "sequence", "pod_uid", "container"}
            if (
                value.get("type") == "chunk"
                and set(value) == common | {"text"}
                and isinstance(value["text"], str)
            ):
                yield value
            elif (
                value.get("type") == "end"
                and set(value) == common | {"reason"}
                and value["reason"] in ("SourceClosed", "DurationReached")
            ):
                end = value
            else:
                raise ValueError("invalid log envelope")
        if len(pending) >= 65536:
            raise ValueError("log frame too large")
    if pending or end is None:
        raise ValueError("log stream interrupted")
    yield end
