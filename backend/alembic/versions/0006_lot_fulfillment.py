from alembic import op
import sqlalchemy as sa

revision = "0006_lot_fulfillment"
down_revision = "0005_trade_permissions"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("produce_lots", sa.Column("fulfilled_kg", sa.Numeric(14, 3), nullable=False, server_default="0"))
    op.drop_constraint("ck_lot_reserved_range", "produce_lots", type_="check")
    op.create_check_constraint("ck_lot_allocated_range", "produce_lots", "reserved_kg >= 0 and fulfilled_kg >= 0 and reserved_kg + fulfilled_kg <= quantity_kg")

def downgrade() -> None:
    op.drop_constraint("ck_lot_allocated_range", "produce_lots", type_="check")
    op.create_check_constraint("ck_lot_reserved_range", "produce_lots", "reserved_kg >= 0 and reserved_kg <= quantity_kg")
    op.drop_column("produce_lots", "fulfilled_kg")
