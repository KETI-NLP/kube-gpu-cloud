"""Integer resource-time arithmetic independent of transport/storage."""

from datetime import UTC, datetime, timedelta

MILLISECOND = timedelta(milliseconds=1)


def duration_ms(start: datetime, end: datetime) -> int:
    if start.tzinfo is None or end.tzinfo is None or end < start:
        raise ValueError("Invalid allocation interval")
    return (end - start) // MILLISECOND


def union_ms(intervals: list[tuple[datetime, datetime]]) -> int:
    for start, end in intervals:
        duration_ms(start, end)
    total = 0
    right = None
    for start, end in sorted(intervals):
        if right is None or start > right:
            total += duration_ms(start, end)
        elif end > right:
            total += duration_ms(right, end)
        right = max(end, right) if right is not None else end
    return total


def month_segments(start: datetime, end: datetime):
    duration_ms(start, end)
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    while start < end:
        boundary = (
            start.replace(
                year=start.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0
            )
            if start.month == 12
            else start.replace(
                month=start.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0
            )
        )
        finish = min(end, boundary)
        yield start, finish, duration_ms(start, finish)
        start = finish


def resource_request(spec: dict) -> dict[str, int]:
    resource = spec.get("resources", {})
    nodes = resource.get("nodes", 1)
    result = {
        "gpu": nodes * resource.get("gpu_per_node", 1),
        "cpu": nodes * resource.get("cpu_millicores_per_node", 1000),
        "memory": nodes * resource.get("memory_bytes_per_node", 1073741824),
    }
    if any(type(v) is not int or v < (0 if k == "gpu" else 1) for k, v in result.items()):
        raise ValueError("Resources must be positive integers")
    return result
