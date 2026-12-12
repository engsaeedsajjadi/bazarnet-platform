from datetime import date
from decimal import Decimal
import pytest
from fastapi import HTTPException
from app.routers.reports import _dates,_m
def test_money(): assert _m(None)==Decimal(0) and _m(12)==Decimal(12)
def test_dates():
 with pytest.raises(HTTPException) as exc: _dates(date(2026,12,12),date(2026,12,1))
 assert exc.value.status_code==422
