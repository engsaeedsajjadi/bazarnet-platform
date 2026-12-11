# Finance ledger foundation

## Scope
The finance foundation provides organization-scoped chart-of-account records, non-overlapping accounting periods, balanced double-entry journal posting, idempotent journal creation, append-only posted entries, and reversal journals.

All monetary values are integer Iranian rial (IRR). The API rejects unbalanced entries, zero-value lines, lines with both debit and credit, inactive accounts, accounts from another organization, and dates outside an open accounting period.

## Core invariants
- Each posted journal has at least two lines and total debit equals total credit.
- A journal line has exactly one positive side (debit or credit).
- Posted journal entries and their lines cannot be updated or deleted. PostgreSQL triggers enforce this invariant.
- Corrections are made by creating a separate reversal journal in an open period. The original entry remains unchanged.
- Idempotency keys are unique within an organization.
- An accounting period cannot overlap another period for the same organization.
- Account and journal reads/writes require explicit organization-scoped finance permissions.

## API
- `POST /api/v1/organizations/{organization_id}/finance/accounts`
- `GET /api/v1/organizations/{organization_id}/finance/accounts`
- `POST /api/v1/organizations/{organization_id}/finance/periods`
- `GET /api/v1/organizations/{organization_id}/finance/periods`
- `POST /api/v1/organizations/{organization_id}/finance/periods/{period_id}/close`
- `POST /api/v1/organizations/{organization_id}/finance/journals` (requires `Idempotency-Key`)
- `GET /api/v1/organizations/{organization_id}/finance/journals`
- `POST /api/v1/organizations/{organization_id}/finance/journals/{journal_id}/reverse` (requires `Idempotency-Key`)

## Permissions
- `finance.accounts.read`
- `finance.accounts.manage`
- `finance.periods.manage`
- `finance.journals.read`
- `finance.journals.post`

Newly registered organization owners receive all permissions that exist at registration time. Existing organizations require an administrator to grant the new permissions through the role-permission administration process; the current foundation does not silently elevate existing roles.

## Not yet included
Trade settlement orchestration, payment-provider adapters, payment receipts/refunds, bank reconciliation, tax invoice compliance, customer/vendor subledgers, commissions, and settlement batch processing are subsequent finance increments. No live payment gateway is connected in this phase.
