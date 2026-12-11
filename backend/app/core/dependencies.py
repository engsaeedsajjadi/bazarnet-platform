from uuid import UUID
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import MembershipRole, OrganizationMembership, Permission, RolePermission, User

bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    try:
        user_id = decode_access_token(credentials.credentials)
    except (jwt.PyJWTError, ValueError, TypeError):
        raise unauthorized
    user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None:
        raise unauthorized
    return user

def require_membership(organization_id: UUID, user: User, db: Session) -> OrganizationMembership | None:
    if user.is_platform_admin:
        return None
    membership = db.scalar(select(OrganizationMembership).where(
        OrganizationMembership.organization_id == organization_id,
        OrganizationMembership.user_id == user.id,
        OrganizationMembership.status == "active",
    ))
    if membership is None:
        raise HTTPException(status_code=403, detail="Active organization membership required")
    return membership

def require_permission(organization_id: UUID, user: User, db: Session, permission_code: str) -> None:
    membership = require_membership(organization_id, user, db)
    if user.is_platform_admin:
        return
    allowed = db.scalar(select(Permission.id).join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(MembershipRole, MembershipRole.role_id == RolePermission.role_id)
        .where(MembershipRole.membership_id == membership.id, Permission.code == permission_code))
    if allowed is None:
        raise HTTPException(status_code=403, detail=f"Missing permission: {permission_code}")
