from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from energy.db.models import MeterKind, Price
from energy.schemas.price import PriceCreate
from energy.services.errors import NoPriceError, PriceError


def list_prices(session: Session, kind: MeterKind) -> list[Price]:
    stmt = select(Price).where(Price.kind == kind).order_by(Price.valid_from)
    return list(session.scalars(stmt))


def price_at(session: Session, kind: MeterKind, day: date) -> Price:
    stmt = select(Price).where(
        Price.kind == kind,
        Price.valid_from <= day,
        or_(Price.valid_to.is_(None), Price.valid_to >= day),
    )
    price = session.scalar(stmt)
    if price is None:
        raise NoPriceError(f"Kein Tarif für {kind.value} am {day}")
    return price


def add_price(session: Session, data: PriceCreate) -> Price:
    if data.valid_to is None:
        open_price = session.scalar(
            select(Price).where(Price.kind == data.kind, Price.valid_to.is_(None))
        )
        if open_price is not None:
            if open_price.valid_from >= data.valid_from:
                raise PriceError(
                    f"Der offene Tarif gilt seit {open_price.valid_from}, "
                    "ein neuer Tarif muss später beginnen"
                )
            open_price.valid_to = data.valid_from - timedelta(days=1)
            session.flush()

    conditions = [
        Price.kind == data.kind,
        or_(Price.valid_to.is_(None), Price.valid_to >= data.valid_from),
    ]
    if data.valid_to is not None:
        conditions.append(Price.valid_from <= data.valid_to)
    clash = session.scalar(select(Price).where(*conditions).limit(1))
    if clash is not None:
        raise PriceError(f"Überschneidung mit dem Tarif ab {clash.valid_from}")

    price = Price(**data.model_dump())
    session.add(price)
    session.flush()
    return price
