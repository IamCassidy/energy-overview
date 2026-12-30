from sqlalchemy import select
from sqlalchemy.orm import Session

from energy.db.models import Meter
from energy.schemas.meter import MeterCreate
from energy.services.errors import DuplicateError, NotFoundError


def create_meter(session: Session, data: MeterCreate) -> Meter:
    exists = session.scalar(select(Meter.id).where(Meter.name == data.name))
    if exists is not None:
        raise DuplicateError(f"Zähler '{data.name}' existiert bereits")
    meter = Meter(**data.model_dump())
    session.add(meter)
    session.flush()
    return meter


def get_meter(session: Session, meter_id: int) -> Meter:
    meter = session.get(Meter, meter_id)
    if meter is None:
        raise NotFoundError(f"Zähler {meter_id} nicht gefunden")
    return meter


def list_meters(session: Session, *, active_only: bool = True) -> list[Meter]:
    stmt = select(Meter).order_by(Meter.name)
    if active_only:
        stmt = stmt.where(Meter.active.is_(True))
    return list(session.scalars(stmt))
