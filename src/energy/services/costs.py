from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from energy.db.models import Price
from energy.services.errors import NoPriceError
from energy.services.meters import get_meter
from energy.services.prices import list_prices
from energy.services.readings import ConsumptionPeriod, consumption_periods

CENT = Decimal("0.01")
DAYS_PER_YEAR = Decimal(365)


def cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class CostPart:
    start: date
    end: date  # exklusiv
    days: int
    unit_price: Decimal
    energy_cost: Decimal
    base_cost: Decimal


@dataclass(frozen=True)
class PeriodCost:
    period: ConsumptionPeriod
    parts: list[CostPart]
    energy_cost: Decimal
    base_cost: Decimal
    total: Decimal


def split_by_price(
    prices: Sequence[Price], start: date, end: date
) -> list[tuple[Price, date, date]]:
    """Zerlegt [start, end) in Abschnitte mit jeweils genau einem Tarif."""
    parts: list[tuple[Price, date, date]] = []
    cursor = start
    while cursor < end:
        price = next(
            (
                p
                for p in prices
                if p.valid_from <= cursor and (p.valid_to is None or cursor <= p.valid_to)
            ),
            None,
        )
        if price is None:
            raise NoPriceError(f"Kein Tarif am {cursor}")
        stop = end if price.valid_to is None else min(end, price.valid_to + timedelta(days=1))
        parts.append((price, cursor, stop))
        cursor = stop
    return parts


def cost_for_period(period: ConsumptionPeriod, prices: Sequence[Price]) -> PeriodCost:
    parts: list[CostPart] = []
    for price, start, stop in split_by_price(prices, period.start, period.end):
        days = (stop - start).days
        energy = cents(period.amount * days * price.unit_price / period.days)
        base = cents(price.base_fee_per_month * 12 * days / DAYS_PER_YEAR)
        parts.append(CostPart(start, stop, days, price.unit_price, energy, base))

    energy_total = sum((p.energy_cost for p in parts), Decimal(0))
    base_total = sum((p.base_cost for p in parts), Decimal(0))
    return PeriodCost(period, parts, energy_total, base_total, energy_total + base_total)


def meter_costs(session: Session, meter_id: int) -> list[PeriodCost]:
    meter = get_meter(session, meter_id)
    prices = list_prices(session, meter.kind)
    return [cost_for_period(p, prices) for p in consumption_periods(session, meter_id)]
