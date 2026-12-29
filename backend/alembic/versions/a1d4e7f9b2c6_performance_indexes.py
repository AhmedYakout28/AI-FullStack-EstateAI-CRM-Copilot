"""tenant-aware performance indexes

Revision ID: a1d4e7f9b2c6
Revises: 9c2e7f1a4b6d
"""
from collections.abc import Sequence
from alembic import op

revision: str = "a1d4e7f9b2c6"
down_revision: str | None = "9c2e7f1a4b6d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    indexes = [
        ("ix_leads_org_status", "leads", ["organization_id", "status"]),
        ("ix_leads_org_agent", "leads", ["organization_id", "assigned_agent_id"]),
        ("ix_leads_org_updated", "leads", ["organization_id", "updated_at"]),
        ("ix_properties_org_availability", "properties", ["organization_id", "availability"]),
        ("ix_properties_org_location", "properties", ["organization_id", "location_id"]),
        ("ix_properties_org_price", "properties", ["organization_id", "price_egp"]),
        ("ix_tasks_org_agent_status", "tasks", ["organization_id", "agent_id", "status"]),
        ("ix_tasks_org_due", "tasks", ["organization_id", "due_at"]),
        ("ix_deals_org_stage", "deals", ["organization_id", "stage"]),
        ("ix_deals_org_agent", "deals", ["organization_id", "agent_id"]),
        ("ix_viewings_org_scheduled", "viewings", ["organization_id", "scheduled_at"]),
        ("ix_conversations_org_created", "conversations", ["organization_id", "created_at"]),
        ("ix_ai_interactions_org_created", "ai_interactions", ["organization_id", "created_at"]),
        ("ix_audit_logs_org_created", "audit_logs", ["organization_id", "created_at"]),
        ("ix_knowledge_chunks_org_document", "knowledge_chunks", ["organization_id", "document_id"]),
        ("ix_automation_runs_org_created", "automation_runs", ["organization_id", "created_at"]),
    ]
    for name, table, columns in indexes:
        op.create_index(name, table, columns, unique=False)


def downgrade() -> None:
    for name in [
        "ix_leads_org_status", "ix_leads_org_agent", "ix_leads_org_updated",
        "ix_properties_org_availability", "ix_properties_org_location", "ix_properties_org_price",
        "ix_tasks_org_agent_status", "ix_tasks_org_due", "ix_deals_org_stage", "ix_deals_org_agent",
        "ix_viewings_org_scheduled", "ix_conversations_org_created", "ix_ai_interactions_org_created",
        "ix_audit_logs_org_created", "ix_knowledge_chunks_org_document", "ix_automation_runs_org_created",
    ]:
        op.drop_index(name)
