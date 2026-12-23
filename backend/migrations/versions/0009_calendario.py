"""calendario"""

import sqlalchemy as sa
from alembic import op

revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('calendario',
    sa.Column('campanha_id', sa.String(length=36), nullable=False),
    sa.Column('estado', sa.JSON(), nullable=False),
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('criado_em', sa.DateTime(), nullable=False),
    sa.Column('atualizado_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['campanha_id'], ['campanha.id'], name=op.f('fk_calendario_campanha_id_campanha')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calendario')),
    sa.UniqueConstraint('campanha_id', name=op.f('uq_calendario_campanha_id'))
    )


def downgrade() -> None:
    op.drop_table('calendario')
