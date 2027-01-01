from datetime import date
from decimal import Decimal

import pytest

from energy.db.models import MeterKind, Price
from energy.services.costs import cost_for_period
from energy.services.errors import NoPriceError
from energy.services.readings import ConsumptionPeriod

PERIOD = ConsumptionPeriod(
    start=date(2026, 1, 1),
    end=date(2026, 2, 1),
    days=31,
    amount=Decimal("310"),
    per_day=Decimal("10.000"),
)


def price(start: date, end: date | None, unit: str, base: str = "0") -> Price:
    return Price(
        kind=MeterKind.ELECTRICITY,
        valid_from=start,
        valid_to=end,
        unit_price=Decimal(unit),
        base_fee_per_month=Decimal(base),
    )


def test_single_price() -> None:
    result = cost_for_period(PERIOD, [price(date(2025, 1, 1), None, "0.30")])
    assert result.energy_cost == Decimal("93.00")
    assert result.total == Decimal("93.00")
    assert len(result.parts) == 1


def test_base_fee_is_prorated_by_days() -> None:
    result = cost_for_period(PERIOD, [price(date(2025, 1, 1), None, "0.30", base="12.00")])
    assert result.base_cost == Decimal("12.23")
    assert result.total == Decimal("105.23")


def test_price_change_inside_period_splits_it() -> None:
    prices = [
        price(date(2025, 1, 1), date(2026, 1, 15), "0.30"),
        price(date(2026, 1, 16), None, "0.40"),
    ]
    result = cost_for_period(PERIOD, prices)
    assert [p.days for p in result.parts] == [15, 16]
    assert result.energy_cost == Decimal("109.00")  # 150 kWh * 0,30 + 160 kWh * 0,40


def test_gap_in_prices_raises() -> None:
    prices = [price(date(2026, 1, 10), None, "0.30")]
    with pytest.raises(NoPriceError):
        cost_for_period(PERIOD, prices)
