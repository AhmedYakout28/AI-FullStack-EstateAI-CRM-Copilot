"""security hardening: session revocation and cross-tenant FK integrity

Revision ID: 9c2e7f1a4b6d
Revises: f6b0c4d3e2a1
"""
from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa

revision: str = "9c2e7f1a4b6d"
down_revision: str | None = "f6b0c4d3e2a1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("session_version", sa.Integer(), nullable=False, server_default="1"))
    op.alter_column("users", "session_version", server_default=None)
    op.execute(sa.text("""
        CREATE OR REPLACE FUNCTION estateai_validate_same_org_fk()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE parent_org integer; parent_id integer;
        BEGIN
            IF NEW.organization_id IS NULL THEN RETURN NEW; END IF;
            parent_id := NULLIF(to_jsonb(NEW)->>TG_ARGV[1], '')::integer;
            IF parent_id IS NULL THEN RETURN NEW; END IF;
            EXECUTE format('SELECT organization_id FROM %I WHERE id = $1', TG_ARGV[0])
                INTO parent_org USING parent_id;
            IF parent_org IS NOT NULL AND parent_org <> NEW.organization_id THEN
                RAISE EXCEPTION 'Cross-organization reference: %.% -> % id=%',
                    TG_TABLE_NAME, TG_ARGV[1], TG_ARGV[0], parent_id USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END; $$;
    """))
    triggers = [
        ("users", "agent_id", "agents"), ("leads", "assigned_agent_id", "agents"),
        ("lead_activities", "lead_id", "leads"), ("lead_activities", "agent_id", "agents"), ("lead_activities", "property_id", "properties"),
        ("lead_notes", "lead_id", "leads"), ("lead_notes", "agent_id", "agents"),
        ("ai_interactions", "agent_id", "agents"), ("ai_interactions", "lead_id", "leads"),
        ("conversations", "lead_id", "leads"), ("conversations", "agent_id", "agents"),
        ("deals", "lead_id", "leads"), ("deals", "property_id", "properties"), ("deals", "agent_id", "agents"),
        ("tasks", "lead_id", "leads"), ("tasks", "agent_id", "agents"),
        ("viewings", "lead_id", "leads"), ("viewings", "property_id", "properties"), ("viewings", "agent_id", "agents"),
        ("media_assets", "property_id", "properties"), ("knowledge_chunks", "document_id", "knowledge_documents"),
        ("marketing_contents", "campaign_id", "marketing_campaigns"), ("marketing_contents", "property_id", "properties"),
        ("automation_rules", "created_by_user_id", "users"), ("automation_runs", "rule_id", "automation_rules"),
    ]
    for table, column, parent in triggers:
        name = f"trg_{table}_{column}_same_org"
        op.execute(sa.text(
            f"CREATE TRIGGER {name} BEFORE INSERT OR UPDATE OF organization_id, {column} "
            f"ON {table} FOR EACH ROW EXECUTE FUNCTION estateai_validate_same_org_fk('{parent}', '{column}')"
        ))


def downgrade() -> None:
    triggers = [
        ("users", "agent_id"), ("leads", "assigned_agent_id"),
        ("lead_activities", "lead_id"), ("lead_activities", "agent_id"), ("lead_activities", "property_id"),
        ("lead_notes", "lead_id"), ("lead_notes", "agent_id"), ("ai_interactions", "agent_id"), ("ai_interactions", "lead_id"),
        ("conversations", "lead_id"), ("conversations", "agent_id"), ("deals", "lead_id"), ("deals", "property_id"), ("deals", "agent_id"),
        ("tasks", "lead_id"), ("tasks", "agent_id"), ("viewings", "lead_id"), ("viewings", "property_id"), ("viewings", "agent_id"),
        ("media_assets", "property_id"), ("knowledge_chunks", "document_id"), ("marketing_contents", "campaign_id"), ("marketing_contents", "property_id"),
        ("automation_rules", "created_by_user_id"), ("automation_runs", "rule_id"),
    ]
    for table, column in triggers:
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_{table}_{column}_same_org ON {table}"))
    op.execute(sa.text("DROP FUNCTION IF EXISTS estateai_validate_same_org_fk()"))
    op.drop_column("users", "session_version")
