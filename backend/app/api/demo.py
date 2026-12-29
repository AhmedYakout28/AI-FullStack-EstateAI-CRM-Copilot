from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import require_roles, get_current_user
from app.db.database import get_db
from app.models.agent import Agent
from app.models.conversation import Conversation, ConversationMessage
from app.models.deal import Deal
from app.models.lead import Lead
from app.models.location import Location
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing
from app.schemas.demo import DemoActionResult, DemoStatus, ScenarioInfo, ScenarioResult
from app.seed.runner import SeedResult, clear_demo_data, run_seed
from app.services.scenarios import SCENARIOS

router = APIRouter(prefix="/api/demo", tags=["demo-mode"])


def _require_demo_admin() -> None:
    require_roles("admin")
    if not get_settings().ENABLE_DEMO_ADMIN:
        raise HTTPException(status_code=404, detail="Demo administration is disabled")

_COUNT_MODELS: dict[str, type] = {
    "locations": Location,
    "agents": Agent,
    "properties": Property,
    "leads": Lead,
    "tasks": Task,
    "viewings": Viewing,
    "deals": Deal,
    "conversations": Conversation,
    "conversation_messages": ConversationMessage,
}


def _current_counts(db: Session) -> dict[str, int]:
    return {
        name: db.scalar(select(func.count()).select_from(model)) or 0
        for name, model in _COUNT_MODELS.items()
    }


def _to_action_result(action: str, result: SeedResult, message: str) -> DemoActionResult:
    return DemoActionResult(
        action=action,
        success=result.passed,
        message=message,
        counts=result.counts,
        issues=result.issues,
        elapsed_seconds=result.elapsed_seconds,
    )


@router.get("/status", response_model=DemoStatus)
def demo_status(db: Session = Depends(get_db)) -> DemoStatus:
    settings = get_settings()
    counts = _current_counts(db)
    return DemoStatus(
        ai_enabled=settings.ai_enabled,
        ai_model=settings.OPENROUTER_MODEL,
        is_demo_environment=settings.ENABLE_DEMO_ADMIN,
        demo_seed=settings.DEMO_SEED,
        counts=counts,
        is_empty=counts["leads"] == 0 and counts["properties"] == 0,
    )


@router.post("/generate", response_model=DemoActionResult)
def generate_demo_data(db: Session = Depends(get_db)) -> DemoActionResult:
    """يبني بيانات الديمو لو قاعدة البيانات فاضية. لو فيه بيانات بالفعل، بيرفض
    ويطلب استخدام /regenerate صراحةً (تفاديًا لمسح بيانات بدون قصد)."""
    _require_demo_admin()
    counts = _current_counts(db)
    if counts["leads"] > 0 or counts["properties"] > 0:
        raise HTTPException(
            status_code=409,
            detail=(
                "فيه بيانات ديمو موجودة بالفعل. "
                "استخدم /api/demo/regenerate لو عايز تبنيها من جديد."
            ),
        )
    result = run_seed(verbose=False, organization_id=get_current_user().organization_id)
    if result.passed:
        message = "تم توليد بيانات الديمو بنجاح."
    else:
        message = "توليد البيانات تم لكن فيه ملاحظات جودة."
    return _to_action_result("generate", result, message)


@router.post("/regenerate", response_model=DemoActionResult)
def regenerate_demo_data() -> DemoActionResult:
    """يمسح بيانات الديمو فقط ثم يعيد بناءها بنفس الـ DEMO_SEED."""
    _require_demo_admin()
    result = run_seed(verbose=False, organization_id=get_current_user().organization_id)
    if result.passed:
        message = "تم إعادة توليد بيانات الديمو بالكامل."
    else:
        message = "أعيد التوليد لكن فيه ملاحظات جودة."
    return _to_action_result("regenerate", result, message)


@router.post("/reset", response_model=DemoActionResult)
def reset_demo_data(db: Session = Depends(get_db)) -> DemoActionResult:
    """يمسح كل بيانات الديمو من غير ما يبني حاجة بدالها — الداشبورد هيبقى فاضي
    لحد ما تدوس Generate تاني."""
    _require_demo_admin()
    clear_demo_data(db, get_current_user().organization_id)
    db.commit()
    return DemoActionResult(
        action="reset",
        success=True,
        message="اتمسحت كل بيانات الديمو. استخدم /api/demo/generate لبناء بيانات جديدة.",
        counts=_current_counts(db),
    )


@router.get("/scenarios", response_model=list[ScenarioInfo])
def list_scenarios() -> list[ScenarioInfo]:
    return [ScenarioInfo(key=key, label_ar=cfg["label_ar"]) for key, cfg in SCENARIOS.items()]


@router.post("/scenarios/{scenario_key}", response_model=ScenarioResult)
def run_scenario(
    scenario_key: str, lead_id: int | None = None, db: Session = Depends(get_db)
) -> ScenarioResult:
    _require_demo_admin()
    scenario = SCENARIOS.get(scenario_key)
    if scenario is None:
        raise HTTPException(status_code=404, detail=f"سيناريو غير معروف: {scenario_key}")

    runner = scenario["runner"]
    result = runner(db, lead_id) if scenario_key == "best_matches_for_client" else runner(db)

    return ScenarioResult(scenario_key=scenario_key, label_ar=scenario["label_ar"], result=result)
