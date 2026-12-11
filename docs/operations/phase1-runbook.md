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
