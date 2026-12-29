from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class DemoStatus(BaseModel):
    is_demo_environment: bool = True
    ai_enabled: bool
    ai_model: str
    demo_seed: int
    counts: dict[str, int]
    is_empty: bool


class DemoActionResult(BaseModel):
    action: str
    success: bool
    message: str
    counts: dict[str, int] = {}
    issues: list[str] = []
    elapsed_seconds: float = 0.0


class ScenarioInfo(BaseModel):
    key: str
    label_ar: str


class ScenarioResult(BaseModel):
    scenario_key: str
    label_ar: str
    result: dict[str, Any]
