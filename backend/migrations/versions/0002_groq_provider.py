"""name Groq as the AI provider

The AI tables were created in advance and never used before this revision, so they are rebuilt
instead of copied: SQLite cannot change a CHECK constraint in place.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def _rebuild(provider: str) -> None:
    op.drop_table('ai_finding_feedback')
    op.drop_table('ai_reviews')
    op.create_table('ai_reviews',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('officer_id', sa.Integer(), nullable=False),
        sa.Column('stage', sa.Text(), nullable=False),
        sa.Column('language', sa.Text(), nullable=False),
        sa.Column('provider', sa.Text(), nullable=False),
        sa.Column('model', sa.Text(), nullable=True),
        sa.Column('fallback_reason', sa.Text(), nullable=True),
        sa.Column('application_version', sa.Integer(), nullable=False),
        sa.Column('request_summary', sa.Text(), nullable=False),
        sa.Column('response_json', sa.Text(), nullable=False),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.CheckConstraint("stage IN ('clerk_review','reviewer_review','final_review')"),
        sa.CheckConstraint("language IN ('mr','en')"),
        sa.CheckConstraint(f"provider IN ('{provider}','rules')"),
        sa.CheckConstraint('json_valid(response_json)'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['officer_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_ai_reviews_application', 'ai_reviews', ['application_id', 'id'])
    op.create_table('ai_finding_feedback',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ai_review_id', sa.Integer(), nullable=False),
        sa.Column('finding_id', sa.Text(), nullable=False),
        sa.Column('officer_id', sa.Integer(), nullable=False),
        sa.Column('decision', sa.Text(), nullable=False),
        sa.Column('remarks', sa.Text(), nullable=True),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.CheckConstraint("decision IN ('accepted','ignored','overridden')"),
        sa.ForeignKeyConstraint(['ai_review_id'], ['ai_reviews.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['officer_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ai_review_id', 'finding_id')
    )


def upgrade() -> None:
    _rebuild('groq')


def downgrade() -> None:
    _rebuild('gemini')
