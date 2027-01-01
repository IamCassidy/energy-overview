from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from energy.db.models import MeterKind, Price
from energy.schemas.price import PriceCreate
from energy.services.errors import NoPriceError, PriceError
from energy.services.prices import add_price, price_at


def make(
    session: Session,
    start: date,
    end: date | None = None,
    unit: str = "0.30",
    kind: MeterKind = MeterKind.ELECTRICITY,
) -> Price:
    return add_price(
        session,
        PriceCreate(kind=kind, valid_from=start, valid_to=end, unit_price=Decimal(unit)),
    )


def test_new_open_price_closes_previous(session: Session) -> None:
    old = make(session, date(2025, 1, 1))
    new = make(session, date(2026, 1, 1), unit="0.40")
    assert old.valid_to == date(2025, 12, 31)
    assert new.valid_to is None


def test_new_price_must_start_after_open_one(session: Session) -> None:
    make(session, date(2026, 1, 1))
    with pytest.raises(PriceError):
        make(session, date(2026, 1, 1), unit="0.40")


def test_overlapping_closed_prices_are_rejected(session: Session) -> None:
    make(session, date(2025, 1, 1), date(2025, 12, 31))
    with pytest.raises(PriceError):
        make(session, date(2025, 6, 1), date(2025, 7, 31))


def test_other_kinds_do_not_interfere(session: Session) -> None:
    make(session, date(2025, 1, 1), kind=MeterKind.ELECTRICITY)
    make(session, date(2025, 1, 1), kind=MeterKind.WATER)


def test_price_at_boundaries(session: Session) -> None:
    a = make(session, date(2025, 1, 1))
    b = make(session, date(2026, 1, 1), unit="0.40")
    kind = MeterKind.ELECTRICITY
    assert price_at(session, kind, date(2025, 12, 31)) == a
    assert price_at(session, kind, date(2026, 1, 1)) == b
    with pytest.raises(NoPriceError):
        price_at(session, kind, date(2024, 12, 31))


def test_database_rejects_overlap_without_service(session: Session) -> None:
    session.add_all(
        [
            Price(
                kind=MeterKind.WATER,
                valid_from=date(2026, 1, 1),
                valid_to=date(2026, 6, 30),
                unit_price=Decimal("2"),
                base_fee_per_month=Decimal("0"),
            ),
            Price(
                kind=MeterKind.WATER,
                valid_from=date(2026, 6, 30),
                valid_to=None,
                unit_price=Decimal("3"),
                base_fee_per_month=Decimal("0"),
            ),
        ]
    )
    with pytest.raises(IntegrityError):
        session.flush()
