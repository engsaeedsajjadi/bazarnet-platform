from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models import AuditLog, Market, Organization, User
from app.schemas import MarketCreate, MarketRead

router = APIRouter(prefix="/organizations/{organization_id}/markets", tags=["markets"])

@router.get("", response_model=list[MarketRead])
def list_markets(organization_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "markets.read")
    return list(db.scalars(select(Market).where(Market.organization_id == organization_id).order_by(Market.name)).all())

@router.post("", response_model=MarketRead, status_code=status.HTTP_201_CREATED)
def create_market(organization_id: UUID, payload: MarketCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "markets.write")
    organization = db.get(Organization, organization_id)
    if organization is None or not organization.is_active:
        raise HTTPException(status_code=404, detail="Organization not found")
    if organization.organization_type != "market_operator" and not user.is_platform_admin:\n        raise HTTPException(status_code=403, detail="Only market-operator organizations can create markets")\n    market = Market(organization_id=organization_id, name=payload.name, slug=payload.slug, city=payload.city, timezone=payload.timezone)
    db.add(market)
    try:
        db.flush()
        db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="market.created", resource_type="market", resource_id=str(market.id)))
        db.commit()
        db.refresh(market)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A market with this slug already exists")
    return market
