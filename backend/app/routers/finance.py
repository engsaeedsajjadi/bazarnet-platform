from datetime import date, datetime, timezone
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models import AccountingPeriod, AuditLog, FinanceAccount, JournalEntry, JournalLine, User
from app.finance_schemas import AccountingPeriodCreate, AccountingPeriodRead, FinanceAccountCreate, FinanceAccountRead, JournalCreate, JournalRead

router = APIRouter(tags=["finance"])


@router.post("/organizations/{organization_id}/finance/accounts", response_model=FinanceAccountRead, status_code=status.HTTP_201_CREATED)
def create_account(organization_id: UUID, payload: FinanceAccountCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.accounts.manage")
    account = FinanceAccount(organization_id=organization_id, code=payload.code, name=payload.name.strip(), account_type=payload.account_type, normal_balance=payload.normal_balance)
    db.add(account)
    try:
        db.flush()
        db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.account.created", resource_type="finance_account", resource_id=str(account.id)))
        db.commit()
        db.refresh(account)
        return account
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Account code already exists in this organization")


@router.get("/organizations/{organization_id}/finance/accounts", response_model=list[FinanceAccountRead])
def list_accounts(organization_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.accounts.read")
    return list(db.scalars(select(FinanceAccount).where(FinanceAccount.organization_id == organization_id).order_by(FinanceAccount.code)).all())


@router.post("/organizations/{organization_id}/finance/periods", response_model=AccountingPeriodRead, status_code=status.HTTP_201_CREATED)
def create_period(organization_id: UUID, payload: AccountingPeriodCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.periods.manage")
    overlap = db.scalar(select(AccountingPeriod.id).where(AccountingPeriod.organization_id == organization_id, AccountingPeriod.starts_on <= payload.ends_on, AccountingPeriod.ends_on >= payload.starts_on))
    if overlap:
        raise HTTPException(status_code=409, detail="Accounting period overlaps an existing period")
    period = AccountingPeriod(organization_id=organization_id, code=payload.code, starts_on=payload.starts_on, ends_on=payload.ends_on)
    db.add(period)
    try:
        db.flush()
        db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.period.created", resource_type="accounting_period", resource_id=str(period.id)))
        db.commit()
        db.refresh(period)
        return period
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Accounting period code already exists")


@router.get("/organizations/{organization_id}/finance/periods", response_model=list[AccountingPeriodRead])
def list_periods(organization_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.journals.read")
    return list(db.scalars(select(AccountingPeriod).where(AccountingPeriod.organization_id == organization_id).order_by(AccountingPeriod.starts_on.desc())).all())


@router.post("/organizations/{organization_id}/finance/periods/{period_id}/close", response_model=AccountingPeriodRead)
def close_period(organization_id: UUID, period_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.periods.manage")
    period = db.scalar(select(AccountingPeriod).where(AccountingPeriod.id == period_id, AccountingPeriod.organization_id == organization_id).with_for_update())
    if period is None:
        raise HTTPException(status_code=404, detail="Accounting period not found")
    if period.status == "closed":
        return period
    period.status = "closed"
    period.closed_at = datetime.now(timezone.utc)
    period.closed_by_user_id = user.id
    db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.period.closed", resource_type="accounting_period", resource_id=str(period.id)))
    db.commit()
    db.refresh(period)
    return period


@router.post("/organizations/{organization_id}/finance/journals", response_model=JournalRead, status_code=status.HTTP_201_CREATED)
def post_journal(organization_id: UUID, payload: JournalCreate, idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.journals.post")
    existing = db.scalar(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.organization_id == organization_id, JournalEntry.idempotency_key == idempotency_key))
    if existing:
        return existing
    period = db.scalar(select(AccountingPeriod).where(AccountingPeriod.id == payload.accounting_period_id, AccountingPeriod.organization_id == organization_id).with_for_update())
    if period is None:
        raise HTTPException(status_code=404, detail="Accounting period not found")
    if period.status != "open" or not (period.starts_on <= payload.accounting_date <= period.ends_on):
        raise HTTPException(status_code=409, detail="Journal date must belong to an open accounting period")
    account_ids = {line.account_id for line in payload.lines}
    accounts = list(db.scalars(select(FinanceAccount).where(FinanceAccount.organization_id == organization_id, FinanceAccount.id.in_(account_ids), FinanceAccount.is_active.is_(True))).all())
    if len(accounts) != len(account_ids):
        raise HTTPException(status_code=422, detail="Every journal account must be active and belong to this organization")
    entry = JournalEntry(organization_id=organization_id, accounting_period_id=period.id, entry_number="JE-" + uuid4().hex[:12].upper(), accounting_date=payload.accounting_date, description=payload.description.strip(), idempotency_key=idempotency_key, created_by_user_id=user.id)
    entry.lines = [JournalLine(account_id=line.account_id, description=line.description, debit_irr=line.debit_irr, credit_irr=line.credit_irr) for line in payload.lines]
    db.add(entry)
    try:
        db.flush()
        db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.journal.posted", resource_type="journal_entry", resource_id=str(entry.id)))
        db.commit()
        return db.scalar(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.id == entry.id))
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.organization_id == organization_id, JournalEntry.idempotency_key == idempotency_key))
        if existing:
            return existing
        raise HTTPException(status_code=409, detail="Journal could not be posted; retry with the same idempotency key")


@router.get("/organizations/{organization_id}/finance/journals", response_model=list[JournalRead])
def list_journals(organization_id: UUID, limit: int = 100, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.journals.read")
    return list(db.scalars(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.organization_id == organization_id).order_by(JournalEntry.accounting_date.desc(), JournalEntry.posted_at.desc()).limit(max(1, min(limit, 500)))).all())


@router.post("/organizations/{organization_id}/finance/journals/{journal_id}/reverse", response_model=JournalRead, status_code=status.HTTP_201_CREATED)
def reverse_journal(organization_id: UUID, journal_id: UUID, idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_permission(organization_id, user, db, "finance.journals.post")
    original = db.scalar(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.id == journal_id, JournalEntry.organization_id == organization_id))
    if original is None:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    existing = db.scalar(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.organization_id == organization_id, JournalEntry.idempotency_key == idempotency_key))
    if existing:
        return existing
    if original.reversal_of_id is not None:
        raise HTTPException(status_code=409, detail="A reversal journal cannot itself be reversed")
    if db.scalar(select(JournalEntry.id).where(JournalEntry.reversal_of_id == original.id)):
        raise HTTPException(status_code=409, detail="Journal entry has already been reversed")
    today = datetime.now(ZoneInfo("Asia/Tehran")).date()
    period = db.scalar(select(AccountingPeriod).where(AccountingPeriod.organization_id == organization_id, AccountingPeriod.status == "open", AccountingPeriod.starts_on <= today, AccountingPeriod.ends_on >= today).with_for_update())
    if period is None:
        raise HTTPException(status_code=409, detail="No open accounting period covers today's date")
    reversal = JournalEntry(organization_id=organization_id, accounting_period_id=period.id, entry_number="JE-" + uuid4().hex[:12].upper(), accounting_date=today, description=f"Reversal of {original.entry_number}: {original.description}"[:500], idempotency_key=idempotency_key, reversal_of_id=original.id, created_by_user_id=user.id)
    reversal.lines = [JournalLine(account_id=line.account_id, description=f"Reversal: {line.description or original.entry_number}"[:255], debit_irr=line.credit_irr, credit_irr=line.debit_irr) for line in original.lines]
    db.add(reversal)
    try:
        db.flush()
        db.add(AuditLog(organization_id=organization_id, actor_user_id=user.id, action="finance.journal.reversed", resource_type="journal_entry", resource_id=str(reversal.id)))
        db.commit()
        return db.scalar(select(JournalEntry).options(selectinload(JournalEntry.lines)).where(JournalEntry.id == reversal.id))
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Journal reversal conflicts with an existing reversal")
