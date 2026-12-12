# Trade finance, invoices and settlements

## Monetary convention
All amounts are integer IRR. Commission is captured as basis points (1/100 of a percent) and rounded to the nearest rial using ROUND_HALF_UP. The commission rule is snapshotted on each issued invoice; changing the market rule does not alter historical invoices.

## Required account codes in the market-operator organization
- `1100`: cash/bank asset (debit normal balance)
- `1200`: buyer trade receivables (asset, debit)
- `2100`: seller trade payables (liability, credit)
- `4100`: market commission revenue (revenue, credit)

Invoices and payment flows fail closed if any required account is missing or inactive. Create these accounts through the Finance Accounts API.

## Workflows
1. Configure the market commission rate.
2. Complete an order through the existing weigh-ticket workflow.
3. Issue one invoice per seller represented in the order. The invoice journal debits buyer receivables for gross trade value, credits seller payables for net value, and credits commission revenue.
4. Record buyer receipts against invoices. Receipts reduce buyer receivables.
5. Create a seller settlement batch from outstanding invoices. Pay the batch in one exact-value payment; the journal debits seller payable and credits cash/bank.
6. Import bank statement lines by reference and amount. Exact matches are linked; unmatched lines remain available for follow-up.

## API
- `PUT /api/v1/markets/{market_id}/finance/commission-rule`
- `POST /api/v1/orders/{order_id}/finance/invoices`
- `GET /api/v1/organizations/{organization_id}/finance/invoices?seller=false`
- `POST /api/v1/organizations/{organization_id}/finance/invoices/{invoice_id}/payments`
- `POST /api/v1/organizations/{organization_id}/finance/settlements`
- `POST /api/v1/organizations/{organization_id}/finance/settlements/{batch_id}/payments`
- `POST /api/v1/organizations/{organization_id}/finance/bank-statements/reconcile`

## Boundaries
Payment records are operator-confirmed accounting events, not proof of a live bank transfer. No payment gateway or bank API is connected. Settlement batches currently require exact full-batch payment. Reconciliation uses exact reference, amount and direction matching; fuzzy matching, statement-file ingestion, refunds, and chargebacks are not included. Tax invoice requirements require separate legal/accounting validation.
