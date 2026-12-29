"""organization commercial settings and feature flags"""
from alembic import op
import sqlalchemy as sa
revision='f6b0c4d3e2a1'
down_revision='e5a9b3c2d1f0'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('organization_settings',
      sa.Column('organization_id',sa.Integer(),sa.ForeignKey('organizations.id',ondelete='CASCADE'),primary_key=True),
      sa.Column('default_language',sa.String(10),nullable=False,server_default='ar'),
      sa.Column('currency',sa.String(10),nullable=False,server_default='EGP'),
      sa.Column('timezone',sa.String(60),nullable=False,server_default='Africa/Cairo'),
      sa.Column('logo_url',sa.String(500),nullable=True),sa.Column('plan',sa.String(30),nullable=False,server_default='trial'),
      sa.Column('trial_ends_at',sa.DateTime(timezone=True),nullable=True),sa.Column('features_json',sa.JSON(),nullable=False),
      sa.Column('limits_json',sa.JSON(),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))

def downgrade(): op.drop_table('organization_settings')
