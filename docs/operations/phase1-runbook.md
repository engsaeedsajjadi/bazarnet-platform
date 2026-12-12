# BazarNet operational core runbook

## Scope in this delivery

This increment provides API configuration, password-based authentication, organization membership, organization-scoped market access, stall registry, basic lease records, audit events for stall operations, database migrations, and a backend CI workflow.

## Local startup

1. Copy .env.example to .env.
2. Set a unique JWT_SECRET_KEY (at least 32 characters) before any shared or production deployment.
3. Start infrastructure and services with Docker Compose.
4. Apply migrations from the backend container: alembic upgrade head.
5. Check /health/live, /health/ready, and /api/v1/health.

## Initial organization setup

Register the first organization through POST /api/v1/auth/register. The endpoint creates the first user, organization, active membership, and owner role. It does not create a platform administrator. Platform-admin provisioning must be performed through a separately controlled, one-time administrative procedure; never hardcode credentials.

## Authentication

The login endpoint accepts JSON containing username (email or E.164 phone) and password. It returns a short-lived JWT access token. Send it as Authorization: Bearer <token>. Refresh-token rotation and MFA are not part of this increment.

Passwords require at least 12 characters and are hashed using Argon2id through pwdlib. Production startup rejects the development JWT secret.

## Tenant boundaries

Market and stall endpoints require an active membership in the owning market-operator organization. The organization ID is taken from the resource path and validated against the authenticated user's membership; a caller-supplied tenant header is never trusted. Permission checks are enforced through organization roles and permission links.

## Migrations

Migrations are append-only. Do not edit an already-applied migration in a deployed environment. Back up PostgreSQL before production migrations. The current schema includes foundation identity tables, stalls, stall leases, audit logs, and baseline permissions.

## Not yet production-complete

No production payment rails, accounting ledger, order lifecycle, weighbridge hardware driver, plate-recognition event ingestion, Edge synchronization, lease renewal workflow, MFA, refresh-token rotation, or regulatory invoice integration is included. These require their own domain design, migration, adapter contracts, and acceptance tests.


## Trade API setup

Apply all migrations through `0006_lot_fulfillment` before using trade endpoints. The migration chain creates produce lots, buyer orders, order lines, manual weigh tickets, trade permissions, and a separate fulfilled-quantity counter.

A buyer organization owner can list lots by passing its organization ID as a query parameter, create orders under its own organization, and inspect its order history. A market operator manages lot publication, order fulfillment, and weighing. Orders require an `Idempotency-Key` header of 8 to 100 characters.

The order lifecycle is pending -> confirmed -> completed, with cancellation permitted before any weigh ticket is recorded. Inventory is reserved on order creation, released on cancellation, and moved to fulfilled quantity on completion. Completion requires the aggregate recorded net weight to equal the ordered quantity exactly at the stored 0.001 kg precision.

Weigh tickets are currently manual-entry records. Hardware integration is not active.


## Shipments and inventory movements

The migration chain now continues through `0009_inventory_movements`. Confirmed orders can be split into one or more shipments assigned to an active logistics organization. Shipment statuses are planned, loading, in_transit, delivered, or cancelled. A shipment cannot be marked delivered without a linked weigh ticket.

Inventory movement records are generated for inbound lot publication, reservation, release, and fulfillment. The market inventory movement endpoint returns the latest records, with a maximum page size of 500.
