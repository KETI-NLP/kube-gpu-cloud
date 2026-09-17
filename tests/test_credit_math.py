from datetime import UTC, datetime, timedelta, timezone
from fractions import Fraction

import pytest
from gpu_platform.domain.credits import (
    MAX_INPUT,
    Rate,
    accumulate,
    price_usage,
    rate_digest,
    rounded,
    selected_rates,
    utc_month,
)
from gpu_platform.domain.models import Problem


def rates():
    return (
        Rate("standard", "gpu-a", "gpu", 1, 3600000, 10000000),
        Rate("standard", "gpu-b", "gpu", 1, 3600000, 25000000),
        Rate("standard", "cpu", "cpu", 1000, 3600000, 1000000),
        Rate("standard", "ram", "memory", 1073741824, 3600000, 100000),
        Rate("free", "cpu", "cpu", 1000, 3600000, 0),
    )


def test_differential_resources_and_explicit_zero_price():
    a = selected_rates(rates(), "standard", {"gpu": "gpu-a", "cpu": "cpu", "memory": "ram"})
    b = selected_rates(rates(), "standard", {"gpu": "gpu-b", "cpu": "cpu", "memory": "ram"})
    usage = {"gpu": 3600000, "cpu": 3600000000, "memory": 1073741824 * 3600000}
    assert price_usage(a, usage) == 11100000
    assert price_usage(b, usage) == 26100000
    assert rates()[-1].cost(MAX_INPUT) == 0
    assert a["gpu"].cost(2 * 1800000) == 10000000
    assert b["gpu"].cost(1800000) == 12500000


@pytest.mark.parametrize("invalid", [-1, True, 0.5, "1", MAX_INPUT + 1])
def test_invalid_numeric_inputs_are_rejected(invalid):
    with pytest.raises(ValueError):
        Rate("t", "c", "gpu", 1, 1, invalid)
    with pytest.raises(ValueError):
        rates()[0].cost(invalid)


def test_invalid_or_missing_rate_never_becomes_free():
    for q, ms in [(0, 1), (1, 0), (-1, 2)]:
        with pytest.raises(ValueError):
            Rate("t", "c", "gpu", q, ms, 1)
    with pytest.raises(ValueError):
        rate_digest(rates() + (rates()[0],))
    with pytest.raises(Problem, match="Unpriced"):
        selected_rates(rates(), "standard", {"gpu": "unknown", "cpu": "cpu", "memory": "ram"})
    with pytest.raises(Problem, match="Unpriced"):
        selected_rates(rates(), "standard", {"cpu": "cpu", "memory": "ram"})
    assert rate_digest(rates()) == rate_digest(tuple(reversed(rates())))


def test_cumulative_rounding_is_independent_of_partition_and_order():
    pieces = [Fraction(1, 7), Fraction(2, 13), Fraction(9, 11)] * 99
    expected = rounded(sum(pieces, Fraction()))
    for parts in (pieces, list(reversed(pieces)), [sum(pieces, Fraction())]):
        total, posted = Fraction(), 0
        for amount in parts:
            total, delta = accumulate(total, posted, amount)
            posted += delta
        assert posted == expected
    with pytest.raises(ValueError):
        accumulate(Fraction(1, 3), 0, Fraction(1, 3))
    big = Rate("t", "c", "gpu", MAX_INPUT, MAX_INPUT - 1, MAX_INPUT)
    assert big.cost(MAX_INPUT) == Fraction(MAX_INPUT, MAX_INPUT - 1)
    assert Rate("t", "c", "gpu", 1, 1, MAX_INPUT).cost(MAX_INPUT) == MAX_INPUT**2


def test_utc_month_handles_offsets_leap_year_and_year_boundary():
    at = datetime(2027, 1, 1, 8, 59, tzinfo=timezone(timedelta(hours=9)))
    assert utc_month(at) == (datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC))
    a, b = utc_month(datetime(2028, 2, 12, tzinfo=UTC))
    assert b - a == timedelta(days=29)
    with pytest.raises(ValueError):
        utc_month(at.replace(tzinfo=None))
