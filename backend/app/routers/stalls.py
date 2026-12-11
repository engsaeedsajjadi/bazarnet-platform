from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models import AuditLog, Market, Organization, Stall, StallLease, User
from app.schemas import LeaseCreate, LeaseRead, StallCreate, StallRead

router = APIRouter(tags=["stalls and leases"])

def _market_access(market_id: UUID, user: User, db: Session, permission: str) -> Market:
    market = db.get(Market, market_id)
    if market is None or not market.is_active:
        raise HTTPException(status_code=404, detail="Market not found")
    require_permission(market.organization_id, user, db, permission)
    return market

@router.get("/markets/{market_id}/stalls", response_model=list[StallRead])
def list_stalls(market_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _market_access(market_id, user, db, "stalls.read")
    return list(db.scalars(select(Stall).where(Stall.market_id == market_id).order_by(Stall.code)).all())

@router.post("/markets/{market_id}/stalls", response_model=StallRead, status_code=status.HTTP_201_CREATED)
def create_stall(market_id: UUID, payload: StallCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    market = _market_access(market_id, user, db, "stalls.write")
    stall = Stall(market_id=market.id, code=payload.code.strip(), name=payload.name.strip(), area_sqm=payload.area_sqm)
    try:
        db.add(stall)
        db.flush()
        db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="stall.created", resource_type="stall", resource_id=str(stall.id)))
        db.commit()
        db.refresh(stall)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stall code already exists in this market")
    return stall

@router.get("/stalls/{stall_id}/leases", response_model=list[LeaseRead])
def list_leases(stall_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stall = db.get(Stall, stall_id)
    if stall is None:
        raise HTTPException(status_code=404, detail="Stall not found")
    _market_access(stall.market_id, user, db, "stalls.read")
    return list(db.scalars(select(StallLease).where(StallLease.stall_id == stall_id).order_by(StallLease.starts_at.desc())).all())

@router.post("/stalls/{stall_id}/leases", response_model=LeaseRead, status_code=status.HTTP_201_CREATED)
def create_lease(stall_id: UUID, payload: LeaseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stall = db.get(Stall, stall_id)
    if stall is None:
        raise HTTPException(status_code=404, detail="Stall not found")
    market = _market_access(stall.market_id, user, db, "leases.write")
    tenant = db.get(Organization, payload.organization_id)
    if tenant is None or not tenant.is_active or tenant.organization_type != "stallholder":
        raise HTTPException(status_code=422, detail="An active stallholder organization is required")
    if payload.ends_at and payload.ends_at <= payload.starts_at:
        raise HTTPException(status_code=422, detail="Lease end must be later than lease start")
    now = datetime.now(timezone.utc)
    lease_status = "active" if payload.starts_at <= now and (payload.ends_at is None or payload.ends_at > now) else "scheduled"
    lease = StallLease(stall_id=stall.id, organization_id=tenant.id, starts_at=payload.starts_at, ends_at=payload.ends_at, status=lease_status)
    try:
        db.add(lease)
        db.flush()
        if lease_status == "active":
            stall.status = "occupied"
        db.add(AuditLog(organization_id=market.organization_id, actor_user_id=user.id, action="stall.lease_created", resource_type="stall_lease", resource_id=str(lease.id)))
        db.commit()
        db.refresh(lease)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An active lease already exists for this stall")
    return lease
