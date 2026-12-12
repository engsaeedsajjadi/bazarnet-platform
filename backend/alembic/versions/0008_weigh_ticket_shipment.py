from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_weigh_ticket_shipment"
down_revision = "0007_shipments"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("weigh_tickets", sa.Column("shipment_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_weigh_tickets_shipment_id_market_shipments", "weigh_tickets", "market_shipments", ["shipment_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_weigh_tickets_shipment", "weigh_tickets", ["shipment_id"])

def downgrade() -> None:
    op.drop_index("ix_weigh_tickets_shipment", table_name="weigh_tickets")
    op.drop_constraint("fk_weigh_tickets_shipment_id_market_shipments", "weigh_tickets", type_="foreignkey")
    op.drop_column("weigh_tickets", "shipment_id")
