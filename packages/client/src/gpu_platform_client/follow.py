"""Bounded NDJSON decoder; EOF without an explicit end is an interrupted follow."""

import json

MAX_FRAME = 65536
MAX_TOTAL = 524288


def decode(chunks, resource):
    pending = bytearray()
    sequence, total, end = 0, 0, None
    for chunk in chunks:
        total += len(chunk)
        if total > MAX_TOTAL:
            raise ValueError("follow byte budget exceeded")
        pending.extend(chunk)
        while b"\n" in pending:
            line, _, rest = pending.partition(b"\n")
            pending = bytearray(rest)
            if len(line) + 1 > MAX_FRAME or end is not None:
                raise ValueError("invalid follow framing")
            value = json.loads(line)
            if (
                not isinstance(value, dict)
                or type(value.get("version")) is not int
                or value.get("version") != 1
                or type(value.get("sequence")) is not int
                or value["sequence"] != sequence
                or value.get("resource") != resource
                or sequence > 30
            ):
                raise ValueError("invalid follow sequence or scope")
            sequence += 1
            common = {"version", "type", "sequence", "resource"}
            if value.get("type") == "snapshot":
                if (
                    set(value) != common | {"items", "live_observation"}
                    or not isinstance(value["items"], list)
                    or len(value["items"]) > 258
                    or type(value["live_observation"]) is not bool
                ):
                    raise ValueError("invalid follow snapshot")
                yield value
            elif (
                value.get("type") == "end"
                and set(value) == common | {"reason"}
                and value.get("reason") == "DurationReached"
                and sequence > 1
            ):
                end = value
            else:
                raise ValueError("invalid follow frame")
        if len(pending) >= MAX_FRAME:
            raise ValueError("follow frame too large")
    if pending or end is None:
        raise ValueError("follow interrupted before completion")
    yield end
