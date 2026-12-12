"""Enforce market/order/shipment consistency for weigh tickets.

The migration checks existing rows before adding constraints so a legacy
cross-resource reference is reported explicitly instead of being silently
accepted or causing an opaque DDL failure.
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_resource_scope_constraints"
down_revision = "0011_trade_settlements"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    cross_market_tickets = bind.execute(sa.text("""
        SELECT count(*)
        FROM weigh_tickets wt
        JOIN trade_orders o ON o.id = wt.order_id
        WHERE wt.market_id <> o.market_id
    """)).scalar_one()
    if cross_market_tickets:
        raise RuntimeError(
            f"Cannot apply resource-scope constraints: {cross_market_tickets} "
            "weigh ticket(s) reference an order from another market"
        )

    cross_order_shipments = bind.execute(sa.text("""
        SELECT count(*)
        FROM weigh_tickets wt
        JOIN market_shipments s ON s.id = wt.shipment_id
        WHERE wt.shipment_id IS NOT NULL AND s.order_id <> wt.order_id
    """)).scalar_one()
    if cross_order_shipments:
        raise RuntimeError(
            f"Cannot apply resource-scope constraints: {cross_order_shipments} "
            "weigh ticket(s) reference a shipment belonging to another order"
        )

    op.create_unique_constraint(
        "uq_trade_orders_market_id_id",
        "trade_orders",
        ["market_id", "id"],
    )
    op.create_unique_constraint(
        "uq_market_shipments_order_id_id",
        "market_shipments",
        ["order_id", "id"],
    )
    op.create_foreign_key(
        "fk_weigh_tickets_market_order",
        "weigh_tickets",
        "trade_orders",
        ["market_id", "order_id"],
        ["market_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_weigh_tickets_order_shipment",
        "weigh_tickets",
        "market_shipments",
        ["order_id", "shipment_id"],
        ["order_id", "id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_weigh_tickets_order_shipment",
        "weigh_tickets",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_weigh_tickets_market_order",
        "weigh_tickets",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_market_shipments_order_id_id",
        "market_shipments",
        type_="unique",
    )
    op.drop_constraint(
        "uq_trade_orders_market_id_id",
        "trade_orders",
        type_="unique",
    )
