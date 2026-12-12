# Mashhad pilot — database and finance readiness

## Scope

This runbook prepares an isolated PostgreSQL/PostGIS environment for the Mashhad pilot. CI applies the complete Alembic chain to an ephemeral PostgreSQL 16/PostGIS 3.4 database and verifies the finance schema, ledger immutability triggers, and report route registration.

## Local validation

1. Copy `.env.example` to `.env` and set a unique database password and a JWT secret of at least 32 characters.
2. Start dependencies: `docker compose up -d postgres redis`.
3. Install backend dependencies from `backend`: `pip install -e ".[dev]"`.
4. Apply migrations: `alembic upgrade head`.
5. Verify the migration head: `alembic current` (expected: `0011_trade_settlements`).
6. Run backend tests: `pytest -q`.
7. Run PostgreSQL integration checks after migration: `pytest -q integration_tests`.
8. Run frontend production build from `frontend`: `npm ci && npm run build`.

## Pilot deployment controls

- Never point the first migration run at the production database. Restore a recent backup into a staging database and rehearse the migration there first.
- Take and verify a PostgreSQL backup immediately before production migration.
- Apply migrations once through a controlled release job; do not run Alembic automatically from every API replica.
- Keep the ledger append-only. Correct posted entries with reversal/adjustment entries; do not update or delete posted journal rows.
- Provision the market organization, accounting period, finance accounts, users, memberships, and least-privilege roles before accepting live transactions.
- Verify trial-balance debit and credit totals, buyer receivables, seller payables, and settlement reservations against independently prepared sample transactions.
- Use IRR as the stored currency and Tehran local dates for business reporting.
- Configure TLS, production secrets, CORS origins, database backups, monitoring, log retention, and restore drills before public exposure.

## Hardware and operational acceptance

The pilot cannot be declared operational until the actual weighbridge model/protocol, plate-recognition camera/API, local receipt printer, edge gateway, and offline synchronization behavior have been tested at the Mashhad site. OCR plate results must remain operator-confirmed when confidence is ambiguous.

## Go-live sign-off

Record named owners and evidence for: database restore test, migration rehearsal, role/permission matrix, finance-account opening balances, trial-balance reconciliation, settlement workflow, weighbridge acceptance, plate-reader acceptance, printer acceptance, offline/reconnect test, user training, incident contacts, and market management approval.

A successful CI migration is a clean-database schema verification only. It is not proof that an existing production database has been migrated, nor does it validate tax compliance or bank settlement integration.
