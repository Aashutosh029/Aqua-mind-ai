"""phase2_ssot_reference_tables

Revision ID: a8f29c1d0e34
Revises: 5edab702b8aa
Create Date: 2026-08-05 23:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a8f29c1d0e34'
down_revision: Union[str, Sequence[str], None] = '7c9dde63e168'

branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema to Phase 2 SSOT reference tables."""
    # 1. Add agronomic profile columns to crops table
    op.add_column('crops', sa.Column('optimal_temperature', sa.Float(), nullable=True))
    op.add_column('crops', sa.Column('optimal_humidity', sa.Float(), nullable=True))
    op.add_column('crops', sa.Column('optimal_ph', sa.Float(), nullable=True))
    op.add_column('crops', sa.Column('nitrogen_requirement', sa.Float(), nullable=True))
    op.add_column('crops', sa.Column('phosphorus_requirement', sa.Float(), nullable=True))
    op.add_column('crops', sa.Column('potassium_requirement', sa.Float(), nullable=True))
    
    # Create unique index on crop_name if not exists
    try:
        op.create_index(op.f('ix_crops_crop_name'), 'crops', ['crop_name'], unique=True)
    except Exception:
        pass

    # 2. Create district_rainfall_baselines table
    op.create_table(
        'district_rainfall_baselines',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('district_id', sa.Integer(), nullable=False),
        sa.Column('season', sa.String(length=50), nullable=False, server_default='Kharif'),
        sa.Column('baseline_rainfall_mm', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['district_id'], ['districts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_district_rainfall_baselines_district_id'), 'district_rainfall_baselines', ['district_id'], unique=False)

    # 3. Create region_crop_eligibility table
    op.create_table(
        'region_crop_eligibility',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('region_name', sa.String(length=100), nullable=False),
        sa.Column('crop_name', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('region_name', 'crop_name', name='uq_region_crop')
    )
    op.create_index(op.f('ix_region_crop_eligibility_region_name'), 'region_crop_eligibility', ['region_name'], unique=False)
    op.create_index(op.f('ix_region_crop_eligibility_crop_name'), 'region_crop_eligibility', ['crop_name'], unique=False)

    # 4. Create agro_climatic_zones table
    op.create_table(
        'agro_climatic_zones',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('zone_code', sa.String(length=50), nullable=False),
        sa.Column('zone_name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_agro_climatic_zones_zone_code'), 'agro_climatic_zones', ['zone_code'], unique=True)


def downgrade() -> None:
    """Reversible downgrade schema."""
    op.drop_index(op.f('ix_agro_climatic_zones_zone_code'), table_name='agro_climatic_zones')
    op.drop_table('agro_climatic_zones')

    op.drop_index(op.f('ix_region_crop_eligibility_crop_name'), table_name='region_crop_eligibility')
    op.drop_index(op.f('ix_region_crop_eligibility_region_name'), table_name='region_crop_eligibility')
    op.drop_table('region_crop_eligibility')

    op.drop_index(op.f('ix_district_rainfall_baselines_district_id'), table_name='district_rainfall_baselines')
    op.drop_table('district_rainfall_baselines')

    try:
        op.drop_index(op.f('ix_crops_crop_name'), table_name='crops')
    except Exception:
        pass

    op.drop_column('crops', 'potassium_requirement')
    op.drop_column('crops', 'phosphorus_requirement')
    op.drop_column('crops', 'nitrogen_requirement')
    op.drop_column('crops', 'optimal_ph')
    op.drop_column('crops', 'optimal_humidity')
    op.drop_column('crops', 'optimal_temperature')
