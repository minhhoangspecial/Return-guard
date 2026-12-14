"""Request schemas for receipt creation and manual policy overrides."""
from datetime import date

from pydantic import BaseModel, Field


class ReceiptIn(BaseModel):
    store: str = Field(min_length=1, max_length=120)
    purchase_date: date
    country: str | None = Field(None, max_length=2)
    total: float | None = None
    currency: str | None = Field(None, max_length=8)
    items: list[dict] = Field(default_factory=list, max_length=60)


class ExceptionIn(BaseModel):
    match: list[str] = Field(max_length=20)
    days: int | None = Field(None, ge=0, le=730)
    note: str | None = Field(None, max_length=300)


class PolicyIn(BaseModel):
    default_days: int | None = Field(None, ge=0, le=730)
    no_time_limit: bool = False
    conditions: str | None = Field(None, max_length=500)
    exceptions: list[ExceptionIn] = Field(default_factory=list, max_length=30)
