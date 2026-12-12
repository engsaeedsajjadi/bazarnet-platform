from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_shipments"
down_revision = "0006_lot_fulfillment"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "market_shipments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_orders.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("logistics_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("shipment_number", sa.String(32), nullable=False, unique=True),
        sa.Column("vehicle_plate", sa.String(24), nullable=False),
        sa.Column("driver_name", sa.String(160)),
        sa.Column("driver_phone", sa.String(24)),
        sa.Column("status", sa.String(20), nullable=False, server_default="planned"),
        sa.Column("planned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dispatched_at", sa.DateTime(timezone=True)),
        sa.Column("delivered_at", sa.DateTime(timezone=True)),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status in ('planned','loading','in_transit','delivered','cancelled')", name="ck_shipment_status"),
    )
    op.create_index("ix_shipments_order_status", "market_shipments", ["order_id", "status"])

def downgrade() -> None:
    op.drop_index("ix_shipments_order_status", table_name="market_shipments")
    op.drop_table("market_shipments")
