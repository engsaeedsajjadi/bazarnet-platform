import uuid
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, Numeric, String, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class Organization(Base):
    __tablename__ = "organizations"
    __table_args__ = (CheckConstraint("organization_type in ('platform','market_operator','stallholder','supplier','buyer','logistics')", name="ck_organizations_type"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    organization_type: Mapped[str] = mapped_column(String(40), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class Market(Base):
    __tablename__ = "markets"
    __table_args__ = (UniqueConstraint("organization_id", "slug", name="uq_markets_org_slug"), Index("ix_markets_city_active", "city", "is_active"))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Tehran", server_default="Asia/Tehran")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("email is not null or phone_e164 is not null", name="ck_users_contact_required"), Index("uq_users_email_lower", text("lower(email)"), unique=True, postgresql_where=text("email is not null")), Index("uq_users_phone", "phone_e164", unique=True, postgresql_where=text("phone_e164 is not null")))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str | None] = mapped_column(String(320))
    phone_e164: Mapped[str | None] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    is_platform_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class OrganizationMembership(Base):
    __tablename__ = "organization_memberships"
    __table_args__ = (UniqueConstraint("organization_id", "user_id", name="uq_org_membership"), CheckConstraint("status in ('invited','active','suspended','revoked')", name="ck_membership_status"))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active", server_default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_roles_org_code"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))

class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)

class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    permission_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True)

class MembershipRole(Base):
    __tablename__ = "membership_roles"
    membership_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organization_memberships.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)

class Stall(Base):
    __tablename__ = "stalls"
    __table_args__ = (UniqueConstraint("market_id", "code", name="uq_stalls_market_code"), CheckConstraint("area_sqm is null or area_sqm > 0", name="ck_stalls_area_positive"), CheckConstraint("status in ('available','occupied','maintenance','inactive')", name="ck_stalls_status"))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    area_sqm: Mapped[float | None] = mapped_column()
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="available", server_default="available")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class StallLease(Base):
    __tablename__ = "stall_leases"
    __table_args__ = (CheckConstraint("status in ('scheduled','active','ended','cancelled')", name="ck_stall_leases_status"), Index("uq_stall_one_active_lease", "stall_id", unique=True, postgresql_where=text("status = 'active'")))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    stall_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("stalls.id", ondelete="RESTRICT"), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled", server_default="scheduled")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_org_created", "organization_id", "created_at"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="SET NULL"))
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ProduceLot(Base):
    __tablename__ = "produce_lots"
    __table_args__ = (
        CheckConstraint("quantity_kg > 0", name="ck_lot_quantity_positive"),
        CheckConstraint("reserved_kg >= 0 and fulfilled_kg >= 0 and reserved_kg + fulfilled_kg <= quantity_kg", name="ck_lot_allocated_range"),
        CheckConstraint("unit_price_irr >= 0", name="ck_lot_price_nonnegative"),
        CheckConstraint("status in ('draft','published','sold_out','withdrawn')", name="ck_lot_status"),
        Index("ix_lots_market_status_created", "market_id", "status", "created_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    seller_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    grade: Mapped[str | None] = mapped_column(String(40))
    origin: Mapped[str | None] = mapped_column(String(120))
    harvest_date: Mapped[date | None] = mapped_column(Date)
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    reserved_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=Decimal(0), server_default="0")
    fulfilled_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, default=Decimal(0), server_default="0")
    unit_price_irr: Mapped[Decimal] = mapped_column(Numeric(18, 0), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="published", server_default="published")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

class TradeOrder(Base):
    __tablename__ = "trade_orders"
    __table_args__ = (
        UniqueConstraint("buyer_organization_id", "idempotency_key", name="uq_order_buyer_idempotency"),
        UniqueConstraint("market_id", "id", name="uq_trade_orders_market_id_id"),
        CheckConstraint("status in ('pending','confirmed','cancelled','completed')", name="ck_order_status"),
        CheckConstraint("total_amount_irr >= 0", name="ck_order_total_nonnegative"),
        Index("ix_orders_market_status_created", "market_id", "status", "created_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    buyer_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    order_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", server_default="pending")
    total_amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False, default=Decimal(0), server_default="0")
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    lines: Mapped[list["TradeOrderLine"]] = relationship(back_populates="order", cascade="all, delete-orphan", lazy="selectin")

class TradeOrderLine(Base):
    __tablename__ = "trade_order_lines"
    __table_args__ = (
        CheckConstraint("quantity_kg > 0", name="ck_order_line_quantity_positive"),
        CheckConstraint("unit_price_irr >= 0 and line_total_irr >= 0", name="ck_order_line_amounts_nonnegative"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_orders.id", ondelete="CASCADE"), nullable=False)
    produce_lot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("produce_lots.id", ondelete="RESTRICT"), nullable=False)
    seller_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    product_name_snapshot: Mapped[str] = mapped_column(String(160), nullable=False)
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_price_irr: Mapped[Decimal] = mapped_column(Numeric(18, 0), nullable=False)
    line_total_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    order: Mapped["TradeOrder"] = relationship(back_populates="lines")

class WeighTicket(Base):
    __tablename__ = "weigh_tickets"
    __table_args__ = (
        CheckConstraint("gross_kg > 0 and tare_kg >= 0 and net_kg > 0", name="ck_weigh_positive_weights"),
        CheckConstraint("gross_kg - tare_kg = net_kg", name="ck_weigh_net_consistent"),
        CheckConstraint("capture_method in ('manual','device')", name="ck_weigh_capture_method"),
        Index("ix_weigh_tickets_market_captured", "market_id", "captured_at"),
        Index("ix_weigh_tickets_shipment", "shipment_id"),
        ForeignKeyConstraint(["market_id", "order_id"], ["trade_orders.market_id", "trade_orders.id"], name="fk_weigh_tickets_market_order", ondelete="RESTRICT"),
        ForeignKeyConstraint(["order_id", "shipment_id"], ["market_shipments.order_id", "market_shipments.id"], name="fk_weigh_tickets_order_shipment", ondelete="RESTRICT"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_orders.id", ondelete="RESTRICT"), nullable=False)
    shipment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("market_shipments.id", ondelete="SET NULL"))
    ticket_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    vehicle_plate: Mapped[str] = mapped_column(String(24), nullable=False)
    gross_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    tare_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    net_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    capture_method: Mapped[str] = mapped_column(String(20), nullable=False, default="manual", server_default="manual")
    device_reference: Mapped[str | None] = mapped_column(String(120))
    operator_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MarketShipment(Base):
    __tablename__ = "market_shipments"
    __table_args__ = (
        CheckConstraint("status in ('planned','loading','in_transit','delivered','cancelled')", name="ck_shipment_status"),
        Index("ix_shipments_order_status", "order_id", "status"),
        UniqueConstraint("order_id", "id", name="uq_market_shipments_order_id_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_orders.id", ondelete="RESTRICT"), nullable=False)
    logistics_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    shipment_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    vehicle_plate: Mapped[str] = mapped_column(String(24), nullable=False)
    driver_name: Mapped[str | None] = mapped_column(String(160))
    driver_phone: Mapped[str | None] = mapped_column(String(24))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="planned", server_default="planned")
    planned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        CheckConstraint("movement_type in ('inbound','reserve','release','fulfill')", name="ck_inventory_movement_type"),
        CheckConstraint("quantity_kg > 0", name="ck_inventory_movement_quantity_positive"),
        Index("ix_inventory_movements_market_created", "market_id", "created_at"),
        Index("ix_inventory_movements_lot_created", "produce_lot_id", "created_at"),
        Index("ix_inventory_movements_order", "order_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    produce_lot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("produce_lots.id", ondelete="RESTRICT"), nullable=False)
    order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_orders.id", ondelete="SET NULL"))
    movement_type: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity_kg: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class FinanceAccount(Base):
    __tablename__ = "finance_accounts"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_finance_accounts_org_code"),
        CheckConstraint("account_type in ('asset','liability','equity','revenue','expense')", name="ck_finance_account_type"),
        CheckConstraint("normal_balance in ('debit','credit')", name="ck_finance_account_normal_balance"),
        Index("ix_finance_accounts_org_active", "organization_id", "is_active"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    account_type: Mapped[str] = mapped_column(String(20), nullable=False)
    normal_balance: Mapped[str] = mapped_column(String(10), nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AccountingPeriod(Base):
    __tablename__ = "accounting_periods"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_accounting_period_org_code"),
        CheckConstraint("ends_on >= starts_on", name="ck_accounting_period_dates"),
        CheckConstraint("status in ('open','closed')", name="ck_accounting_period_status"),
        Index("ix_accounting_period_org_dates", "organization_id", "starts_on", "ends_on"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="open", server_default="open")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class JournalEntry(Base):
    __tablename__ = "journal_entries"
    __table_args__ = (
        UniqueConstraint("organization_id", "entry_number", name="uq_journal_org_number"),
        UniqueConstraint("organization_id", "idempotency_key", name="uq_journal_org_idempotency"),
        CheckConstraint("status = 'posted'", name="ck_journal_entries_posted_only"),
        CheckConstraint("currency = 'IRR'", name="ck_journal_entries_currency_irr"),
        Index("ix_journal_entries_org_date", "organization_id", "accounting_date"),
        Index("ix_journal_entries_period", "accounting_period_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    accounting_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("accounting_periods.id", ondelete="RESTRICT"), nullable=False)
    entry_number: Mapped[str] = mapped_column(String(40), nullable=False)
    accounting_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="IRR", server_default="IRR")
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="posted", server_default="posted")
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("journal_entries.id", ondelete="RESTRICT"), unique=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    lines: Mapped[list["JournalLine"]] = relationship(back_populates="journal", cascade="all, delete-orphan", lazy="selectin")


class JournalLine(Base):
    __tablename__ = "journal_lines"
    __table_args__ = (
        CheckConstraint("debit_irr >= 0 and credit_irr >= 0", name="ck_journal_line_nonnegative"),
        CheckConstraint("(debit_irr > 0 and credit_irr = 0) or (credit_irr > 0 and debit_irr = 0)", name="ck_journal_line_one_side"),
        Index("ix_journal_lines_account", "account_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    journal_entry_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("finance_accounts.id", ondelete="RESTRICT"), nullable=False)
    counterparty_organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"))
    description: Mapped[str | None] = mapped_column(String(255))
    debit_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False, default=Decimal(0), server_default="0")
    credit_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False, default=Decimal(0), server_default="0")
    journal: Mapped["JournalEntry"] = relationship(back_populates="lines")


class MarketCommissionRule(Base):
    __tablename__ = "market_commission_rules"
    __table_args__ = (
        UniqueConstraint("market_id", name="uq_market_commission_rule_market"),
        CheckConstraint("commission_basis_points >= 0 and commission_basis_points <= 10000", name="ck_commission_basis_points"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    commission_basis_points: Mapped[int] = mapped_column()
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    updated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TradeInvoice(Base):
    __tablename__ = "trade_invoices"
    __table_args__ = (
        UniqueConstraint("order_id", "seller_organization_id", name="uq_invoice_order_seller"),
        UniqueConstraint("invoice_number", name="uq_trade_invoice_number"),
        CheckConstraint("gross_amount_irr > 0 and commission_irr >= 0 and net_payable_irr >= 0", name="ck_invoice_amounts_nonnegative"),
        CheckConstraint("gross_amount_irr = commission_irr + net_payable_irr", name="ck_invoice_amounts_balanced"),
        CheckConstraint("paid_amount_irr >= 0 and paid_amount_irr <= gross_amount_irr", name="ck_invoice_paid_range"),
        CheckConstraint("seller_paid_amount_irr >= 0 and seller_reserved_amount_irr >= 0 and seller_paid_amount_irr + seller_reserved_amount_irr <= net_payable_irr", name="ck_invoice_seller_settlement_range"),
        CheckConstraint("status in ('unpaid','partially_paid','paid')", name="ck_invoice_status"),
        Index("ix_trade_invoices_buyer_status", "buyer_organization_id", "status"),
        Index("ix_trade_invoices_seller_status", "seller_organization_id", "status"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False)
    order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_orders.id", ondelete="RESTRICT"), nullable=False)
    buyer_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    seller_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    invoice_number: Mapped[str] = mapped_column(String(40), nullable=False)
    gross_amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    commission_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    net_payable_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    paid_amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False, default=Decimal(0), server_default="0")
    seller_paid_amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False, default=Decimal(0), server_default="0")
    seller_reserved_amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False, default=Decimal(0), server_default="0")
    commission_basis_points: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="unpaid", server_default="unpaid")
    journal_entry_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SettlementBatch(Base):
    __tablename__ = "settlement_batches"
    __table_args__ = (
        UniqueConstraint("organization_id", "batch_number", name="uq_settlement_org_batch"),
        CheckConstraint("total_amount_irr > 0", name="ck_settlement_total_positive"),
        CheckConstraint("status in ('pending','paid','cancelled')", name="ck_settlement_status"),
        Index("ix_settlement_batches_seller_status", "seller_organization_id", "status"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    seller_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    batch_number: Mapped[str] = mapped_column(String(40), nullable=False)
    total_amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", server_default="pending")
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SettlementLine(Base):
    __tablename__ = "settlement_lines"
    __table_args__ = (UniqueConstraint("settlement_batch_id", "invoice_id", name="uq_settlement_invoice"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    settlement_batch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("settlement_batches.id", ondelete="RESTRICT"), nullable=False)
    invoice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_invoices.id", ondelete="RESTRICT"), nullable=False)
    amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)


class FinancePayment(Base):
    __tablename__ = "finance_payments"
    __table_args__ = (
        UniqueConstraint("organization_id", "idempotency_key", name="uq_finance_payment_idempotency"),
        CheckConstraint("direction in ('inbound','outbound')", name="ck_finance_payment_direction"),
        CheckConstraint("amount_irr > 0", name="ck_finance_payment_amount_positive"),
        CheckConstraint("status in ('confirmed','reversed')", name="ck_finance_payment_status"),
        Index("ix_finance_payments_counterparty_date", "counterparty_organization_id", "created_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    counterparty_organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("trade_invoices.id", ondelete="RESTRICT"))
    settlement_batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("settlement_batches.id", ondelete="RESTRICT"))
    direction: Mapped[str] = mapped_column(String(12), nullable=False)
    amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)
    reference: Mapped[str] = mapped_column(String(120), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="confirmed", server_default="confirmed")
    journal_entry_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("journal_entries.id", ondelete="RESTRICT"), nullable=False)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class BankReconciliationLine(Base):
    __tablename__ = "bank_reconciliation_lines"
    __table_args__ = (
        UniqueConstraint("organization_id", "statement_reference", name="uq_bank_recon_reference"),
        CheckConstraint("amount_irr <> 0", name="ck_bank_recon_nonzero"),
        CheckConstraint("status in ('matched','unmatched')", name="ck_bank_recon_status"),
        Index("ix_bank_recon_org_date", "organization_id", "statement_date"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False)
    payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("finance_payments.id", ondelete="RESTRICT"))
    statement_reference: Mapped[str] = mapped_column(String(120), nullable=False)
    statement_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_irr: Mapped[Decimal] = mapped_column(Numeric(20, 0), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="unmatched", server_default="unmatched")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
