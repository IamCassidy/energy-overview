from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    func,
    literal_column,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from energy.db.base import Base


class MeterKind(StrEnum):
    ELECTRICITY = "electricity"
    WATER = "water"
    GAS = "gas"
    HEAT = "heat"


def kind_column() -> Mapped[MeterKind]:
    return mapped_column(
        Enum(
            MeterKind,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        )
    )


class Meter(Base):
    __tablename__ = "meter"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    kind: Mapped[MeterKind] = kind_column()
    unit: Mapped[str] = mapped_column(String(10))  # kWh, m³
    location: Mapped[str | None] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    readings: Mapped[list["MeterReading"]] = relationship(back_populates="meter")


class MeterReading(Base):
    __tablename__ = "meter_reading"
    __table_args__ = (
        UniqueConstraint("meter_id", "read_on"),
        CheckConstraint("value >= 0", name="value_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    meter_id: Mapped[int] = mapped_column(ForeignKey("meter.id", ondelete="RESTRICT"))
    read_on: Mapped[date]
    value: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    note: Mapped[str | None] = mapped_column(String(255))

    meter: Mapped[Meter] = relationship(back_populates="readings")


class Price(Base):
    __tablename__ = "price"
    __table_args__ = (
        UniqueConstraint("kind", "valid_from"),
        CheckConstraint("unit_price >= 0", name="unit_price_non_negative"),
        CheckConstraint("base_fee_per_month >= 0", name="base_fee_non_negative"),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="valid_range"),
        ExcludeConstraint(
            ("kind", "="),
            (literal_column("daterange(valid_from, valid_to, '[]')"), "&&"),
            using="gist",
            name="ex_price_no_overlap",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[MeterKind] = kind_column()
    valid_from: Mapped[date]
    valid_to: Mapped[date | None]
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 5))  # € pro Einheit
    base_fee_per_month: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal(0))
