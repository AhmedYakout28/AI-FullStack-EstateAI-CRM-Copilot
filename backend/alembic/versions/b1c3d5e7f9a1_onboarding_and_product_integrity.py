"""onboarding tokens and product integrity

Revision ID: b1c3d5e7f9a1
Revises: aa10f2c4e6b8
"""
from alembic import op
import sqlalchemy as sa

revision = 'b1c3d5e7f9a1'
down_revision = 'aa10f2c4e6b8'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('organization_invitations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('email', sa.String(160), nullable=False),
        sa.Column('role', sa.String(20), nullable=False, server_default='agent'),
        sa.Column('agent_id', sa.Integer(), sa.ForeignKey('agents.id', ondelete='SET NULL'), nullable=True),
        sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_org_invites_org', 'organization_invitations', ['organization_id'])
    op.create_index('ix_org_invites_email', 'organization_invitations', ['email'])
    op.create_table('password_reset_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_password_reset_user', 'password_reset_tokens', ['user_id'])
    op.create_index('ix_users_org_role_active', 'users', ['organization_id', 'role', 'is_active'])
    op.execute(sa.text("CREATE TRIGGER trg_org_invites_agent_same_org BEFORE INSERT OR UPDATE OF organization_id, agent_id ON organization_invitations FOR EACH ROW EXECUTE FUNCTION estateai_validate_same_org_fk('agents', 'agent_id')"))
    op.execute(sa.text("CREATE TRIGGER trg_org_invites_creator_same_org BEFORE INSERT OR UPDATE OF organization_id, created_by_user_id ON organization_invitations FOR EACH ROW EXECUTE FUNCTION estateai_validate_same_org_fk('users', 'created_by_user_id')"))

def downgrade():
    op.execute(sa.text("DROP TRIGGER IF EXISTS trg_org_invites_creator_same_org ON organization_invitations"))
    op.execute(sa.text("DROP TRIGGER IF EXISTS trg_org_invites_agent_same_org ON organization_invitations"))
    op.drop_index('ix_users_org_role_active', table_name='users')
    op.drop_index('ix_password_reset_user', table_name='password_reset_tokens')
    op.drop_table('password_reset_tokens')
    op.drop_index('ix_org_invites_email', table_name='organization_invitations')
    op.drop_index('ix_org_invites_org', table_name='organization_invitations')
    op.drop_table('organization_invitations')
