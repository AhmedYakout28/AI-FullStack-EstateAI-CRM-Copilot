"""product marketing rag imports
Revision ID: d4e8f2a1c9b7
Revises: c3f7a1b2d4e6
"""
from alembic import op
import sqlalchemy as sa

revision='d4e8f2a1c9b7'
down_revision='c3f7a1b2d4e6'
branch_labels=None
depends_on=None


def _org_fk(): return sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE')

def upgrade():
    op.create_table('lead_source_connections', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('provider',sa.String(40),nullable=False), sa.Column('status',sa.String(20),nullable=False,server_default='not_connected'), sa.Column('config_json',sa.JSON()), sa.Column('last_sync_at',sa.DateTime(timezone=True)), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), sa.Column('updated_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk())
    op.create_index('ix_lead_source_connections_organization_id','lead_source_connections',['organization_id'])
    op.create_table('import_jobs', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('entity_type',sa.String(40),nullable=False), sa.Column('filename',sa.String(255),nullable=False), sa.Column('status',sa.String(20),nullable=False,server_default='pending'), sa.Column('imported_count',sa.Integer(),nullable=False,server_default='0'), sa.Column('failed_count',sa.Integer(),nullable=False,server_default='0'), sa.Column('report_json',sa.JSON()), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk())
    op.create_index('ix_import_jobs_organization_id','import_jobs',['organization_id'])
    op.create_table('media_assets', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('property_id',sa.Integer()), sa.Column('filename',sa.String(255),nullable=False), sa.Column('storage_path',sa.String(500),nullable=False), sa.Column('mime_type',sa.String(120),nullable=False), sa.Column('kind',sa.String(30),nullable=False,server_default='photo'), sa.Column('metadata_json',sa.JSON()), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk(), sa.ForeignKeyConstraint(['property_id'],['properties.id'],ondelete='SET NULL'))
    op.create_index('ix_media_assets_organization_id','media_assets',['organization_id'])
    op.create_index('ix_media_assets_property_id','media_assets',['property_id'])
    op.create_table('knowledge_documents', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('title',sa.String(255),nullable=False), sa.Column('category',sa.String(50),nullable=False,server_default='other'), sa.Column('filename',sa.String(255),nullable=False), sa.Column('source_path',sa.String(500)), sa.Column('version',sa.Integer(),nullable=False,server_default='1'), sa.Column('status',sa.String(20),nullable=False,server_default='indexed'), sa.Column('content_text',sa.Text(),nullable=False,server_default=''), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), sa.Column('updated_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk())
    op.create_index('ix_knowledge_documents_organization_id','knowledge_documents',['organization_id'])
    op.create_table('knowledge_chunks', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('document_id',sa.Integer(),nullable=False), sa.Column('chunk_index',sa.Integer(),nullable=False), sa.Column('content',sa.Text(),nullable=False), sa.Column('tokens_json',sa.JSON()), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk(), sa.ForeignKeyConstraint(['document_id'],['knowledge_documents.id'],ondelete='CASCADE'))
    op.create_index('ix_knowledge_chunks_organization_id','knowledge_chunks',['organization_id'])
    op.create_index('ix_knowledge_chunks_document_id','knowledge_chunks',['document_id'])
    op.create_table('marketing_campaigns', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('name',sa.String(180),nullable=False), sa.Column('objective',sa.String(80),nullable=False,server_default='lead_generation'), sa.Column('status',sa.String(30),nullable=False,server_default='draft'), sa.Column('channel',sa.String(40),nullable=False,server_default='meta'), sa.Column('budget_egp',sa.Integer()), sa.Column('duration_days',sa.Integer()), sa.Column('target_area',sa.String(120)), sa.Column('audience',sa.Text()), sa.Column('ai_plan_json',sa.JSON()), sa.Column('metrics_json',sa.JSON()), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), sa.Column('updated_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk())
    op.create_index('ix_marketing_campaigns_organization_id','marketing_campaigns',['organization_id'])
    op.create_table('marketing_contents', sa.Column('id',sa.Integer(),primary_key=True), sa.Column('organization_id',sa.Integer(),nullable=False), sa.Column('campaign_id',sa.Integer()), sa.Column('property_id',sa.Integer()), sa.Column('platform',sa.String(30),nullable=False), sa.Column('content_type',sa.String(30),nullable=False), sa.Column('title',sa.String(255)), sa.Column('body',sa.Text(),nullable=False), sa.Column('status',sa.String(20),nullable=False,server_default='draft'), sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.text('now()'),nullable=False), _org_fk(), sa.ForeignKeyConstraint(['campaign_id'],['marketing_campaigns.id'],ondelete='CASCADE'), sa.ForeignKeyConstraint(['property_id'],['properties.id'],ondelete='SET NULL'))
    op.create_index('ix_marketing_contents_organization_id','marketing_contents',['organization_id'])

def downgrade():
    for t in ['marketing_contents','marketing_campaigns','knowledge_chunks','knowledge_documents','media_assets','import_jobs','lead_source_connections']:
        op.drop_table(t)
