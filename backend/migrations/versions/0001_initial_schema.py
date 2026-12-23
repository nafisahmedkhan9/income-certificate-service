"""initial schema

Revision ID: 0001
Revises: 
"""

import sqlalchemy as sa
from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('applications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('reference_number', sa.Text(), nullable=False),
        sa.Column('applicant_name', sa.Text(), nullable=False),
        sa.Column('applicant_address', sa.Text(), nullable=False),
        sa.Column('village', sa.Text(), nullable=False),
        sa.Column('taluka', sa.Text(), nullable=False),
        sa.Column('district', sa.Text(), nullable=False),
        sa.Column('income_year', sa.Text(), nullable=False),
        sa.Column('annual_family_income', sa.Integer(), nullable=False),
        sa.Column('family_size', sa.Integer(), nullable=False),
        sa.Column('purpose', sa.Text(), nullable=False),
        sa.Column('purpose_details', sa.Text(), nullable=True),
        sa.Column('applicant_category', sa.Text(), nullable=False),
        sa.Column('applicant_is_minor', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('payment_reference', sa.Text(), nullable=True),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('submitted_at', sa.Text(), nullable=False),
        sa.Column('due_at', sa.Text(), nullable=False),
        sa.Column('decided_at', sa.Text(), nullable=True),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.Column('updated_at', sa.Text(), nullable=False),
        sa.CheckConstraint("(status IN ('approved','rejected')) = (decided_at IS NOT NULL)"),
        sa.CheckConstraint("applicant_category IN ('salaried','pensioner','landowner','self_employed','daily_wage','other')"),
        sa.CheckConstraint("income_year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'"),
        sa.CheckConstraint("purpose IN ('education','scholarship','medical','government_scheme','other')"),
        sa.CheckConstraint("status IN ('submitted','clerk_review','reviewer_review','final_review','returned','approved','rejected')"),
        sa.CheckConstraint('annual_family_income >= 0'),
        sa.CheckConstraint('applicant_is_minor IN (0,1)'),
        sa.CheckConstraint('family_size >= 1'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('reference_number')
    )
    op.create_index('ix_applications_due', 'applications', ['due_at'])
    op.create_index('ix_applications_place', 'applications', ['taluka', 'village'])
    op.create_index('ix_applications_status_due', 'applications', ['status', 'due_at'])
    op.create_index('ix_applications_submitted', 'applications', ['submitted_at'])

    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('name_mr', sa.Text(), nullable=True),
        sa.Column('email', sa.Text(collation='NOCASE'), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('role', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.CheckConstraint("role IN ('clerk','reviewer','officer')"),
        sa.CheckConstraint('is_active IN (0,1)'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )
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
        sa.CheckConstraint("language IN ('mr','en')"),
        sa.CheckConstraint("provider IN ('gemini','rules')"),
        sa.CheckConstraint("stage IN ('clerk_review','reviewer_review','final_review')"),
        sa.CheckConstraint('json_valid(response_json)'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['officer_id'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_ai_reviews_application', 'ai_reviews', ['application_id', 'id'])

    op.create_table('application_assignments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('assigned_to', sa.Integer(), nullable=False),
        sa.Column('assigned_by', sa.Integer(), nullable=False),
        sa.Column('assigned_at', sa.Text(), nullable=False),
        sa.Column('ended_at', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.CheckConstraint('(is_active = 1) = (ended_at IS NULL)'),
        sa.CheckConstraint('is_active IN (0,1)'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['assigned_by'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['assigned_to'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_assignments_officer', 'application_assignments', ['assigned_to', 'is_active'])
    op.create_index('ux_assignments_one_active', 'application_assignments', ['application_id'], unique=True, sqlite_where=sa.text('is_active = 1'))

    op.create_table('application_corrections',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('requested_by', sa.Integer(), nullable=False),
        sa.Column('returned_from', sa.Text(), nullable=False),
        sa.Column('correction_reason', sa.Text(), nullable=False),
        sa.Column('resubmitted_at', sa.Text(), nullable=True),
        sa.Column('resubmitted_by', sa.Integer(), nullable=True),
        sa.Column('resubmission_remarks', sa.Text(), nullable=True),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.CheckConstraint("resubmitted_at IS NULL OR length(trim(coalesce(resubmission_remarks,''))) > 0"),
        sa.CheckConstraint("returned_from IN ('clerk_review','reviewer_review','final_review')"),
        sa.CheckConstraint('(resubmitted_at IS NULL) = (resubmitted_by IS NULL)'),
        sa.CheckConstraint('length(trim(correction_reason)) > 0'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['requested_by'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['resubmitted_by'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_corrections_application', 'application_corrections', ['application_id'])
    op.create_index('ux_corrections_one_open', 'application_corrections', ['application_id'], unique=True, sqlite_where=sa.text('resubmitted_at IS NULL'))

    op.create_table('documents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('category', sa.Text(), nullable=False),
        sa.Column('document_type', sa.Text(), nullable=True),
        sa.Column('file_name', sa.Text(), nullable=True),
        sa.Column('stored_name', sa.Text(), nullable=True),
        sa.Column('mime_type', sa.Text(), nullable=True),
        sa.Column('size_bytes', sa.Integer(), nullable=True),
        sa.Column('is_current', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('verification_status', sa.Text(), server_default=sa.text("'pending'"), nullable=False),
        sa.Column('remarks', sa.Text(), nullable=True),
        sa.Column('uploaded_by', sa.Integer(), nullable=True),
        sa.Column('uploaded_at', sa.Text(), nullable=True),
        sa.Column('verified_by', sa.Integer(), nullable=True),
        sa.Column('verified_at', sa.Text(), nullable=True),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.CheckConstraint("category IN ('identity_proof','address_proof','income_proof','age_proof','self_declaration','additional')"),
        sa.CheckConstraint("verification_status <> 'verified' OR stored_name IS NOT NULL"),
        sa.CheckConstraint("verification_status = 'pending' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)"),
        sa.CheckConstraint("verification_status IN ('pending','verified','invalid','requires_clarification','not_applicable')"),
        sa.CheckConstraint("verification_status NOT IN ('invalid','requires_clarification','not_applicable') OR length(trim(coalesce(remarks,''))) > 0"),
        sa.CheckConstraint('(stored_name IS NULL) = (file_name IS NULL)'),
        sa.CheckConstraint('is_current IN (0,1)'),
        sa.CheckConstraint('stored_name IS NULL OR (document_type IS NOT NULL AND uploaded_at IS NOT NULL)'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['verified_by'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('stored_name')
    )
    op.create_index('ix_documents_application', 'documents', ['application_id', 'is_current'])

    op.create_table('family_members',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('relationship', sa.Text(), nullable=False),
        sa.Column('occupation', sa.Text(), nullable=True),
        sa.Column('annual_income', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('income_source', sa.Text(), nullable=True),
        sa.CheckConstraint("relationship IN ('self','spouse','father','mother','son','daughter','brother','sister','other')"),
        sa.CheckConstraint('annual_income >= 0'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_family_members_application', 'family_members', ['application_id'])

    op.create_table('system_settings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('setting_key', sa.Text(), nullable=False),
        sa.Column('setting_value', sa.Text(), nullable=False),
        sa.Column('updated_by', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.Text(), nullable=False),
        sa.CheckConstraint('json_valid(setting_value)'),
        sa.ForeignKeyConstraint(['updated_by'], ['users.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('setting_key')
    )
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
    op.create_table('workflow_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('category', sa.Text(), nullable=False),
        sa.Column('action', sa.Text(), nullable=False),
        sa.Column('actor_id', sa.Integer(), nullable=False),
        sa.Column('actor_name', sa.Text(), nullable=False),
        sa.Column('actor_role', sa.Text(), nullable=False),
        sa.Column('from_status', sa.Text(), nullable=True),
        sa.Column('to_status', sa.Text(), nullable=False),
        sa.Column('remarks', sa.Text(), nullable=True),
        sa.Column('correction_id', sa.Integer(), nullable=True),
        sa.Column('details_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.Text(), nullable=False),
        sa.CheckConstraint("category IN ('workflow','record','document','ai')"),
        sa.CheckConstraint("from_status IN ('submitted','clerk_review','reviewer_review','final_review','returned','resubmitted','approved','rejected')"),
        sa.CheckConstraint("to_status IN ('submitted','clerk_review','reviewer_review','final_review','returned','resubmitted','approved','rejected')"),
        sa.CheckConstraint('details_json IS NULL OR json_valid(details_json)'),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['correction_id'], ['application_corrections.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sqlite_autoincrement=True
    )
    op.create_index('ix_events_application', 'workflow_events', ['application_id', 'id'])

    # Audit history is append-only for every client, not only this application.
    for operation in ("UPDATE", "DELETE"):
        op.execute(
            f"CREATE TRIGGER trg_events_no_{operation.lower()} BEFORE {operation} ON workflow_events "
            "BEGIN SELECT RAISE(ABORT, 'workflow_events is append-only'); END"
        )


def downgrade() -> None:
    # Dropping a table also drops its indexes and triggers.
    op.drop_table('workflow_events')
    op.drop_table('ai_finding_feedback')
    op.drop_table('system_settings')
    op.drop_table('family_members')
    op.drop_table('documents')
    op.drop_table('application_corrections')
    op.drop_table('application_assignments')
    op.drop_table('ai_reviews')
    op.drop_table('users')
    op.drop_table('applications')
