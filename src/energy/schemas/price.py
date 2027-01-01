from datetime import date
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, model_validator

from energy.db.models import MeterKind


class PriceCreate(BaseModel):
    kind: MeterKind
    valid_from: date
    valid_to: date | None = None
    unit_price: Decimal = Field(ge=0, max_digits=10, decimal_places=5)
    base_fee_per_month: Decimal = Field(default=Decimal(0), ge=0, max_digits=10, decimal_places=2)

    @model_validator(mode="after")
    def check_range(self) -> Self:
        if self.valid_to is not None and self.valid_to < self.valid_from:
            raise ValueError("valid_to darf nicht vor valid_from liegen")
        return self
