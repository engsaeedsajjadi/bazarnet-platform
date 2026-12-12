from datetime import date,datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo
from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import Date,and_,func,select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user,require_permission
from app.models import FinanceAccount,FinancePayment,JournalEntry,JournalLine,Market,Organization,SettlementBatch,TradeInvoice,User
router=APIRouter(tags=["finance reports"]); TZ=ZoneInfo("Asia/Tehran")
def _dates(a:date|None,b:date|None):
 t=datetime.now(TZ).date(); a=a or t.replace(day=1); b=b or t
 if b<a or (b-a).days>3660: raise HTTPException(422,"Invalid report date range")
 return a,b
def _access(oid,user,db):
 if db.get(Organization,oid) is None: raise HTTPException(404,"Organization not found")
 require_permission(oid,user,db,"finance.journals.read")
def _require_counterparty_activity(invoices,payments):
 if not invoices and not payments: raise HTTPException(404,"Counterparty not found")
def _m(v): return Decimal(v or 0)
def _day(c): return func.timezone("Asia/Tehran",c).cast(Date)
def _jf(oid,a,b): return and_(JournalEntry.organization_id==oid,JournalEntry.status=="posted",JournalEntry.accounting_date.between(a,b))
def _jclosing(oid,b): return and_(JournalEntry.organization_id==oid,JournalEntry.status=="posted",JournalEntry.accounting_date<=b)
@router.get("/organizations/{organization_id}/finance/reports/dashboard")
def dashboard(organization_id:UUID,start_date:date|None=None,end_date:date|None=None,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
 _access(organization_id,user,db); a,b=_dates(start_date,end_date); mids=select(Market.id).where(Market.organization_id==organization_id)
 t=db.execute(select(func.coalesce(func.sum(TradeInvoice.gross_amount_irr),0),func.coalesce(func.sum(TradeInvoice.commission_irr),0)).where(TradeInvoice.market_id.in_(mids),_day(TradeInvoice.issued_at).between(a,b))).one()
 buyer_invoices=db.scalar(select(func.coalesce(func.sum(TradeInvoice.gross_amount_irr),0)).where(TradeInvoice.market_id.in_(mids),_day(TradeInvoice.issued_at)<=b))
 seller_invoices=db.scalar(select(func.coalesce(func.sum(TradeInvoice.net_payable_irr),0)).where(TradeInvoice.market_id.in_(mids),_day(TradeInvoice.issued_at)<=b))
 buyer_payments=db.scalar(select(func.coalesce(func.sum(FinancePayment.amount_irr),0)).where(FinancePayment.organization_id==organization_id,FinancePayment.direction=="inbound",FinancePayment.status=="confirmed",_day(FinancePayment.created_at)<=b))
 seller_payments=db.scalar(select(func.coalesce(func.sum(FinancePayment.amount_irr),0)).where(FinancePayment.organization_id==organization_id,FinancePayment.direction=="outbound",FinancePayment.status=="confirmed",_day(FinancePayment.created_at)<=b))
 reserved=db.scalar(select(func.coalesce(func.sum(TradeInvoice.seller_reserved_amount_irr),0)).where(TradeInvoice.market_id.in_(mids),_day(TradeInvoice.issued_at)<=b))
 s=db.execute(select(SettlementBatch.status,func.count(SettlementBatch.id),func.sum(SettlementBatch.total_amount_irr)).where(SettlementBatch.organization_id==organization_id,_day(SettlementBatch.created_at).between(a,b)).group_by(SettlementBatch.status)).all()
 d=db.execute(select(_day(TradeInvoice.issued_at),func.sum(TradeInvoice.commission_irr)).where(TradeInvoice.market_id.in_(mids),_day(TradeInvoice.issued_at).between(a,b)).group_by(_day(TradeInvoice.issued_at)).order_by(_day(TradeInvoice.issued_at))).all()
 x,y=db.execute(select(func.coalesce(func.sum(JournalLine.debit_irr),0),func.coalesce(func.sum(JournalLine.credit_irr),0)).join(JournalEntry,JournalEntry.id==JournalLine.journal_entry_id).where(_jf(organization_id,a,b))).one()
 return {"start_date":a,"end_date":b,"currency":"IRR","trade":{"gross_amount_irr":_m(t[0]),"commission_irr":_m(t[1]),"buyer_received_irr":_m(buyer_payments),"seller_payable_outstanding_irr":_m(seller_invoices)-_m(seller_payments),"seller_reserved_for_settlement_irr":_m(reserved),"buyer_receivable_outstanding_irr":_m(buyer_invoices)-_m(buyer_payments)},"settlements":{k:{"count":int(n),"amount_irr":_m(v)} for k,n,v in s},"journal_totals":{"debit_irr":_m(x),"credit_irr":_m(y)},"daily_commission":[{"date":day,"amount_irr":_m(v)} for day,v in d]}
@router.get("/organizations/{organization_id}/finance/reports/trial-balance")
def trial_balance(organization_id:UUID,start_date:date|None=None,end_date:date|None=None,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
 _access(organization_id,user,db); a,b=_dates(start_date,end_date)
 ledger=select(JournalLine.account_id.label("account_id"),func.sum(JournalLine.debit_irr).label("debit"),func.sum(JournalLine.credit_irr).label("credit")).join(JournalEntry,JournalEntry.id==JournalLine.journal_entry_id).where(_jclosing(organization_id,b)).group_by(JournalLine.account_id).subquery(); rows=db.execute(select(FinanceAccount.id,FinanceAccount.code,FinanceAccount.name,FinanceAccount.account_type,func.coalesce(ledger.c.debit,0),func.coalesce(ledger.c.credit,0)).outerjoin(ledger,ledger.c.account_id==FinanceAccount.id).where(FinanceAccount.organization_id==organization_id,FinanceAccount.is_active.is_(True)).order_by(FinanceAccount.code)).all()
 items=[]; td=Decimal(0); tc=Decimal(0)
 for aid,code,name,typ,d,c in rows:
  d=_m(d); c=_m(c); td+=d; tc+=c; z=d-c
  items.append({"account_id":aid,"code":code,"name":name,"account_type":typ,"debit_irr":d,"credit_irr":c,"debit_balance_irr":max(z,Decimal(0)),"credit_balance_irr":max(-z,Decimal(0))})
 return {"start_date":a,"end_date":b,"accounts":items,"total_debit_irr":td,"total_credit_irr":tc,"is_balanced":td==tc}
@router.get("/organizations/{organization_id}/finance/reports/profit-loss")
def profit_loss(organization_id:UUID,start_date:date|None=None,end_date:date|None=None,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
 _access(organization_id,user,db); a,b=_dates(start_date,end_date)
 rows=db.execute(select(FinanceAccount.id,FinanceAccount.code,FinanceAccount.name,FinanceAccount.account_type,func.sum(JournalLine.debit_irr),func.sum(JournalLine.credit_irr)).join(JournalLine,JournalLine.account_id==FinanceAccount.id).join(JournalEntry,JournalEntry.id==JournalLine.journal_entry_id).where(FinanceAccount.organization_id==organization_id,FinanceAccount.account_type.in_(["revenue","expense"]),_jf(organization_id,a,b)).group_by(FinanceAccount.id).order_by(FinanceAccount.code)).all()
 rev=[]; exp=[]; rt=Decimal(0); et=Decimal(0)
 for aid,code,name,typ,d,c in rows:
  val=_m(c)-_m(d) if typ=="revenue" else _m(d)-_m(c); (rev if typ=="revenue" else exp).append({"account_id":aid,"code":code,"name":name,"amount_irr":val})
  if typ=="revenue": rt+=val
  else: et+=val
 return {"start_date":a,"end_date":b,"revenue_accounts":rev,"expense_accounts":exp,"total_revenue_irr":rt,"total_expense_irr":et,"net_profit_irr":rt-et}
@router.get("/organizations/{organization_id}/finance/reports/daily-commission")
def daily_commission(organization_id:UUID,start_date:date|None=None,end_date:date|None=None,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
 _access(organization_id,user,db); a,b=_dates(start_date,end_date)
 rows=db.execute(select(_day(TradeInvoice.issued_at),func.count(TradeInvoice.id),func.sum(TradeInvoice.commission_irr)).join(Market,Market.id==TradeInvoice.market_id).where(Market.organization_id==organization_id,_day(TradeInvoice.issued_at).between(a,b)).group_by(_day(TradeInvoice.issued_at)).order_by(_day(TradeInvoice.issued_at))).all()
 return {"start_date":a,"end_date":b,"items":[{"date":d,"invoice_count":int(n),"commission_irr":_m(v)} for d,n,v in rows]}
@router.get("/organizations/{organization_id}/finance/reports/settlements")
def settlements_report(organization_id:UUID,start_date:date|None=None,end_date:date|None=None,settlement_status:Literal["pending","paid","cancelled"]|None=None,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
 _access(organization_id,user,db); a,b=_dates(start_date,end_date)
 q=select(SettlementBatch,Organization.name).join(Organization,Organization.id==SettlementBatch.seller_organization_id).where(SettlementBatch.organization_id==organization_id,_day(SettlementBatch.created_at).between(a,b))
 if settlement_status: q=q.where(SettlementBatch.status==settlement_status)
 rows=db.execute(q.order_by(SettlementBatch.created_at.desc()).limit(1000)).all()
 return {"start_date":a,"end_date":b,"items":[{"id":s.id,"batch_number":s.batch_number,"seller_organization_id":s.seller_organization_id,"seller_name":n,"total_amount_irr":_m(s.total_amount_irr),"status":s.status,"created_at":s.created_at} for s,n in rows]}
@router.get("/organizations/{organization_id}/finance/reports/counterparties/{counterparty_id}/statement")
def statement(organization_id:UUID,counterparty_id:UUID,role:Literal["buyer","seller"]=Query(...),start_date:date|None=None,end_date:date|None=None,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
 _access(organization_id,user,db)
 a,b=_dates(start_date,end_date); col=TradeInvoice.buyer_organization_id if role=="buyer" else TradeInvoice.seller_organization_id; amount=TradeInvoice.gross_amount_irr if role=="buyer" else TradeInvoice.net_payable_irr; direction="inbound" if role=="buyer" else "outbound"
 inv=db.scalars(select(TradeInvoice).join(Market,Market.id==TradeInvoice.market_id).where(Market.organization_id==organization_id,col==counterparty_id)).all()
 pay=db.scalars(select(FinancePayment).where(FinancePayment.organization_id==organization_id,FinancePayment.counterparty_organization_id==counterparty_id,FinancePayment.direction==direction,FinancePayment.status=="confirmed")).all()
 _require_counterparty_activity(inv,pay)
 cp=db.get(Organization,counterparty_id)
 if cp is None: raise HTTPException(404,"Counterparty not found")
 opening=sum((_m(getattr(i,amount.key)) for i in inv if i.issued_at.astimezone(TZ).date()<a),Decimal(0))-sum((_m(p.amount_irr) for p in pay if p.created_at.astimezone(TZ).date()<a),Decimal(0))
 ev=[]
 for i in inv:
  if a<=i.issued_at.astimezone(TZ).date()<=b: ev.append((i.issued_at,"invoice",i.invoice_number,_m(getattr(i,amount.key)),i.id))
 for p in pay:
  if a<=p.created_at.astimezone(TZ).date()<=b: ev.append((p.created_at,"payment",p.reference,_m(p.amount_irr),p.id))
 bal=opening; items=[{"date":a,"type":"opening_balance","reference":"OPENING","debit_irr":max(bal,Decimal(0)),"credit_irr":max(-bal,Decimal(0)),"balance_irr":bal}]
 for when,kind,ref,value,sid in sorted(ev,key=lambda z:(z[0],z[2])):
  debit,credit=(value,Decimal(0)) if kind=="invoice" else (Decimal(0),value); bal+=debit-credit
  items.append({"date":when.astimezone(TZ).date(),"type":kind,"reference":ref,"source_id":sid,"debit_irr":debit,"credit_irr":credit,"balance_irr":bal})
 return {"counterparty_id":counterparty_id,"counterparty_name":cp.name,"role":role,"start_date":a,"end_date":b,"opening_balance_irr":opening,"closing_balance_irr":bal,"currency":"IRR","items":items}
