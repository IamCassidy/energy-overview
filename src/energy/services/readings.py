from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import pairwise

from sqlalchemy import select
from sqlalchemy.orm import Session

from energy.db.models import MeterReading
from energy.schemas.meter import ReadingCreate
from energy.services.errors import DuplicateError, ReadingError
from energy.services.meters import get_meter


@dataclass(frozen=True)
class ConsumptionPeriod:
    start: date
    end: date
    days: int
    amount: Decimal
    per_day: Decimal


def list_readings(session: Session, meter_id: int) -> list[MeterReading]:
    get_meter(session, meter_id)
    stmt = (
        select(MeterReading).where(MeterReading.meter_id == meter_id).order_by(MeterReading.read_on)
    )
    return list(session.scalars(stmt))


def add_reading(session: Session, data: ReadingCreate) -> MeterReading:
    get_meter(session, data.meter_id)

    same_day = session.scalar(
        select(MeterReading.id).where(
            MeterReading.meter_id == data.meter_id,
            MeterReading.read_on == data.read_on,
        )
    )
    if same_day is not None:
        raise DuplicateError(f"Für {data.read_on} gibt es schon einen Stand")

    previous = session.scalar(
        select(MeterReading)
        .where(MeterReading.meter_id == data.meter_id, MeterReading.read_on < data.read_on)
        .order_by(MeterReading.read_on.desc())
        .limit(1)
    )
    following = session.scalar(
        select(MeterReading)
        .where(MeterReading.meter_id == data.meter_id, MeterReading.read_on > data.read_on)
        .order_by(MeterReading.read_on)
        .limit(1)
    )

    if previous is not None and data.value < previous.value:
        raise ReadingError(
            f"Stand {data.value} ist kleiner als der Stand {previous.value} vom {previous.read_on}"
        )
    if following is not None and data.value > following.value:
        raise ReadingError(
            f"Stand {data.value} ist größer als der spätere Stand {following.value} "
            f"vom {following.read_on}"
        )

    reading = MeterReading(**data.model_dump())
    session.add(reading)
    session.flush()
    return reading


def consumption_periods(session: Session, meter_id: int) -> list[ConsumptionPeriod]:
    readings = list_readings(session, meter_id)
    periods: list[ConsumptionPeriod] = []
    for prev, cur in pairwise(readings):
        days = (cur.read_on - prev.read_on).days
        amount = cur.value - prev.value
        per_day = (amount / days).quantize(Decimal("0.001"))
        periods.append(ConsumptionPeriod(prev.read_on, cur.read_on, days, amount, per_day))
    return periods
