from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.models.deal import Deal
from app.models.enums import DealStage, LeadStatus
from app.models.lead import Lead
from app.schemas.deal import PipelineStageSummary, PipelineSummary

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])

# نفس ترتيب مراحل الـ pipeline في المواصفة الأصلية
_STAGES: list[LeadStatus] = [
    LeadStatus.NEW,
    LeadStatus.CONTACTED,
    LeadStatus.QUALIFIED,
    LeadStatus.VIEWING,
    LeadStatus.NEGOTIATION,
    LeadStatus.RESERVATION,
    LeadStatus.CLOSED_WON,
    LeadStatus.CLOSED_LOST,
]

# كل مرحلة Lead بتتقابل بمرحلة Deal لو موجودة (بعض مراحل الـ lead، زي NEW، مفيش لها deal)
_STAGE_TO_DEAL: dict[LeadStatus, DealStage | None] = {
    LeadStatus.NEW: None,
    LeadStatus.CONTACTED: None,
    LeadStatus.QUALIFIED: None,
    LeadStatus.VIEWING: None,
    LeadStatus.NEGOTIATION: DealStage.NEGOTIATION,
    LeadStatus.RESERVATION: DealStage.RESERVATION,
    LeadStatus.CLOSED_WON: DealStage.CLOSED_WON,
    LeadStatus.CLOSED_LOST: DealStage.CLOSED_LOST,
}


@router.get("", response_model=PipelineSummary)
def get_pipeline(db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)) -> PipelineSummary:
    lead_counts_by_status: dict[str, int] = {
        str(status): count
        for status, count in db.execute(
            select(Lead.status, func.count()).where(Lead.organization_id == user.organization_id).group_by(Lead.status)
        ).all()
    }
    deal_counts_by_stage: dict[str, int] = {
        str(stage): count
        for stage, count in db.execute(select(Deal.stage, func.count()).where(Deal.organization_id == user.organization_id).group_by(Deal.stage)).all()
    }
    deal_value_by_stage: dict[str, int] = {
        str(stage): value or 0
        for stage, value in db.execute(
            select(Deal.stage, func.coalesce(func.sum(Deal.agreed_price_egp), 0)).where(Deal.organization_id == user.organization_id).group_by(
                Deal.stage
            )
        ).all()
    }

    stages: list[PipelineStageSummary] = []
    for lead_status in _STAGES:
        deal_stage = _STAGE_TO_DEAL[lead_status]
        stages.append(
            PipelineStageSummary(
                stage=lead_status.value,
                leads_count=lead_counts_by_status.get(lead_status.value, 0),
                deals_count=deal_counts_by_stage.get(deal_stage.value, 0) if deal_stage else 0,
                total_agreed_value_egp=(
                    deal_value_by_stage.get(deal_stage.value, 0) if deal_stage else 0
                ),
            )
        )

    total_leads = sum(s.leads_count for s in stages)
    total_deals = sum(deal_counts_by_stage.values())
    total_closed_won_value = deal_value_by_stage.get(DealStage.CLOSED_WON.value, 0)

    return PipelineSummary(
        stages=stages,
        total_leads=total_leads,
        total_deals=total_deals,
        total_closed_won_value_egp=total_closed_won_value,
    )
