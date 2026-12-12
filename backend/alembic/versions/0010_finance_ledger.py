"""Finance ledger foundation: accounts, periods and immutable posted journals."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0010_finance_ledger"
down_revision = "0009_inventory_movements"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "finance_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("account_type", sa.String(20), nullable=False),
        sa.Column("normal_balance", sa.String(10), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "code", name="uq_finance_accounts_org_code"),
        sa.CheckConstraint("account_type in ('asset','liability','equity','revenue','expense')", name="ck_finance_account_type"),
        sa.CheckConstraint("normal_balance in ('debit','credit')", name="ck_finance_account_normal_balance"),
    )
    op.create_index("ix_finance_accounts_org_active", "finance_accounts", ["organization_id", "is_active"])
    op.create_table(
        "accounting_periods",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(32), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="open"),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.Column("closed_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "code", name="uq_accounting_period_org_code"),
        sa.CheckConstraint("ends_on >= starts_on", name="ck_accounting_period_dates"),
        sa.CheckConstraint("status in ('open','closed')", name="ck_accounting_period_status"),
    )
    op.create_index("ix_accounting_period_org_dates", "accounting_periods", ["organization_id", "starts_on", "ends_on"])
    op.create_table(
        "journal_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("accounting_period_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("accounting_periods.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("entry_number", sa.String(40), nullable=False),
        sa.Column("accounting_date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="IRR"),
        sa.Column("status", sa.String(12), nullable=False, server_default="posted"),
        sa.Column("idempotency_key", sa.String(100), nullable=False),
        sa.Column("reversal_of_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("journal_entries.id", ondelete="RESTRICT"), unique=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "entry_number", name="uq_journal_org_number"),
        sa.UniqueConstraint("organization_id", "idempotency_key", name="uq_journal_org_idempotency"),
        sa.CheckConstraint("status = 'posted'", name="ck_journal_entries_posted_only"),
        sa.CheckConstraint("currency = 'IRR'", name="ck_journal_entries_currency_irr"),
    )
    op.create_index("ix_journal_entries_org_date", "journal_entries", ["organization_id", "accounting_date"])
    op.create_index("ix_journal_entries_period", "journal_entries", ["accounting_period_id"])
    op.create_table(
        "journal_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("journal_entry_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("finance_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("description", sa.String(255)),
        sa.Column("debit_irr", sa.Numeric(20, 0), nullable=False, server_default="0"),
        sa.Column("credit_irr", sa.Numeric(20, 0), nullable=False, server_default="0"),
        sa.CheckConstraint("debit_irr >= 0 and credit_irr >= 0", name="ck_journal_line_nonnegative"),
        sa.CheckConstraint("(debit_irr > 0 and credit_irr = 0) or (credit_irr > 0 and debit_irr = 0)", name="ck_journal_line_one_side"),
    )
    op.create_index("ix_journal_lines_account", "journal_lines", ["account_id"])
    # Posted journals are append-only at the database boundary as well as in the API.
    op.execute("""
        CREATE FUNCTION bazarnet_reject_posted_ledger_mutation() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'Posted ledger records are immutable; create a reversal journal';
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("CREATE TRIGGER trg_journal_entries_immutable BEFORE UPDATE OR DELETE ON journal_entries FOR EACH ROW EXECUTE FUNCTION bazarnet_reject_posted_ledger_mutation()")
    op.execute("CREATE TRIGGER trg_journal_lines_immutable BEFORE UPDATE OR DELETE ON journal_lines FOR EACH ROW EXECUTE FUNCTION bazarnet_reject_posted_ledger_mutation()")
    op.execute("""
        INSERT INTO permissions (id, code, description) VALUES
        (gen_random_uuid(), 'finance.accounts.read', 'View financial accounts'),
        (gen_random_uuid(), 'finance.accounts.manage', 'Manage financial accounts'),
        (gen_random_uuid(), 'finance.periods.manage', 'Manage accounting periods'),
        (gen_random_uuid(), 'finance.journals.read', 'View posted journal entries'),
        (gen_random_uuid(), 'finance.journals.post', 'Post and reverse journal entries')
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_journal_lines_immutable ON journal_lines")
    op.execute("DROP TRIGGER IF EXISTS trg_journal_entries_immutable ON journal_entries")
    op.execute("DROP FUNCTION IF EXISTS bazarnet_reject_posted_ledger_mutation()")
    op.execute("DELETE FROM role_permissions WHERE permission_id IN (SELECT id FROM permissions WHERE code LIKE 'finance.%')")
    op.execute("DELETE FROM permissions WHERE code LIKE 'finance.%'")
    op.drop_index("ix_journal_lines_account", table_name="journal_lines")
    op.drop_table("journal_lines")
    op.drop_index("ix_journal_entries_period", table_name="journal_entries")
    op.drop_index("ix_journal_entries_org_date", table_name="journal_entries")
    op.drop_table("journal_entries")
    op.drop_index("ix_accounting_period_org_dates", table_name="accounting_periods")
    op.drop_table("accounting_periods")
    op.drop_index("ix_finance_accounts_org_active", table_name="finance_accounts")
    op.drop_table("finance_accounts")
