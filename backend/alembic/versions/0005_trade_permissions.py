from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

revision = "0005_trade_permissions"
down_revision = "0004_trade_workflow"
branch_labels = None
depends_on = None

PERMISSIONS = [
    ("lots.read", "View produce lots"),
    ("lots.write", "Publish and manage produce lots"),
    ("orders.read", "View market orders"),
    ("orders.write", "Create and manage buyer orders"),
    ("orders.fulfill", "Confirm orders and record weigh tickets"),
]

def upgrade() -> None:
    permissions = sa.table("permissions", sa.column("id", postgresql.UUID(as_uuid=True)), sa.column("code", sa.String), sa.column("description", sa.String))
    rows = [{"id": uuid.uuid4(), "code": code, "description": description} for code, description in PERMISSIONS]
    op.bulk_insert(permissions, rows)
    op.execute(sa.text("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM roles r
        JOIN permissions p ON p.code IN ('lots.read','lots.write','orders.read','orders.write','orders.fulfill')
        WHERE r.code = 'owner'
        ON CONFLICT DO NOTHING
    """))

def downgrade() -> None:
    op.execute(sa.text("DELETE FROM role_permissions WHERE permission_id IN (SELECT id FROM permissions WHERE code IN ('lots.read','lots.write','orders.read','orders.write','orders.fulfill'))"))
    op.execute(sa.text("DELETE FROM permissions WHERE code IN ('lots.read','lots.write','orders.read','orders.write','orders.fulfill')"))
