"""marketing automation rules and execution audit"""
from alembic import op
import sqlalchemy as sa
revision='e5a9b3c2d1f0'
down_revision='d4e8f2a1c9b7'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('automation_rules',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('organization_id',sa.Integer(),sa.ForeignKey('organizations.id',ondelete='CASCADE'),nullable=False),
        sa.Column('name',sa.String(180),nullable=False),
        sa.Column('trigger',sa.String(80),nullable=False),
        sa.Column('conditions_json',sa.JSON(),nullable=False),
        sa.Column('actions_json',sa.JSON(),nullable=False),
        sa.Column('is_active',sa.Boolean(),nullable=False,server_default=sa.true()),
        sa.Column('created_by_user_id',sa.Integer(),sa.ForeignKey('users.id',ondelete='SET NULL'),nullable=True),
        sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
    )
    op.create_index('ix_automation_rules_organization_id','automation_rules',['organization_id'])
    op.create_table('automation_runs',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('organization_id',sa.Integer(),sa.ForeignKey('organizations.id',ondelete='CASCADE'),nullable=False),
        sa.Column('rule_id',sa.Integer(),sa.ForeignKey('automation_rules.id',ondelete='CASCADE'),nullable=False),
        sa.Column('entity_type',sa.String(50),nullable=True),sa.Column('entity_id',sa.Integer(),nullable=True),
        sa.Column('idempotency_key',sa.String(160),nullable=False),sa.Column('status',sa.String(30),nullable=False),
        sa.Column('result_json',sa.JSON(),nullable=True),sa.Column('error_message',sa.Text(),nullable=True),
        sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
    )
    op.create_index('ix_automation_runs_organization_id','automation_runs',['organization_id'])
    op.create_index('ix_automation_runs_rule_id','automation_runs',['rule_id'])
    op.create_index('ix_automation_runs_idempotency_key','automation_runs',['idempotency_key'])

def downgrade():
    op.drop_table('automation_runs'); op.drop_table('automation_rules')
