from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

revision = "0003_seed_permissions"
down_revision = "0002_market_ops"
branch_labels = None
depends_on = None

PERMISSIONS = [
    ("markets.read", "View markets and market configuration"),
    ("markets.write", "Create and manage markets"),
    ("stalls.read", "View stalls and lease records"),
    ("stalls.write", "Create and manage stalls"),
    ("leases.write", "Create and manage stall leases"),
]

def upgrade() -> None:
    permissions = sa.table("permissions", sa.column("id", postgresql.UUID(as_uuid=True)), sa.column("code", sa.String), sa.column("description", sa.String))
    op.bulk_insert(permissions, [{"id": uuid.uuid4(), "code": code, "description": description} for code, description in PERMISSIONS])

def downgrade() -> None:
    op.execute(sa.text("DELETE FROM role_permissions WHERE permission_id IN (SELECT id FROM permissions WHERE code IN ('markets.read','markets.write','stalls.read','stalls.write','leases.write'))"))
    op.execute(sa.text("DELETE FROM permissions WHERE code IN ('markets.read','markets.write','stalls.read','stalls.write','leases.write')"))
