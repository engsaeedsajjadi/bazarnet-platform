from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_trade_workflow"
down_revision = "0003_seed_permissions"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "produce_lots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("market_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("seller_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("product_name", sa.String(160), nullable=False),
        sa.Column("grade", sa.String(40)),
        sa.Column("origin", sa.String(120)),
        sa.Column("harvest_date", sa.Date()),
        sa.Column("quantity_kg", sa.Numeric(14, 3), nullable=False),
        sa.Column("reserved_kg", sa.Numeric(14, 3), nullable=False, server_default="0"),
        sa.Column("unit_price_irr", sa.Numeric(18, 0), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="published"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("quantity_kg > 0", name="ck_lot_quantity_positive"),
        sa.CheckConstraint("reserved_kg >= 0 and reserved_kg <= quantity_kg", name="ck_lot_reserved_range"),
        sa.CheckConstraint("unit_price_irr >= 0", name="ck_lot_price_nonnegative"),
        sa.CheckConstraint("status in ('draft','published','sold_out','withdrawn')", name="ck_lot_status"),
    )
    op.create_index("ix_lots_market_status_created", "produce_lots", ["market_id", "status", "created_at"])
    op.create_table(
        "trade_orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("market_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("buyer_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("order_number", sa.String(32), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("total_amount_irr", sa.Numeric(20, 0), nullable=False, server_default="0"),
        sa.Column("idempotency_key", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("buyer_organization_id", "idempotency_key", name="uq_order_buyer_idempotency"),
        sa.CheckConstraint("status in ('pending','confirmed','cancelled','completed')", name="ck_order_status"),
        sa.CheckConstraint("total_amount_irr >= 0", name="ck_order_total_nonnegative"),
    )
    op.create_index("ix_orders_market_status_created", "trade_orders", ["market_id", "status", "created_at"])
    op.create_table(
        "trade_order_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("produce_lot_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("produce_lots.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("seller_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("product_name_snapshot", sa.String(160), nullable=False),
        sa.Column("quantity_kg", sa.Numeric(14, 3), nullable=False),
        sa.Column("unit_price_irr", sa.Numeric(18, 0), nullable=False),
        sa.Column("line_total_irr", sa.Numeric(20, 0), nullable=False),
        sa.CheckConstraint("quantity_kg > 0", name="ck_order_line_quantity_positive"),
        sa.CheckConstraint("unit_price_irr >= 0 and line_total_irr >= 0", name="ck_order_line_amounts_nonnegative"),
    )
    op.create_table(
        "weigh_tickets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("market_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_orders.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("ticket_number", sa.String(32), nullable=False, unique=True),
        sa.Column("vehicle_plate", sa.String(24), nullable=False),
        sa.Column("gross_kg", sa.Numeric(14, 3), nullable=False),
        sa.Column("tare_kg", sa.Numeric(14, 3), nullable=False),
        sa.Column("net_kg", sa.Numeric(14, 3), nullable=False),
        sa.Column("capture_method", sa.String(20), nullable=False, server_default="manual"),
        sa.Column("device_reference", sa.String(120)),
        sa.Column("operator_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("gross_kg > 0 and tare_kg >= 0 and net_kg > 0", name="ck_weigh_positive_weights"),
        sa.CheckConstraint("gross_kg - tare_kg = net_kg", name="ck_weigh_net_consistent"),
        sa.CheckConstraint("capture_method in ('manual','device')", name="ck_weigh_capture_method"),
    )
    op.create_index("ix_weigh_tickets_market_captured", "weigh_tickets", ["market_id", "captured_at"])

def downgrade() -> None:
    op.drop_index("ix_weigh_tickets_market_captured", table_name="weigh_tickets")
    op.drop_table("weigh_tickets")
    op.drop_table("trade_order_lines")
    op.drop_index("ix_orders_market_status_created", table_name="trade_orders")
    op.drop_table("trade_orders")
    op.drop_index("ix_lots_market_status_created", table_name="produce_lots")
    op.drop_table("produce_lots")
