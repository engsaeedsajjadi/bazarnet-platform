from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models import MembershipRole, Organization, OrganizationMembership, Permission, Role, RolePermission, User
from app.schemas import LoginRequest, OrganizationRead, RegisterRequest, TokenResponse, UserRead

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # Market-operator tenants require a trusted provisioning workflow.
    # Never allow public self-registration to create a privileged operator.
    if payload.organization_type == "market_operator":
        raise HTTPException(status_code=403, detail="Market operator organizations require platform-admin provisioning")
    email = payload.email.lower() if payload.email else None
    if email and db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email is already registered")
    if payload.phone_e164 and db.scalar(select(User.id).where(User.phone_e164 == payload.phone_e164)):
        raise HTTPException(status_code=409, detail="Phone number is already registered")
    if db.scalar(select(Organization.id).where(Organization.slug == payload.organization_slug)):
        raise HTTPException(status_code=409, detail="Organization slug is already in use")
    try:
        user = User(email=email, phone_e164=payload.phone_e164, password_hash=hash_password(payload.password), display_name=payload.display_name)
        organization = Organization(name=payload.organization_name, slug=payload.organization_slug, organization_type=payload.organization_type)
        db.add_all([user, organization])
        db.flush()
        membership = OrganizationMembership(organization_id=organization.id, user_id=user.id, status="active")
        owner_role = Role(organization_id=organization.id, code="owner", name="مالک سازمان", is_system=True)
        db.add_all([membership, owner_role])
        db.flush()
        db.add(MembershipRole(membership_id=membership.id, role_id=owner_role.id))
        permissions = db.scalars(select(Permission)).all()
        db.add_all([RolePermission(role_id=owner_role.id, permission_id=permission.id) for permission in permissions])
        db.commit()
        db.refresh(organization)
        return organization
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Account or organization already exists")

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    username = payload.username.strip()
    user = db.scalar(select(User).where(or_(User.email == username.lower(), User.phone_e164 == username)))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password", headers={"WWW-Authenticate": "Bearer"})
    settings = get_settings()
    return TokenResponse(access_token=create_access_token(user.id), expires_in=settings.access_token_minutes * 60)

@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user

@router.get("/organizations", response_model=list[OrganizationRead])
def my_organizations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(Organization).join(OrganizationMembership).where(
        OrganizationMembership.user_id == user.id,
        OrganizationMembership.status == "active",
        Organization.is_active.is_(True),
    )).all())
