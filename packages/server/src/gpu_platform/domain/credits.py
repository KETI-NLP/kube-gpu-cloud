"""Exact internal-credit arithmetic. No transport, database, or floating point."""

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from fractions import Fraction

from gpu_platform.domain.models import Problem

MICROCREDITS = 1_000_000
MAX_INPUT = 10**38 - 1
METERS = ("gpu", "cpu", "memory")


def integer(value: int, minimum: int = 0) -> int:
    if type(value) is not int or not minimum <= value <= MAX_INPUT:
        raise ValueError("Expected a bounded nonnegative integer")
    return value


def label(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}", value):
        raise ValueError("Invalid credit label")
    return value


@dataclass(frozen=True)
class Rate:
    tier: str
    resource_class: str
    meter: str
    basis_quantity: int
    basis_ms: int
    price_microcredits: int

    def __post_init__(self):
        label(self.tier)
        label(self.resource_class)
        if self.meter not in METERS:
            raise ValueError("Unknown resource meter")
        integer(self.basis_quantity, 1)
        integer(self.basis_ms, 1)
        integer(self.price_microcredits)

    def cost(self, resource_ms: int) -> Fraction:
        return Fraction(
            integer(resource_ms) * self.price_microcredits, self.basis_quantity * self.basis_ms
        )


def canonical_rates(rates: tuple[Rate, ...]) -> str:
    if not rates or len(rates) > 1000:
        raise ValueError("Expected 1..1000 rate rows")
    keys = [(r.tier, r.resource_class, r.meter) for r in rates]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate rate key")
    return json.dumps(
        [asdict(r) for r in sorted(rates, key=lambda r: (r.tier, r.resource_class, r.meter))],
        sort_keys=True,
        separators=(",", ":"),
    )


def rate_digest(rates: tuple[Rate, ...]) -> str:
    return hashlib.sha256(canonical_rates(rates).encode()).hexdigest()


def selected_rates(rates: tuple[Rate, ...], tier: str, classes: dict[str, str]) -> dict[str, Rate]:
    canonical_rates(rates)
    label(tier)
    if set(classes) != set(METERS):
        raise Problem("Unpriced", 409, "모든 자원 meter의 명시적 class가 필요합니다.")
    index = {(r.tier, r.resource_class, r.meter): r for r in rates}
    try:
        return {meter: index[tier, label(classes[meter]), meter] for meter in METERS}
    except (KeyError, ValueError):
        raise Problem("Unpriced", 409, "가격 tier/class가 등록되지 않았습니다.") from None


def price_usage(rates: dict[str, Rate], usage: dict[str, int]) -> Fraction:
    if set(usage) != set(METERS) or set(rates) != set(METERS):
        raise ValueError("All resource meters are required, including explicitly zero rates")
    if any(rates[m].meter != m for m in METERS):
        raise ValueError("Rate meter mismatch")
    return sum((rates[m].cost(usage[m]) for m in METERS), Fraction())


def rounded(exact: Fraction) -> int:
    if not isinstance(exact, Fraction) or exact < 0:
        raise ValueError("Expected a nonnegative exact fraction")
    return (exact.numerator + exact.denominator - 1) // exact.denominator


def accumulate(previous: Fraction, posted: int, addition: Fraction) -> tuple[Fraction, int]:
    if type(posted) is not int or posted != rounded(previous):
        raise ValueError("Credit projection disagrees with cumulative rounding")
    rounded(addition)
    total = previous + addition
    return total, rounded(total) - posted


def utc_month(at: datetime) -> tuple[datetime, datetime]:
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    start = at.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end = (
        start.replace(year=start.year + 1, month=1)
        if start.month == 12
        else start.replace(month=start.month + 1)
    )
    return start, end
