"""
استيراد كل النماذج هنا يضمن أن Base.metadata يشوفها كلها عند تشغيل Alembic
(autogenerate) أو Base.metadata.create_all في الاختبارات.
"""

from app.models.agent import Agent
from app.models.organization import Organization
from app.models.user import User
from app.models.audit_log import AuditLog
from app.models.ai_interaction import AIInteraction
from app.models.conversation import Conversation, ConversationMessage
from app.models.deal import Deal
from app.models.lead import Lead, LeadActivity, LeadNote
from app.models.location import Location
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing

__all__ = [
    "Agent",
    "Organization",
    "User",
    "AuditLog",
    "AIInteraction",
    "Conversation",
    "ConversationMessage",
    "Deal",
    "Lead",
    "LeadActivity",
    "LeadNote",
    "Location",
    "Property",
    "Task",
    "Viewing",
]
from app.models.product_features import LeadSourceConnection, ImportJob, MediaAsset, KnowledgeDocument, KnowledgeChunk, MarketingCampaign, MarketingContent
from app.models.automation import AutomationRule, AutomationRun
from app.models.commercial import OrganizationSettings
from app.models.onboarding import OrganizationInvitation, PasswordResetToken
