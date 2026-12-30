from datetime import date
from decimal import Decimal

import pytest
from energy.services.errors import DuplicateError, ReadingError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from energy.db.models import Meter
from energy.schemas.meter import ReadingCreate
from energy.services.readings import add_reading, consumption_periods, list_readings


def add(session: Session, meter: Meter, day: date, value: str):
    return add_reading(session, ReadingCreate(meter_id=meter.id, read_on=day, value=Decimal(value)))


def test_add_reading(session: Session, meter: Meter) -> None:
    reading = add(session, meter, date(2026, 1, 1), "1000")
    assert reading.id is not None
    assert list_readings(session, meter.id) == [reading]


def test_same_day_is_rejected(session: Session, meter: Meter) -> None:
    add(session, meter, date(2026, 1, 1), "1000")
    with pytest.raises(DuplicateError):
        add(session, meter, date(2026, 1, 1), "1001")


def test_value_below_previous_is_rejected(session: Session, meter: Meter) -> None:
    add(session, meter, date(2026, 1, 1), "1000")
    with pytest.raises(ReadingError):
        add(session, meter, date(2026, 2, 1), "999")


def test_value_above_following_is_rejected(session: Session, meter: Meter) -> None:
    add(session, meter, date(2026, 3, 1), "1500")
    with pytest.raises(ReadingError):
        add(session, meter, date(2026, 2, 1), "1600")


def test_reading_can_be_inserted_between(session: Session, meter: Meter) -> None:
    add(session, meter, date(2026, 1, 1), "1000")
    add(session, meter, date(2026, 3, 1), "1500")
    add(session, meter, date(2026, 2, 1), "1200")
    values = [r.value for r in list_readings(session, meter.id)]
    assert values == [Decimal("1000"), Decimal("1200"), Decimal("1500")]


def test_negative_value_fails_validation() -> None:
    with pytest.raises(ValidationError):
        ReadingCreate(meter_id=1, read_on=date(2026, 1, 1), value=Decimal("-1"))


def test_consumption_periods(session: Session, meter: Meter) -> None:
    add(session, meter, date(2026, 1, 1), "1000")
    add(session, meter, date(2026, 2, 1), "1310")
    add(session, meter, date(2026, 3, 1), "1590")

    first, second = consumption_periods(session, meter.id)

    assert (first.days, first.amount, first.per_day) == (31, Decimal("310"), Decimal("10.000"))
    assert (second.days, second.amount, second.per_day) == (28, Decimal("280"), Decimal("10.000"))
