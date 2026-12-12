
"""Trade invoices, settlement batches, payment records and bank reconciliation."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0011_trade_settlements"
down_revision = "0010_finance_ledger"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("journal_lines", sa.Column("counterparty_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True))
    op.create_index("ix_journal_lines_counterparty", "journal_lines", ["counterparty_organization_id"])
    op.create_table(
        "market_commission_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("market_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("commission_basis_points", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("updated_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("market_id", name="uq_market_commission_rule_market"),
        sa.CheckConstraint("commission_basis_points >= 0 and commission_basis_points < 10000", name="ck_commission_basis_points"),
    )
    op.create_table(
        "trade_invoices",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("market_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_orders.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("buyer_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("seller_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("invoice_number", sa.String(40), nullable=False),
        sa.Column("gross_amount_irr", sa.Numeric(20,0), nullable=False),
        sa.Column("commission_irr", sa.Numeric(20,0), nullable=False),
        sa.Column("net_payable_irr", sa.Numeric(20,0), nullable=False),
        sa.Column("paid_amount_irr", sa.Numeric(20,0), nullable=False, server_default="0"),
        sa.Column("seller_paid_amount_irr", sa.Numeric(20,0), nullable=False, server_default="0"),
        sa.Column("seller_reserved_amount_irr", sa.Numeric(20,0), nullable=False, server_default="0"),
        sa.Column("commission_basis_points", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="unpaid"),
        sa.Column("journal_entry_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("order_id", "seller_organization_id", name="uq_invoice_order_seller"),
        sa.UniqueConstraint("invoice_number", name="uq_trade_invoice_number"),
        sa.CheckConstraint("gross_amount_irr > 0 and commission_irr >= 0 and net_payable_irr >= 0", name="ck_invoice_amounts_nonnegative"),
        sa.CheckConstraint("gross_amount_irr = commission_irr + net_payable_irr", name="ck_invoice_amounts_balanced"),
        sa.CheckConstraint("paid_amount_irr >= 0 and paid_amount_irr <= gross_amount_irr", name="ck_invoice_paid_range"),
        sa.CheckConstraint("seller_paid_amount_irr >= 0 and seller_reserved_amount_irr >= 0 and seller_paid_amount_irr + seller_reserved_amount_irr <= net_payable_irr", name="ck_invoice_seller_settlement_range"),
        sa.CheckConstraint("status in ('unpaid','partially_paid','paid')", name="ck_invoice_status"),
    )
    op.create_index("ix_trade_invoices_buyer_status", "trade_invoices", ["buyer_organization_id", "status"])
    op.create_index("ix_trade_invoices_seller_status", "trade_invoices", ["seller_organization_id", "status"])
    op.create_table(
        "settlement_batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("seller_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("batch_number", sa.String(40), nullable=False),
        sa.Column("total_amount_irr", sa.Numeric(20,0), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "batch_number", name="uq_settlement_org_batch"),
        sa.CheckConstraint("total_amount_irr > 0", name="ck_settlement_total_positive"),
        sa.CheckConstraint("status in ('pending','paid','cancelled')", name="ck_settlement_status"),
    )
    op.create_index("ix_settlement_batches_seller_status", "settlement_batches", ["seller_organization_id", "status"])
    op.create_table(
        "settlement_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("settlement_batch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("settlement_batches.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_invoices.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount_irr", sa.Numeric(20,0), nullable=False),
        sa.UniqueConstraint("settlement_batch_id", "invoice_id", name="uq_settlement_invoice"),
    )
    op.create_table(
        "finance_payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("counterparty_organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("invoice_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("trade_invoices.id", ondelete="RESTRICT")),
        sa.Column("settlement_batch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("settlement_batches.id", ondelete="RESTRICT")),
        sa.Column("direction", sa.String(12), nullable=False),
        sa.Column("amount_irr", sa.Numeric(20,0), nullable=False),
        sa.Column("method", sa.String(30), nullable=False),
        sa.Column("reference", sa.String(120), nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="confirmed"),
        sa.Column("journal_entry_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "idempotency_key", name="uq_finance_payment_idempotency"),
        sa.CheckConstraint("direction in ('inbound','outbound')", name="ck_finance_payment_direction"),
        sa.CheckConstraint("amount_irr > 0", name="ck_finance_payment_amount_positive"),
        sa.CheckConstraint("status in ('confirmed','reversed')", name="ck_finance_payment_status"),
    )
    op.create_index("ix_finance_payments_counterparty_date", "finance_payments", ["counterparty_organization_id", "created_at"])
    op.create_table(
        "bank_reconciliation_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("finance_payments.id", ondelete="RESTRICT")),
        sa.Column("statement_reference", sa.String(120), nullable=False),
        sa.Column("statement_date", sa.Date(), nullable=False),
        sa.Column("amount_irr", sa.Numeric(20,0), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="unmatched"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "statement_reference", name="uq_bank_recon_reference"),
        sa.CheckConstraint("amount_irr <> 0", name="ck_bank_recon_nonzero"),
        sa.CheckConstraint("status in ('matched','unmatched')", name="ck_bank_recon_status"),
    )
    op.create_index("ix_bank_recon_org_date", "bank_reconciliation_lines", ["organization_id", "statement_date"])
    permissions = [
        ("finance.settlements.manage", "Manage trade invoices and seller settlements"),
        ("finance.invoices.read", "View organization trade invoices"),
        ("finance.payments.manage", "Record buyer payments"),
        ("finance.reconciliation.manage", "Reconcile bank statement lines"),
    ]
    for code, description in permissions:
        op.execute(sa.text("INSERT INTO permissions (id, code, description) VALUES (gen_random_uuid(), :code, :description) ON CONFLICT (code) DO NOTHING").bindparams(code=code, description=description))
    op.execute(sa.text("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id FROM roles r CROSS JOIN permissions p
        WHERE r.code = 'owner' AND p.code LIKE 'finance.%'
        ON CONFLICT DO NOTHING
    """))


def downgrade() -> None:
    op.execute("DELETE FROM role_permissions WHERE permission_id IN (SELECT id FROM permissions WHERE code LIKE 'finance.%')")
    op.execute("DELETE FROM permissions WHERE code LIKE 'finance.%'")
    op.drop_index("ix_bank_recon_org_date", table_name="bank_reconciliation_lines")
    op.drop_table("bank_reconciliation_lines")
    op.drop_index("ix_finance_payments_counterparty_date", table_name="finance_payments")
    op.drop_table("finance_payments")
    op.drop_table("settlement_lines")
    op.drop_index("ix_settlement_batches_seller_status", table_name="settlement_batches")
    op.drop_table("settlement_batches")
    op.drop_index("ix_trade_invoices_seller_status", table_name="trade_invoices")
    op.drop_index("ix_trade_invoices_buyer_status", table_name="trade_invoices")
    op.drop_table("trade_invoices")
    op.drop_table("market_commission_rules")
    op.drop_index("ix_journal_lines_counterparty", table_name="journal_lines")
    op.drop_column("journal_lines", "counterparty_organization_id")
