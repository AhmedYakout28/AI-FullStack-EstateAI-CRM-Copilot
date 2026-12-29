"""business integrity and audit hardening

Revision ID: aa10f2c4e6b8
Revises: 9c2e7f1a4b6d
"""
from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa

revision: str = "aa10f2c4e6b8"
down_revision: str | None = "a1d4e7f9b2c6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("audit_logs", sa.Column("request_id", sa.String(length=64), nullable=True))
    op.create_index("ix_audit_logs_request_id", "audit_logs", ["request_id"])
    op.create_unique_constraint("uq_lead_source_connections_org_provider", "lead_source_connections", ["organization_id", "provider"])
    op.create_unique_constraint("uq_automation_runs_org_idempotency", "automation_runs", ["organization_id", "idempotency_key"])
    op.create_index("ix_tasks_org_status_due", "tasks", ["organization_id", "status", "due_at"])
    op.create_index("ix_leads_org_status_updated", "leads", ["organization_id", "status", "updated_at"])
    op.create_index("ix_leads_org_phone", "leads", ["organization_id", "phone"])
    op.create_index("ix_leads_org_email", "leads", ["organization_id", "email"])
    op.create_index("ix_deals_org_stage_updated", "deals", ["organization_id", "stage", "updated_at"])
    op.create_check_constraint("ck_leads_budget_range", "leads", "budget_min_egp > 0 AND budget_max_egp >= budget_min_egp")
    op.create_check_constraint("ck_properties_positive_commercial_values", "properties", "price_egp > 0 AND area_sqm > 0 AND bedrooms >= 0 AND bathrooms >= 0 AND floor >= 0 AND total_floors > 0 AND floor <= total_floors AND commission_percent >= 0 AND commission_percent <= 100")


def downgrade() -> None:
    op.drop_constraint("ck_properties_positive_commercial_values", "properties", type_="check")
    op.drop_constraint("ck_leads_budget_range", "leads", type_="check")
    op.drop_index("ix_deals_org_stage_updated", table_name="deals")
    op.drop_index("ix_leads_org_email", table_name="leads")
    op.drop_index("ix_leads_org_phone", table_name="leads")
    op.drop_index("ix_leads_org_status_updated", table_name="leads")
    op.drop_index("ix_tasks_org_status_due", table_name="tasks")
    op.drop_constraint("uq_automation_runs_org_idempotency", "automation_runs", type_="unique")
    op.drop_constraint("uq_lead_source_connections_org_provider", "lead_source_connections", type_="unique")
    op.drop_index("ix_audit_logs_request_id", table_name="audit_logs")
    op.drop_column("audit_logs", "request_id")
