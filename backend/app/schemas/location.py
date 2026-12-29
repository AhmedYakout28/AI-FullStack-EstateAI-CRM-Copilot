from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class LocationOut(BaseModel):
    id: int
    name_ar: str
    name_en: str
    parent_id: int | None
    level: str
    is_coastal: bool

    model_config = ConfigDict(from_attributes=True)
