from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.copilot import run_copilot_query
from app.db.database import get_db
from app.core.security import AuthUser, get_current_user
from app.schemas.copilot import CopilotQueryRequest, CopilotQueryResponse
from app.services.entitlements import require_feature
from app.core.rate_limit import ai_limiter

router = APIRouter(prefix="/api/copilot", tags=["ai-copilot"])


@router.post("/query", response_model=CopilotQueryResponse)
def query_copilot(
    payload: CopilotQueryRequest, db: Session = Depends(get_db), user: AuthUser = Depends(get_current_user)
) -> CopilotQueryResponse:
    """
    نقطة دخول الـ AI Sales Copilot. تنفّذ التدفّق الحتمي: Intent Detection → Tool
    Selection → CRM Tool → PostgreSQL → Structured Result، وبعدين شرح نصي اختياري
    من الذكاء الاصطناعي (لو مفعّل عبر OPENROUTER_API_KEY). الـ endpoint ده بيشتغل
    ويرجّع نتائج حقيقية حتى لو الذكاء الاصطناعي متعطّل تمامًا.
    """
    require_feature(db, user.organization_id, "ai")
    if not ai_limiter.allow(f"user:{user.id}"):
        raise HTTPException(status_code=429, detail="AI request limit reached. Please try again later.")
    result = run_copilot_query(
        db, payload.query, organization_id=user.organization_id, agent_id=(user.agent_id if user.role == "agent" else payload.agent_id), lead_id=payload.lead_id
    )
    return CopilotQueryResponse(
        tool_used=result.tool_used,
        structured_result=result.structured_result,
        explanation=result.explanation,
        ai_enabled=result.ai_enabled,
        latency_ms=result.latency_ms,
    )
