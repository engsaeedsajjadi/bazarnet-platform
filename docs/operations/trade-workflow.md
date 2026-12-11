# BazarNet trade and weighing workflow

## Implemented scope

This increment introduces produce lot publication, market order creation with stock reservation, idempotent order submission, controlled order state transitions, and manual weigh-ticket capture. It is an operational software workflow, not a financial settlement system.

## Seller supply

A market operator can publish a lot on behalf of an active supplier or stallholder organization. An authenticated supplier or stallholder owner can also publish lots for their own organization, provided they have the required organization permission. Lots carry product, grade, origin, harvest date, quantity in kilograms, reserved quantity, and unit price in Iranian rial. Available quantity is calculated as total minus reserved. Inventory reservation is performed under a PostgreSQL row lock.

## Buyer orders

A buyer organization creates an order with one or more lot lines. The API requires an Idempotency-Key header. Repeated submissions by the same buyer with the same key return the existing order. Each line snapshots product name and unit price at order time. Order totals use Decimal/Numeric values, never binary floating point.

## Order state machine

- pending -> confirmed or cancelled
- confirmed -> completed or cancelled
- completed and cancelled are terminal

Cancellation releases reserved quantities. Completion requires at least one weigh ticket. State transitions and stock changes are committed in one database transaction.

## Weighbridge MVP

The first increment supports manual gross/tare/net recording by an authorized market operator. The invariant is net = gross - tare. The capture method and optional device reference are stored for later hardware integration. No physical scale protocol or automated plate recognition is claimed as implemented.

## Explicit exclusions

This is not yet a double-entry accounting ledger, payment gateway, tax invoice, seller payout, freight dispatch, or hardware adapter. Those must be separate modules with reconciliation, audit, idempotency, and device certification.


## Quantity accounting

Lot quantities are split into original quantity, reserved quantity, and fulfilled quantity. Available stock is original minus reserved minus fulfilled. Cancellation releases reservations; completion transfers the order quantity from reserved to fulfilled. This prevents completed orders from becoming available for sale again.

Money is stored in integer Iranian rials. A quantity multiplied by the per-kilogram price is rounded to the nearest rial using half-up rounding before being persisted.


## Shipment lifecycle

A market operator can schedule one or more shipments against a confirmed order and assign an active logistics organization, vehicle plate, optional driver details, and planned timestamp. Lifecycle transitions are planned -> loading -> in_transit -> delivered; planned/loading shipments may be cancelled. Dispatch and delivery timestamps are recorded by the API. Delivery confirmation requires at least one weigh ticket linked to that shipment.

A weigh ticket may be linked to a shipment in loading or in_transit state. The vehicle plate must match the shipment record. Tickets remain associated with the parent order for aggregate weight reconciliation.

## Inventory movement history

Every lot publication, order reservation, cancellation release, and completed fulfillment creates an inventory movement record. Movement records are append-only at the API level and can be queried by market. The stock counters remain the current balance; movement rows provide an operational audit trail.
