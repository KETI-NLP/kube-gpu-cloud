from datetime import UTC, datetime, timedelta, timezone

import pytest
from gpu_platform.domain.accounting import duration_ms, month_segments, union_ms


def test_time_is_union_across_ranks_and_attempts_but_gpu_time_is_sum():
    start = datetime(2026, 9, 1, tzinfo=UTC)
    intervals = [
        (start + timedelta(seconds=a), start + timedelta(seconds=b))
        for a, b in [(0, 60), (10, 70), (100, 130)]
    ]
    assert union_ms(intervals) == 100000
    assert sum(duration_ms(a, b) for a, b in intervals) == 150000
    assert union_ms(intervals + intervals) == 100000


def test_month_boundary_uses_utc_and_handles_year_change():
    start = datetime(2027, 1, 1, 8, 59, 59, tzinfo=timezone(timedelta(hours=9)))
    segments = list(month_segments(start, start + timedelta(seconds=2)))
    assert [ms for _, _, ms in segments] == [1000, 1000]
    assert segments[0][0].year == 2026
    assert segments[1][0].year == 2027


def test_negative_or_naive_clock_evidence_is_rejected():
    now = datetime.now(UTC)
    with pytest.raises(ValueError):
        duration_ms(now, now - timedelta(milliseconds=1))
    with pytest.raises(ValueError):
        duration_ms(now.replace(tzinfo=None), now)
