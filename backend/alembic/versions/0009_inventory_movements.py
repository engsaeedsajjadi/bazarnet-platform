from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0009_inventory_movements"
down_revision = "0008_weigh_ticket_shipment"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "inventory_movements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("market_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("produce_lot_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("produce_lots.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_orders.id", ondelete="SET NULL")),
        sa.Column("movement_type", sa.String(20), nullable=False),
        sa.Column("quantity_kg", sa.Numeric(14, 3), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("movement_type in ('inbound','reserve','release','fulfill')", name="ck_inventory_movement_type"),
        sa.CheckConstraint("quantity_kg > 0", name="ck_inventory_movement_quantity_positive"),
    )
    op.create_index("ix_inventory_movements_market_created", "inventory_movements", ["market_id", "created_at"])
    op.create_index("ix_inventory_movements_lot_created", "inventory_movements", ["produce_lot_id", "created_at"])
    op.create_index("ix_inventory_movements_order", "inventory_movements", ["order_id"])

def downgrade() -> None:
    op.drop_index("ix_inventory_movements_order", table_name="inventory_movements")
    op.drop_index("ix_inventory_movements_lot_created", table_name="inventory_movements")
    op.drop_index("ix_inventory_movements_market_created", table_name="inventory_movements")
    op.drop_table("inventory_movements")
