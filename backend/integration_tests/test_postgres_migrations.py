from sqlalchemy import inspect, text

from app.core.database import engine
from app.main import app


def test_postgis_extension_is_enabled():
    with engine.connect() as connection:
        extensions = set(connection.execute(text("SELECT extname FROM pg_extension")).scalars())
    assert "postgis" in extensions


def test_all_finance_migrations_are_applied():
    with engine.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert revision == "0012_resource_scope_constraints"


def test_finance_schema_and_immutability_triggers_exist():
    with engine.connect() as connection:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        assert {
            "finance_accounts",
            "accounting_periods",
            "journal_entries",
            "journal_lines",
            "trade_invoices",
            "settlement_batches",
            "settlement_lines",
            "finance_payments",
            "bank_reconciliation_lines",
        }.issubset(tables)
        triggers = set(
            connection.execute(
                text(
                    "SELECT tgname FROM pg_trigger "
                    "WHERE NOT tgisinternal AND tgname IN "
                    "('trg_journal_entries_immutable', 'trg_journal_lines_immutable')"
                )
            ).scalars()
        )
    assert triggers == {"trg_journal_entries_immutable", "trg_journal_lines_immutable"}


def test_finance_report_routes_are_registered():
    paths = set(app.openapi()["paths"])
    prefix = "/api/v1/organizations/{organization_id}/finance/reports"
    assert f"{prefix}/dashboard" in paths
    assert f"{prefix}/trial-balance" in paths
    assert f"{prefix}/profit-loss" in paths
    assert f"{prefix}/daily-commission" in paths
    assert f"{prefix}/settlements" in paths
    assert f"{prefix}/counterparties/{{counterparty_id}}/statement" in paths


def test_trade_resource_scope_composite_constraints_exist():
    with engine.connect() as connection:
        inspector = inspect(connection)
        order_uniques = {
            tuple(item["column_names"])
            for item in inspector.get_unique_constraints("trade_orders")
        }
        shipment_uniques = {
            tuple(item["column_names"])
            for item in inspector.get_unique_constraints("market_shipments")
        }
        ticket_fks = {
            item["name"]: (
                tuple(item["constrained_columns"]),
                item["referred_table"],
                tuple(item["referred_columns"]),
            )
            for item in inspector.get_foreign_keys("weigh_tickets")
        }

    assert ("market_id", "id") in order_uniques
    assert ("order_id", "id") in shipment_uniques
    assert ticket_fks["fk_weigh_tickets_market_order"] == (
        ("market_id", "order_id"),
        "trade_orders",
        ("market_id", "id"),
    )
    assert ticket_fks["fk_weigh_tickets_order_shipment"] == (
        ("order_id", "shipment_id"),
        "market_shipments",
        ("order_id", "id"),
    )
