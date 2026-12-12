# BazarNet Architecture

## Decision
Start as a modular monolith. Keep domain boundaries explicit and use application services and domain events. Extract services only when scale, deployment isolation, or team ownership demonstrates a concrete need.

## Deployment
Cloud control plane: identity, organization/market registry, marketplace, finance, reporting, API management. Market edge node: device adapters, local print queue, durable event spool, offline workflows. Synchronization uses authenticated events, stable event IDs, sequence numbers, idempotency keys, retry/backoff, and conflict quarantine.

## Domains
Identity & Access; Organizations & Markets; Stall & Lease Management; Catalog & Produce Lots; Supply & Procurement; Marketplace & Orders; Weighbridge; Gate & Vehicle Recognition; Inventory; Logistics; Finance & Settlement; Notifications; Devices & Edge Sync; Reporting; API & Webhooks; Audit.

## Invariants
- Organization and market scope is enforced server-side for every protected resource.
- Money and quantities use fixed-precision decimals, never binary floats.
- Posted financial journals are immutable; corrections use reversals/adjustments.
- Event ingestion and external commands are idempotent.
- Hardware protocols are isolated behind adapters and verified against vendor documentation.
- Timestamps are stored in UTC; market timezone controls presentation.
- OCR is a candidate result, not authoritative identity until verified.

## Security
Use adaptive password hashing, short-lived access tokens, session rotation, rate limits, audit trails, least-privilege RBAC plus resource scoping, secret management, and strict CORS. Production secrets must never use example values. Application tenant scoping is mandatory; database RLS is a later defense-in-depth milestone.

## Devices
Confirm weighbridge, ANPR, and printer models, SDK/protocol, connection mode, calibration, and failure semantics before implementation. Edge agents must spool events durably and never silently discard measurements or financial evidence.
