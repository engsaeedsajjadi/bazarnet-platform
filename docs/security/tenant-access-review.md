# Tenant Access Review — Phase P0.1

## Scope

This review examines authentication, organization membership, role permission scoping, and resource ownership boundaries in the API. It is an incremental code review, not a penetration test or a production security certification.

## Finding: public creation of privileged market-operator tenants

**Severity: High**

The public `POST /api/v1/auth/register` endpoint accepted `market_operator` as an organization type, and the request schema defaulted to that type. Registration creates an active organization, an active membership, an `owner` role, and grants that role every permission currently seeded in the permissions table. A public registrant could therefore self-provision an operator tenant and obtain operator-level capabilities inside that tenant without platform approval.

### Remediation

- Public registration now defaults to `buyer`.
- Public registration accepts only `buyer`, `supplier`, `stallholder`, and `logistics`.
- `market_operator` is rejected by request validation.
- The registration handler independently rejects market-operator provisioning with HTTP 403 as defense in depth.
- Dedicated tests cover the default, each allowed organization type, schema rejection, and the handler guard.

### Provisioning requirement

A trusted platform-admin workflow must be implemented before creating market-operator tenants in a controlled environment. Do not re-enable public self-registration for this organization type.

## Other reviewed controls

- `require_membership` requires an active membership and active organization for ordinary users.
- Platform administrators are explicitly privileged and bypass organization role checks after the organization is confirmed active. Platform-admin assignment and account protection therefore remain critical controls.
- `require_permission` scopes role lookup to roles owned by the requested organization.
- Settlement invoice lookup is scoped through the market operator's organization.
- The previous payment idempotency correction binds a replay to direction and the same invoice or settlement batch.

## Remaining P0.1 work

1. Add endpoint-level negative tests for cross-tenant access to orders, lots, shipments, weigh tickets, stalls, leases, invoices, and reports.
2. Review resource relationships for cross-tenant references supplied in request bodies, especially logistics organizations, buyer/seller organizations, and shipment/order associations.
3. Review platform-admin bootstrap, assignment, MFA, token revocation, and session controls.
4. Add tenant-isolation integration tests against PostgreSQL, not only SQL compilation or mocked dependencies.
5. Verify the entire test suite and migration path in CI before considering this phase complete.

## Status

The public market-operator self-provisioning path has been closed in the API schema and handler. The remaining items are open; this document does not claim that all tenant-isolation risks have been eliminated.
