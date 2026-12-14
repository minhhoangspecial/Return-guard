"""Request schema for user-submitted error reports."""
from typing import Literal

from pydantic import BaseModel, Field


class ReportIn(BaseModel):
    receipt_id: int | None = None
    kind: Literal["wrong_store", "wrong_date", "wrong_policy", "wrong_deadline", "bug", "other"]
    message: str = Field(min_length=3, max_length=1000)
    contact: str | None = Field(None, max_length=200)
