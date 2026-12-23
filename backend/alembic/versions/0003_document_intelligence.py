"""document intelligence metadata

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def _columns(table: str) -> set[str]:
    return {c['name'] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade():
    cols = _columns('document_analyses')
    if 'document_type' not in cols:
        op.add_column('document_analyses', sa.Column('document_type', sa.String(length=60), nullable=True))
        op.create_index('ix_document_analyses_document_type', 'document_analyses', ['document_type'])
    if 'document_type_label' not in cols:
        op.add_column('document_analyses', sa.Column('document_type_label', sa.String(length=120), nullable=True))
    if 'unknown_candidates' not in cols:
        op.add_column('document_analyses', sa.Column('unknown_candidates', sa.JSON(), nullable=True))
        op.execute("UPDATE document_analyses SET unknown_candidates = '[]' WHERE unknown_candidates IS NULL")


def downgrade():
    cols = _columns('document_analyses')
    if 'unknown_candidates' in cols:
        op.drop_column('document_analyses', 'unknown_candidates')
    if 'document_type_label' in cols:
        op.drop_column('document_analyses', 'document_type_label')
    if 'document_type' in cols:
        try:
            op.drop_index('ix_document_analyses_document_type', table_name='document_analyses')
        except Exception:
            pass
        op.drop_column('document_analyses', 'document_type')
