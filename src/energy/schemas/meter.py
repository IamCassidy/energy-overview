from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from energy.db.models import MeterKind


class MeterCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    kind: MeterKind
    unit: str = Field(min_length=1, max_length=10)
    location: str | None = Field(default=None, max_length=100)


class ReadingCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    meter_id: int
    read_on: date
    value: Decimal = Field(ge=0, max_digits=12, decimal_places=3)
    note: str | None = Field(default=None, max_length=255)
