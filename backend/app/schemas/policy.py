"""Request schema for standalone store policy lookups."""
from pydantic import BaseModel, Field


class LookupIn(BaseModel):
    store: str = Field(min_length=2, max_length=80)
    country: str | None = Field(None, max_length=2)
