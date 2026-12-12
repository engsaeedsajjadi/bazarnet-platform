# BazarNet

Enterprise platform for wholesale produce-market operations: market management, stallholders, farmers, wholesale buyers, drivers, finance teams, and connected devices.

## Product baseline
- Pilot: Mashhad, Iran; designed for national rollout.
- Ownership: centralized platform; hybrid business model.
- Deployment: hybrid cloud and on-premises edge nodes.
- Integrations: open APIs, digital weighbridges, license-plate recognition, and receipt printers.
- Architecture: modular monolith first; explicit boundaries for future extraction.

## Repository
- `backend/`: FastAPI application and database foundation.
- `frontend/`: Next.js RTL management interface.
- `docs/`: architecture and delivery roadmap.
- `docker-compose.yml`: local PostgreSQL/PostGIS, Redis, API, and web services.

## Local start
Copy `.env.example` to `.env`, replace `JWT_SECRET_KEY` with a secure random value, then run `docker compose up --build`. Apply migrations with `docker compose exec api alembic upgrade head`. API health: `http://localhost:8000/health/live`; frontend: `http://localhost:3000`.

## Operational API baseline\nThe API supports organization registration and login, current-user and organization listing, organization-scoped market creation and listing, stall registry, and basic stall-lease records. Market and stall endpoints enforce active organization membership and role permissions.\n\n## Engineering invariants
Tenant/resource authorization is server-side. Money and quantities use fixed-precision decimals. Posted financial journals are immutable. Edge synchronization is idempotent and auditable. Hardware integrations are isolated behind adapters. No device protocol or tax rule is assumed without vendor documentation or legal validation.

License selection is pending; no license grant is implied.


## Trade and weighing workflow

The current development branch also contains the first trade workflow: publish produce lots, create buyer orders using an idempotency key, reserve inventory under row locks, confirm/cancel/complete orders, and record manual gross/tare/net weigh tickets. Order quantities and prices use PostgreSQL Numeric/Decimal. Run `docker compose exec api alembic upgrade head` after pulling the branch to apply migrations through revision `0009_inventory_movements`.

Relevant endpoints:
- `GET/POST /api/v1/markets/{market_id}/lots` (lot listing requires an organization_id query parameter)
- `POST /api/v1/markets/{market_id}/orders` (requires `Idempotency-Key`)
- `GET /api/v1/markets/{market_id}/orders`
- `GET /api/v1/organizations/{organization_id}/orders`
- `PATCH /api/v1/orders/{order_id}/status`
- `POST /api/v1/orders/{order_id}/weigh-tickets`
- `GET /api/v1/orders/{order_id}/weigh-tickets`\n- `POST /api/v1/orders/{order_id}/shipments`\n- `GET /api/v1/orders/{order_id}/shipments`\n- `PATCH /api/v1/shipments/{shipment_id}/status`\n- `GET /api/v1/markets/{market_id}/inventory-movements`

This is not yet a financial settlement, tax invoice, payment gateway, or physical weighbridge driver.


The logistics increment adds shipment scheduling for confirmed orders, driver and vehicle metadata, shipment lifecycle tracking, shipment-linked weigh tickets, and read-only inventory movement history. The latest migration chain is `0009_inventory_movements`.
