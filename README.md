# BazarNet

BazarNet is an enterprise platform for operating wholesale produce markets, connecting market management, stallholders, farmers, wholesale buyers, drivers, finance teams, and operational devices.

## Product baseline

- Pilot: Mashhad, Iran; designed for national expansion.
- Ownership: centralized platform with a hybrid business model.
- Deployment: hybrid cloud and on-premises edge nodes.
- Integrations: open, versioned APIs; digital weighbridges; license-plate recognition; receipt printers.
- Architecture: modular monolith first, with explicit boundaries for future service extraction.

## Repository status

The repository is being bootstrapped. See `docs/` for architecture and delivery decisions. The first implementation milestone establishes the backend, frontend, database migrations, local development environment, and automated checks.

## Planned stack

- Backend: Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic.
- Frontend: Next.js, React, TypeScript, Tailwind CSS.
- Data: PostgreSQL with PostGIS; Redis; RabbitMQ; S3-compatible object storage.
- Operations: Docker Compose, structured logs, metrics, tracing, and CI.

## Engineering principles

Financial records use decimal arithmetic and immutable posted journals. Every tenant-scoped query is authorized server-side. Edge synchronization is idempotent and auditable. Hardware integrations are isolated behind adapters. No device protocol or tax rule is assumed without vendor documentation or legal validation.

## License

License selection is pending. No license grant is implied by this repository until a license file is added.
