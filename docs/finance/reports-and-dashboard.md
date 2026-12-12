# گزارش‌های مالی BazarNet
همه endpointها در محدوده سازمان میدان و با مجوز `finance.journals.read` هستند. مبالغ Decimal و به ریال‌اند.
- `GET /api/v1/organizations/{organization_id}/finance/reports/dashboard`
- `GET /api/v1/organizations/{organization_id}/finance/reports/trial-balance`
- `GET /api/v1/organizations/{organization_id}/finance/reports/profit-loss`
- `GET /api/v1/organizations/{organization_id}/finance/reports/daily-commission`
- `GET /api/v1/organizations/{organization_id}/finance/reports/settlements`
- `GET /api/v1/organizations/{organization_id}/finance/reports/counterparties/{counterparty_id}/statement?role=buyer|seller`
تاریخ‌ها inclusive؛ پیش‌فرض ابتدای ماه جاری تا امروز در Asia/Tehran. گردش خریدار فاکتور ناخالص بدهکار و دریافت قطعی بستانکار؛ گردش فروشنده مبلغ خالص فاکتور بدهکار و پرداخت قطعی تسویه بستانکار. تراز از اسناد posted و سود و زیان از حساب‌های درآمد/هزینه استخراج می‌شود. گزارش‌ها read-only هستند و دفترکل مرجع نهایی حسابداری است.
