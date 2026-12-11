# BazarNet API

FastAPI modular-monolith foundation. Install with `pip install -e ".[dev]"` from this directory. Run `uvicorn app.main:app --reload` and `pytest`. Schema changes must use Alembic migrations; do not use ORM create_all in production.
