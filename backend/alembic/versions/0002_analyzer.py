"""personal analyzer workflow

Revision ID: 0002
Revises: 0001

The original 0001 migration in this bachelor project intentionally calls
Base.metadata.create_all(). Therefore a *fresh* database may already contain
newer model columns when 0001 runs. This migration is defensive: it adds only
objects that are absent, while still upgrading an existing v1 database safely.
"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def _columns(table: str) -> set[str]:
    return {c['name'] for c in sa.inspect(op.get_bind()).get_columns(table)}


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade():
    cols = _columns('lab_indicator_definitions')
    if 'aliases' not in cols:
        op.add_column('lab_indicator_definitions', sa.Column('aliases', sa.JSON(), nullable=True))
    if 'marked_low' not in cols:
        op.add_column('lab_indicator_definitions', sa.Column('marked_low', sa.Float(), nullable=True))
    if 'marked_high' not in cols:
        op.add_column('lab_indicator_definitions', sa.Column('marked_high', sa.Float(), nullable=True))

    cols = _columns('lab_tests')
    if 'source_document_id' not in cols:
        op.add_column('lab_tests', sa.Column('source_document_id', sa.Integer(), nullable=True))
        op.create_index('ix_lab_tests_source_document_id', 'lab_tests', ['source_document_id'])
        op.create_foreign_key('fk_lab_tests_source_document_id', 'lab_tests', 'documents', ['source_document_id'], ['id'], ondelete='SET NULL')

    cols = _columns('vital_measurements')
    if 'source_document_id' not in cols:
        op.add_column('vital_measurements', sa.Column('source_document_id', sa.Integer(), nullable=True))
        op.create_index('ix_vital_measurements_source_document_id', 'vital_measurements', ['source_document_id'])
        op.create_foreign_key('fk_vital_measurements_source_document_id', 'vital_measurements', 'documents', ['source_document_id'], ['id'], ondelete='SET NULL')

    tables = _tables()
    if 'document_analyses' not in tables:
        op.create_table(
            'document_analyses',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('document_id', sa.Integer(), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False),
            sa.Column('status', sa.String(length=30), nullable=False, server_default='pending'),
            sa.Column('report_title', sa.String(length=255), nullable=True),
            sa.Column('lab_name', sa.String(length=255), nullable=True),
            sa.Column('collected_at', sa.DateTime(), nullable=True),
            sa.Column('lab_candidates', sa.JSON(), nullable=True),
            sa.Column('vital_candidates', sa.JSON(), nullable=True),
            sa.Column('warnings_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('imported_lab_test_id', sa.Integer(), sa.ForeignKey('lab_tests.id', ondelete='SET NULL'), nullable=True),
            sa.Column('imported_vital_id', sa.Integer(), sa.ForeignKey('vital_measurements.id', ondelete='SET NULL'), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), nullable=False),
            sa.UniqueConstraint('document_id'),
        )
        op.create_index('ix_document_analyses_document_id', 'document_analyses', ['document_id'], unique=True)
        op.create_index('ix_document_analyses_status', 'document_analyses', ['status'])

    if 'alerts' not in _tables():
        op.create_table(
            'alerts',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
            sa.Column('kind', sa.String(length=40), nullable=False),
            sa.Column('severity', sa.String(length=30), nullable=False),
            sa.Column('title', sa.String(length=255), nullable=False),
            sa.Column('message', sa.Text(), nullable=False),
            sa.Column('source_type', sa.String(length=50), nullable=True),
            sa.Column('source_id', sa.Integer(), nullable=True),
            sa.Column('indicator_id', sa.Integer(), sa.ForeignKey('lab_indicator_definitions.id', ondelete='SET NULL'), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('read_at', sa.DateTime(), nullable=True),
        )
        op.create_index('ix_alerts_user_id', 'alerts', ['user_id'])
        op.create_index('ix_alerts_kind', 'alerts', ['kind'])
        op.create_index('ix_alerts_severity', 'alerts', ['severity'])
        op.create_index('ix_alerts_source_id', 'alerts', ['source_id'])
        op.create_index('ix_alerts_indicator_id', 'alerts', ['indicator_id'])
        op.create_index('ix_alerts_created_at', 'alerts', ['created_at'])
        op.create_index('ix_alerts_read_at', 'alerts', ['read_at'])

    # Existing v1 rows receive an empty alias list. On a fresh v2 schema the JSON
    # default may already have populated it, so update only NULL rows.
    op.execute("UPDATE lab_indicator_definitions SET aliases = '[]' WHERE aliases IS NULL")


def downgrade():
    # Downgrade is primarily for development. Drop only v2 objects if present.
    tables = _tables()
    if 'alerts' in tables:
        op.drop_table('alerts')
    if 'document_analyses' in tables:
        op.drop_table('document_analyses')

    cols = _columns('vital_measurements')
    if 'source_document_id' in cols:
        try:
            op.drop_constraint('fk_vital_measurements_source_document_id', 'vital_measurements', type_='foreignkey')
        except Exception:
            pass
        try:
            op.drop_index('ix_vital_measurements_source_document_id', table_name='vital_measurements')
        except Exception:
            pass
        op.drop_column('vital_measurements', 'source_document_id')

    cols = _columns('lab_tests')
    if 'source_document_id' in cols:
        try:
            op.drop_constraint('fk_lab_tests_source_document_id', 'lab_tests', type_='foreignkey')
        except Exception:
            pass
        try:
            op.drop_index('ix_lab_tests_source_document_id', table_name='lab_tests')
        except Exception:
            pass
        op.drop_column('lab_tests', 'source_document_id')

    cols = _columns('lab_indicator_definitions')
    for name in ('marked_high', 'marked_low', 'aliases'):
        if name in cols:
            op.drop_column('lab_indicator_definitions', name)
