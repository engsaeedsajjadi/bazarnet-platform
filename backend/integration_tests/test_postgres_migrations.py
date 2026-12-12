from datetime import UTC, datetime
import uuid

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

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


def test_postgres_rejects_cross_market_order_and_cross_order_shipment_tickets():
    operator_id = uuid.uuid4()
    buyer_id = uuid.uuid4()
    logistics_id = uuid.uuid4()
    market_a_id, market_b_id = uuid.uuid4(), uuid.uuid4()
    order_a_id, order_b_id = uuid.uuid4(), uuid.uuid4()
    shipment_b_id = uuid.uuid4()
    now = datetime.now(UTC)

    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(
                text("""
                    INSERT INTO organizations (id, name, slug, organization_type)
                    VALUES
                        (:operator_id, 'Scope Test Operator', :operator_slug, 'market_operator'),
                        (:buyer_id, 'Scope Test Buyer', :buyer_slug, 'buyer'),
                        (:logistics_id, 'Scope Test Logistics', :logistics_slug, 'logistics')
                """),
                {
                    "operator_id": operator_id,
                    "operator_slug": f"scope-operator-{operator_id.hex}",
                    "buyer_id": buyer_id,
                    "buyer_slug": f"scope-buyer-{buyer_id.hex}",
                    "logistics_id": logistics_id,
                    "logistics_slug": f"scope-logistics-{logistics_id.hex}",
                },
            )
            connection.execute(
                text("""
                    INSERT INTO markets (id, organization_id, name, slug, city)
                    VALUES
                        (:market_a_id, :operator_id, 'Scope Market A', :slug_a, 'Mashhad'),
                        (:market_b_id, :operator_id, 'Scope Market B', :slug_b, 'Mashhad')
                """),
                {
                    "market_a_id": market_a_id,
                    "market_b_id": market_b_id,
                    "operator_id": operator_id,
                    "slug_a": f"scope-a-{market_a_id.hex}",
                    "slug_b": f"scope-b-{market_b_id.hex}",
                },
            )
            connection.execute(
                text("""
                    INSERT INTO trade_orders
                        (id, market_id, buyer_organization_id, order_number, idempotency_key)
                    VALUES
                        (:order_a_id, :market_a_id, :buyer_id, :number_a, :key_a),
                        (:order_b_id, :market_b_id, :buyer_id, :number_b, :key_b)
                """),
                {
                    "order_a_id": order_a_id,
                    "market_a_id": market_a_id,
                    "order_b_id": order_b_id,
                    "market_b_id": market_b_id,
                    "buyer_id": buyer_id,
                    "number_a": f"BN-SCOPE-{order_a_id.hex[:12]}",
                    "number_b": f"BN-SCOPE-{order_b_id.hex[:12]}",
                    "key_a": f"scope-key-a-{order_a_id.hex}",
                    "key_b": f"scope-key-b-{order_b_id.hex}",
                },
            )
            connection.execute(
                text("""
                    INSERT INTO market_shipments
                        (id, order_id, logistics_organization_id, shipment_number,
                         vehicle_plate, planned_at)
                    VALUES
                        (:shipment_id, :order_id, :logistics_id, :shipment_number,
                         'IR-SCOPE-01', :planned_at)
                """),
                {
                    "shipment_id": shipment_b_id,
                    "order_id": order_b_id,
                    "logistics_id": logistics_id,
                    "shipment_number": f"SHP-SCOPE-{shipment_b_id.hex[:12]}",
                    "planned_at": now,
                },
            )

            with pytest.raises(IntegrityError):  # noqa: SIM117
                with connection.begin_nested():
                    connection.execute(
                        text("""
                            INSERT INTO weigh_tickets
                                (id, market_id, order_id, ticket_number, vehicle_plate,
                                 gross_kg, tare_kg, net_kg)
                            VALUES
                                (:id, :market_id, :order_id, :ticket_number, 'IR-SCOPE-01',
                                 1200, 200, 1000)
                        """),
                        {
                            "id": uuid.uuid4(),
                            "market_id": market_b_id,
                            "order_id": order_a_id,
                            "ticket_number": f"WT-SCOPE-{uuid.uuid4().hex[:12]}",
                        },
                    )

            with pytest.raises(IntegrityError):  # noqa: SIM117
                with connection.begin_nested():
                    connection.execute(
                        text("""
                            INSERT INTO weigh_tickets
                                (id, market_id, order_id, shipment_id, ticket_number,
                                 vehicle_plate, gross_kg, tare_kg, net_kg)
                            VALUES
                                (:id, :market_id, :order_id, :shipment_id, :ticket_number,
                                 'IR-SCOPE-01', 1200, 200, 1000)
                        """),
                        {
                            "id": uuid.uuid4(),
                            "market_id": market_a_id,
                            "order_id": order_a_id,
                            "shipment_id": shipment_b_id,
                            "ticket_number": f"WT-SCOPE-{uuid.uuid4().hex[:12]}",
                        },
                    )
        finally:
            transaction.rollback()
