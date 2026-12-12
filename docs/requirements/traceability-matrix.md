# BazarNet — Requirements Traceability Matrix

**Baseline branch:** `feat/foundation-phase0`  
**Baseline commit:** `8b5bbd8b45fca04a5d810dc85c49a50af37a6a00`  
**Assessment date:** 2026-12-12  
**Product baseline:** centralized ownership; hybrid business model; hybrid cloud + edge deployment; Mashhad pilot with national rollout path; open APIs; digital weighbridge, license-plate recognition and receipt/invoice printer.

## 1. Assessment method and limits

This matrix compares the currently inspectable repository with the BazarNet requirements and decisions retained from the product-design work. The original full prompt text was not available as a standalone source during this assessment; therefore, this is a traceability baseline from recorded requirements and repository evidence, not a claim that every sentence of the original prompt has been audited.

Statuses:
- **Implemented** — corresponding application code and/or database migration exists.
- **Partial** — only part of the workflow or domain is implemented.
- **Documented only** — architecture/runbook mentions the capability, but executable implementation was not found.
- **Not found** — no implementation evidence was found in the inspected branch.
- **Needs validation** — code exists, but operational or acceptance evidence is still required.

A feature is not considered complete merely because it appears in an architecture document. Hardware, banking, legal/tax and field operations require real external validation.

## 2. Executive summary

The branch contains a working foundation and a meaningful operational core: authentication, organization membership and permissions, markets/stalls/leases, produce lots, buyer orders, inventory reservation and movements, shipments, manual weigh tickets, finance ledger, invoices, commissions, buyer receipts, seller settlement records, bank-reconciliation records, financial reports and a finance dashboard.

The repository does **not** yet demonstrate a complete market-management product or a field-ready Mashhad pilot. In particular, hardware adapters, edge gateway, offline synchronization, gate operations, notification delivery, API/webhook management, real payment rails, comprehensive supplier/farmer onboarding, and production operations are missing or incomplete.

## 3. Detailed requirements traceability

| ID | Requirement / capability | Repository evidence | Status | Priority / gap |
|---|---|---|---|---|
| BN-001 | FastAPI backend and versioned REST API | `backend/app/main.py`, routers under `backend/app/routers`, `/api/v1` | Implemented | — |
| BN-002 | Next.js / React / TypeScript RTL web application | `frontend/src/app`, Tailwind configuration and RTL layout | Partial | P1 — current visible page is primarily the finance dashboard; broad operational screens are absent |
| BN-003 | PostgreSQL + PostGIS data foundation | Compose PostGIS image; migration integration test checks PostGIS extension | Implemented | — |
| BN-004 | Redis dependency and readiness check | Compose Redis service; `/health/ready` pings Redis | Implemented | P2 — no demonstrated queue/event workload using Redis |
| BN-005 | Modular-monolith architecture with domain boundaries | `docs/architecture/overview.md`; separate routers and models | Partial | P2 — domain boundaries exist at a basic level; no complete application-service/domain-event architecture demonstrated |
| BN-006 | Multi-organization identity and membership | `auth.py`, organization and membership models, migration 0001 | Implemented | — |
| BN-007 | Role/permission authorization and tenant scoping | `dependencies.py`, roles, permissions, membership-role links, authorization tests | Partial | P0 — permission checks exist, but systematic resource-scope/ABAC and cross-tenant negative testing need expansion |
| BN-008 | MFA, refresh-token rotation and session management | Runbook explicitly says these are not part of the increment | Not found | P1 — required before higher-risk production deployment |
| BN-009 | Market creation and listing | `routers/markets.py` | Implemented | — |
| BN-010 | Stall registry and lease records | `routers/stalls.py`; migrations 0002 | Partial | P1 — basic create/list and lease records; lifecycle, renewals, billing, occupancy automation and operational workflows incomplete |
| BN-011 | Gate entry/exit, vehicle queue and gate events | No gate router/model/workflow found in inspected tree | Not found | P1 — needed for market operations |
| BN-012 | Farmer and supplier onboarding / verification | Organization types and lot seller references exist; no complete onboarding workflow found | Partial | P1 — profiles, documents, verification, approval and lifecycle missing |
| BN-013 | Product catalog, grades, origins and harvest metadata | Produce lot model and lot APIs in `routers/trade.py` | Partial | P1 — lot-level product fields exist; normalized catalog, categories, units and governance need expansion |
| BN-014 | Supplier/stallholder offer and lot publication | `POST/GET /markets/{market_id}/lots` | Implemented | P2 — seller/market authorization and lifecycle should receive broader tests |
| BN-015 | Buyer order creation and history | `routers/trade.py`; trade order models and migration 0004 | Implemented | — |
| BN-016 | Idempotent order creation and inventory reservation | `Idempotency-Key`, row locking, reserved quantities, inventory movement records | Implemented | P0 — add concurrency/load tests and verify duplicate-key payload semantics |
| BN-017 | Order confirmation, cancellation and completion rules | Trade status endpoint; cancellation release and exact net-weight completion check | Implemented | P1 — expand transition, race-condition and partial-fulfillment tests |
| BN-018 | Inventory movement history | Migration 0009 and inventory-movement endpoint | Implemented | P1 — pagination/filtering and stock reconciliation reports need expansion |
| BN-019 | Shipment scheduling, carrier, driver and vehicle metadata | Shipment model and trade router; migration 0007 | Partial | P1 — basic scheduling/status tracking exists; dispatch board, assignment lifecycle and driver-facing workflow missing |
| BN-020 | Shipment delivery tied to weighing evidence | Shipment-linked weigh tickets and delivery validation | Implemented | P1 — validate operational exceptions and multi-ticket/partial-delivery cases |
| BN-021 | Digital weighbridge integration | Runbook says weigh tickets are manual-entry; no hardware driver found | Not found | P0 — implement vendor-neutral adapter only after actual device protocol is confirmed |
| BN-022 | Weighbridge calibration, device health and measurement evidence | No device registry/telemetry/calibration workflow found | Not found | P0 — mandatory before trusted production weighing |
| BN-023 | License-plate recognition (ANPR/OCR) | Architecture mentions operator-confirmed OCR; no ingestion adapter or event workflow found | Documented only | P1 — device/API integration, confidence handling and operator review queue |
| BN-024 | Receipt and invoice printing | Printer is named in product baseline; no print service/agent or job queue found | Not found | P0 — local print agent, templates, retries and print audit required |
| BN-025 | Edge gateway and local device adapters | Architecture describes an edge node; no executable edge service found | Documented only | P0 — create edge runtime, device registry and durable local spool |
| BN-026 | Offline-first operation and cloud/edge synchronization | Outbox/Inbox, sequence and conflict handling are described architecturally; no implementation found | Documented only | P0 — durable queues, idempotent replay, retry/backoff, conflict quarantine and reconnect tests |
| BN-027 | Notifications (in-app, SMS, email, push) | No notification router/provider/worker found | Not found | P1 — event-driven notification preferences, templates and delivery logs |
| BN-028 | Financial chart of accounts and accounting periods | Finance router, account and period models; migration 0010 | Implemented | P1 — seed/configuration, opening balances and account governance need operational validation |
| BN-029 | Double-entry journals and debit/credit validation | Journal models and posting endpoint; finance migration and immutability integration checks | Implemented | P0 — expand accounting invariant and adversarial tests |
| BN-030 | Journal immutability and reversal workflow | Database triggers checked by integration tests; reverse-journal endpoint | Implemented | P0 — test reversal edge cases and closed-period behavior |
| BN-031 | Trade invoices and commission calculation | Migration 0011; finance/settlement routers and commission rules | Implemented | P1 — legal invoice/tax compliance is not established by code |
| BN-032 | Buyer receivables and receipt recording | Finance payment records and buyer-direction posting | Implemented | P1 — payment is operator-recorded; no verified bank/payment gateway connection |
| BN-033 | Seller payables and settlement batches | Settlement batch/line and seller payment workflow | Implemented | P1 — payout execution is not integrated with a bank rail |
| BN-034 | Bank reconciliation | Bank reconciliation line records and matching workflow | Partial | P1 — statement import, bank connectivity, matching automation and exception handling need validation |
| BN-035 | Refunds, chargebacks and payment reversals | No complete refund/chargeback integration found in inspected code | Not found | P1 — define accounting and payment-provider lifecycle |
| BN-036 | Daily commissions, counterparty statements, trial balance and P&L | `routers/reports.py`; documented report endpoints | Implemented | P1 — add export, drill-down, closing controls and independent reconciliation tests |
| BN-037 | Operational market dashboard (gate, stalls, stock, orders, shipments, queues) | Current frontend page is a finance dashboard | Not found | P1 — build role-aware operational dashboards |
| BN-038 | API key lifecycle, scopes, quotas and API management | No API-key management module found | Not found | P1 — required for external integrations |
| BN-039 | Webhooks with signatures, retries and delivery logs | No webhook subsystem found | Not found | P1 — implement signed delivery, retry policy and replay protection |
| BN-040 | Audit trail for critical operations | AuditLog records in market, stall, trade and finance paths | Partial | P0 — broaden event coverage, immutable retention, actor/context fields and audit search |
| BN-041 | Observability: metrics, logs, traces and alerting | No Prometheus/Grafana/Loki/Sentry configuration found in repository tree | Not found | P1 — add structured logs, metrics, tracing, error reporting and alert rules |
| BN-042 | Backup, restore and disaster-recovery operations | Pilot runbook describes backup/restore rehearsal; no automated backup deployment found | Documented only | P0 — implement scheduled backups and prove restore on a clean environment |
| BN-043 | Security hardening, secrets, TLS, CORS and rate limiting | Security baseline and configuration exist; production controls are partly documented | Partial | P0 — verify rate limits, secret rotation, TLS, headers, dependency scanning and abuse tests |
| BN-044 | Automated backend tests and lint | `.github/workflows/ci.yml` runs Ruff and pytest | Implemented | P1 — current test suite is narrow relative to domain breadth |
| BN-045 | PostgreSQL migration integration tests | CI applies Alembic chain and checks PostGIS, finance schema, immutability triggers and report registration | Implemented | P1 — does not yet test full end-to-end business transactions against PostgreSQL |
| BN-046 | Frontend production build in CI | CI has a dedicated frontend build job | Implemented | P1 — no browser-level E2E, accessibility or visual regression evidence |
| BN-047 | Mashhad pilot deployment and site acceptance | `docs/pilot/mashhad-readiness.md` provides checklist; no deployed pilot evidence in repository | Documented only | P0 — no go-live claim until site hardware, staff, data and recovery tests pass |
| BN-048 | National rollout readiness and multi-market operations | Market and organization scoping foundation exists | Partial | P2 — capacity, isolation, tenant administration and multi-market E2E tests required |
| BN-049 | Persian RTL, Jalali dates and localized financial display | RTL frontend shell and Persian financial dashboard exist; reports use Tehran timezone | Partial | P1 — Jalali date UX, consistent number/currency display and localization tests need verification |
| BN-050 | Data export (Excel/PDF/CSV) and operational documents | No complete export/print pipeline found in inspected frontend/backend tree | Not found | P2 — implement per-report exports and controlled document templates |

## 4. Priority order for closing the gaps

### P0 — prerequisites for a credible field pilot
1. Resource-level tenant authorization audit and negative cross-tenant tests.
2. Complete audit coverage for orders, weighing, stock, finance, device events and administrative changes.
3. Digital weighbridge adapter, device health/calibration controls and trusted measurement evidence.
4. Local receipt-print agent with durable queue, retry and print audit.
5. Edge gateway and offline synchronization with durable Outbox/Inbox, idempotent replay and conflict review.
6. Financial posting, settlement and reversal invariant tests against PostgreSQL.
7. Backup automation plus a demonstrated restore drill.
8. Security hardening and production secret/TLS controls.
9. End-to-end pilot acceptance using actual field devices and representative users.

### P1 — complete day-to-day market operations
1. Gate and vehicle entry/exit workflows.
2. Farmer/supplier onboarding, verification and document management.
3. Shipment dispatch board and driver workflow.
4. ANPR integration and operator review queue.
5. Notification service and delivery tracking.
6. API keys, scopes, quotas and signed webhooks.
7. Operational dashboards for market management, stalls, inventory, orders, logistics and finance.
8. Bank statement import, reconciliation automation and payment-rail integration.
9. MFA/session hardening, exports and browser-level E2E tests.

### P2 — scale and product maturity
1. Advanced catalog, analytics and multi-market controls.
2. Capacity/load testing, observability dashboards and alert tuning.
3. Advanced lease lifecycle, billing and operational automation.
4. National rollout tooling, tenant administration and support operations.

## 5. Pilot acceptance gates — Mashhad

The following thresholds are the recorded pilot targets. They are **not** claimed as achieved:

| Metric | Target | Evidence required before sign-off |
|---|---:|---|
| Active stalls registered | ≥95% | Reconciled stall register and field sample |
| Operational users accepting the system | ≥90% | Signed UAT and training records |
| Successful order processing | ≥98% | End-to-end transaction report |
| Weighing data successfully captured | ≥99% | Actual weighbridge test log and reconciliation |
| Receipt printing success | ≥99% | Physical printer test and print-job audit |
| Service availability | ≥99.5% | Monitored pilot-period uptime report |
| Traceability of financial events | 100% | Journal-to-invoice/payment/settlement audit |
| Critical tenant-isolation defects | 0 | Security test report and negative authorization suite |

Go-live also requires: backup restore evidence, migration rehearsal, opening-balance reconciliation, trial-balance sign-off, actual weighbridge/ANPR/printer acceptance, offline/reconnect test, incident contacts, user training and market-management approval.

## 6. Important implementation notes

- The current weigh ticket endpoint records manual measurements. Do not represent it as a digital weighbridge integration.
- OCR must remain a candidate result until operator verification when confidence is ambiguous.
- Buyer receipts and seller payments are recorded in the application; this does not prove that a bank or payment gateway has transferred funds.
- Bank reconciliation records exist, but a production bank feed/import integration has not been demonstrated.
- Financial reports are based on posted accounting records; they do not establish tax/legal compliance. Iranian tax invoice and regulatory requirements require separate current legal/accounting validation.
- CI success proves only the checks actually defined in `.github/workflows/ci.yml`; it does not prove production deployment, hardware acceptance, offline operation or full end-to-end readiness.
- The Compose file in this branch publishes the default ports 5432, 6379, 8000 and 3000. The local Windows test setup may need non-conflicting host port mappings; do not stop other Docker projects to make these ports available.

## 7. Immediate next engineering increment

Start with **P0.1: tenant/resource authorization audit and tests**, then **P0.2: audit coverage**, and in parallel prepare hardware-neutral interface contracts for the weighbridge, printer and edge agent. Actual device adapters must wait for confirmed vendor models, protocols/SDKs and connection details. This sequence reduces the risk of adding hardware workflows on top of incomplete access-control and audit foundations.


## 8. P0.1 security audit — implemented changes

The following targeted authorization fixes were committed after the baseline assessment:

- Organization membership checks now require the organization to be active. Platform administrators also cannot use an inactive or nonexistent organization as a resource scope.
- Permission resolution now joins the role record and requires `roles.organization_id` to equal the requested organization. A membership-role link to a role owned by another tenant no longer grants that role's permissions in this tenant.
- Direct stallholder lot publication now requires both the stallholder's `lots.write` permission and a current active lease on a stall belonging to the target market. A stallholder cannot use its own organization permission to publish into an unrelated market.
- Direct supplier publication is intentionally not accepted until a supplier-to-market affiliation model exists. Market operators can still publish lots on behalf of suppliers through their market-level `lots.write` permission. This is a temporary, explicit restriction rather than an implicit cross-market trust assumption.
- Seller settlement creation now selects only invoices belonging to markets owned by the requested market operator.
- Settlement payment revalidates every settlement line against an invoice in that same operator's markets, checks seller ownership and reserved amount, and verifies that settlement-line totals equal the batch total before posting the payment journal.

### P0.1 test coverage added

- Active organization membership and tenant-owned role constraints are asserted in authorization-query tests.
- Platform-administrator access is tested against inactive/nonexistent organization scope.
- Settlement invoice query scoping is tested for both list selection and invoice-ID lookup.

### P0.1 remaining verification

- The changes are committed on `feat/foundation-phase0`; they have not been merged into `main`.
- GitHub Actions for the latest commit must complete successfully before marking CI verification as passed.
- PostgreSQL-backed endpoint tests with two distinct market operators, sellers and invoices are still required. Query-shape tests do not replace adversarial end-to-end authorization tests.
- A supplier-to-market affiliation entity and management workflow remain open requirements.
