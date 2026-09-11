"""
analytics_engine.py
All financial calculation logic for FinTrack ZW.
Now supports date-range filtering and monthly comparison views.
"""

from datetime import datetime, timedelta, date
from collections import defaultdict
from app.models.business import BusinessRecord
from app.models.personal import PersonalRecord


# ── Helper ──────────────────────────────────────────────────────────────────

def _parse_date_range(period: str):
    """
    Converts a period string into a (start_date, end_date) tuple.
    period: 'all' | 'week' | 'month' | 'quarter' | 'year' | 'YYYY-MM' (specific month)
    Returns (None, None) for 'all'.
    """
    today = date.today()

    if period == 'week':
        start = today - timedelta(days=7)
        return start, today

    if period == 'month':
        start = today.replace(day=1)
        return start, today

    if period == 'quarter':
        start = today - timedelta(days=90)
        return start, today

    if period == 'year':
        start = today.replace(month=1, day=1)
        return start, today

    # Specific month: 'YYYY-MM'
    if len(period) == 7 and '-' in period:
        try:
            year, month = map(int, period.split('-'))
            start = date(year, month, 1)
            # Last day of that month
            if month == 12:
                end = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                end = date(year, month + 1, 1) - timedelta(days=1)
            return start, end
        except ValueError:
            pass

    return None, None  # 'all'


def _apply_date_filter(query, model, start, end):
    """Applies date filter to a SQLAlchemy query."""
    if start:
        query = query.filter(model.date >= start)
    if end:
        query = query.filter(model.date <= end)
    return query


# ── Business Summary ─────────────────────────────────────────────────────────

def get_business_summary(user_id: int, period: str = 'all') -> dict:
    start, end = _parse_date_range(period)

    base_q = BusinessRecord.query.filter_by(user_id=user_id)
    q = _apply_date_filter(base_q, BusinessRecord, start, end)
    records = q.order_by(BusinessRecord.date.desc()).all()

    total_sales    = sum(r.amount for r in records if r.record_type == 'sale')
    total_expenses = sum(r.amount for r in records if r.record_type == 'expense')
    profit         = total_sales - total_expenses

    # Expense breakdown by category (for doughnut chart)
    expense_cats = defaultdict(float)
    for r in records:
        if r.record_type == 'expense':
            expense_cats[r.category] += r.amount

    # Monthly trend — last 6 calendar months regardless of period filter
    # (always show trend so the chart never looks empty)
    monthly = _build_monthly_trend_business(user_id, months=6)

    return {
        'total_sales':    round(total_sales,    2),
        'total_expenses': round(total_expenses, 2),
        'profit':         round(profit,         2),
        'record_count':   len(records),
        'recent':         records[:10],
        'expense_cats':   dict(expense_cats),
        'monthly':        monthly,
        'period':         period,
    }


def _build_monthly_trend_business(user_id: int, months: int = 6) -> list:
    """Returns a list of dicts with {label, sales, expenses, profit} for each of the last N months."""
    today   = date.today()
    result  = []

    for i in range(months - 1, -1, -1):
        # Work out year/month for i months ago
        month = today.month - i
        year  = today.year
        while month <= 0:
            month += 12
            year  -= 1

        start = date(year, month, 1)
        if month == 12:
            end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(year, month + 1, 1) - timedelta(days=1)

        records = BusinessRecord.query.filter(
            BusinessRecord.user_id == user_id,
            BusinessRecord.date.between(start, end)
        ).all()

        sales    = sum(r.amount for r in records if r.record_type == 'sale')
        expenses = sum(r.amount for r in records if r.record_type == 'expense')

        result.append({
            'label':    start.strftime('%b %Y'),
            'sales':    round(sales,    2),
            'expenses': round(expenses, 2),
            'profit':   round(sales - expenses, 2),
        })

    return result


# ── Personal Summary ─────────────────────────────────────────────────────────

def get_personal_summary(user_id: int, period: str = 'all') -> dict:
    start, end = _parse_date_range(period)

    base_q = PersonalRecord.query.filter_by(user_id=user_id)
    q = _apply_date_filter(base_q, PersonalRecord, start, end)
    records = q.order_by(PersonalRecord.date.desc()).all()

    total_income   = sum(r.amount for r in records if r.record_type == 'income')
    total_spending = sum(r.amount for r in records if r.record_type == 'expense')
    savings        = total_income - total_spending
    savings_rate   = (savings / total_income * 100) if total_income > 0 else 0

    # Spending breakdown by category
    categories = defaultdict(float)
    for r in records:
        if r.record_type == 'expense':
            categories[r.category] += r.amount

    # Monthly trend
    monthly = _build_monthly_trend_personal(user_id, months=6)

    return {
        'total_income':   round(total_income,   2),
        'total_spending': round(total_spending, 2),
        'savings':        round(savings,        2),
        'savings_rate':   round(savings_rate,   1),
        'categories':     dict(categories),
        'record_count':   len(records),
        'recent':         records[:10],
        'monthly':        monthly,
        'period':         period,
    }


def _build_monthly_trend_personal(user_id: int, months: int = 6) -> list:
    today  = date.today()
    result = []

    for i in range(months - 1, -1, -1):
        month = today.month - i
        year  = today.year
        while month <= 0:
            month += 12
            year  -= 1

        start = date(year, month, 1)
        if month == 12:
            end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(year, month + 1, 1) - timedelta(days=1)

        records = PersonalRecord.query.filter(
            PersonalRecord.user_id == user_id,
            PersonalRecord.date.between(start, end)
        ).all()

        income   = sum(r.amount for r in records if r.record_type == 'income')
        spending = sum(r.amount for r in records if r.record_type == 'expense')

        result.append({
            'label':    start.strftime('%b %Y'),
            'income':   round(income,   2),
            'spending': round(spending, 2),
            'savings':  round(income - spending, 2),
        })

    return result


# ── Monthly Comparison ───────────────────────────────────────────────────────

def get_monthly_comparison(user_id: int) -> dict:
    """
    Compares this month vs last month for both business and personal.
    Returns percentage changes and absolute differences.
    """
    today      = date.today()
    this_month = today.strftime('%Y-%m')

    last_month_date = (today.replace(day=1) - timedelta(days=1))
    last_month      = last_month_date.strftime('%Y-%m')

    biz_this  = get_business_summary(user_id, period=this_month)
    biz_last  = get_business_summary(user_id, period=last_month)
    per_this  = get_personal_summary(user_id, period=this_month)
    per_last  = get_personal_summary(user_id, period=last_month)

    def pct_change(current, previous):
        if previous == 0:
            return 100.0 if current > 0 else 0.0
        return round(((current - previous) / abs(previous)) * 100, 1)

    return {
        'this_month_label': today.strftime('%B %Y'),
        'last_month_label': last_month_date.strftime('%B %Y'),
        'business': {
            'sales_this':      biz_this['total_sales'],
            'sales_last':      biz_last['total_sales'],
            'sales_change':    pct_change(biz_this['total_sales'], biz_last['total_sales']),
            'expenses_this':   biz_this['total_expenses'],
            'expenses_last':   biz_last['total_expenses'],
            'expenses_change': pct_change(biz_this['total_expenses'], biz_last['total_expenses']),
            'profit_this':     biz_this['profit'],
            'profit_last':     biz_last['profit'],
            'profit_change':   pct_change(biz_this['profit'], biz_last['profit']),
        },
        'personal': {
            'income_this':    per_this['total_income'],
            'income_last':    per_last['total_income'],
            'income_change':  pct_change(per_this['total_income'], per_last['total_income']),
            'spending_this':  per_this['total_spending'],
            'spending_last':  per_last['total_spending'],
            'spending_change':pct_change(per_this['total_spending'], per_last['total_spending']),
            'savings_this':   per_this['savings'],
            'savings_last':   per_last['savings'],
            'savings_change': pct_change(per_this['savings'], per_last['savings']),
        },
    }


# ── Cross Analysis ───────────────────────────────────────────────────────────

def get_cross_analysis(user_id: int, period: str = 'all', currency: str = 'USD') -> dict:
    biz = get_business_summary(user_id, period=period)
    per = get_personal_summary(user_id, period=period)

    insights   = []
    score      = 50  # base score

    profit   = biz['profit']
    spending = per['total_spending']
    savings  = per['savings']
    sav_rate = per['savings_rate']
    sales    = biz['total_sales']

    # Rule 1 — spending eating into profit
    if spending > profit and profit > 0:
        insights.append({
            'type': 'danger',
            'icon': '🚨',
            'text': f'Your personal spending ({currency} {spending:,.2f}) exceeds your business profit ({currency} {profit:,.2f}). You are running at a net loss.'
        })
        score -= 20

    # Rule 2 — profit exists but savings are zero or negative
    if profit > 0 and savings <= 0:
        insights.append({
            'type': 'warning',
            'icon': '⚠️',
            'text': 'Your business is profitable, but your personal savings are zero or negative. Consider transferring a portion of profits to savings.'
        })
        score -= 10

    # Rule 3 — low savings rate
    if 0 < sav_rate < 10:
        insights.append({
            'type': 'warning',
            'icon': '📉',
            'text': f'Your savings rate is only {sav_rate:.1f}%. Financial experts recommend saving at least 20% of income.'
        })
        score -= 5

    # Rule 4 — strong savings rate
    if sav_rate >= 20:
        insights.append({
            'type': 'success',
            'icon': '✅',
            'text': f'Excellent! Your savings rate is {sav_rate:.1f}%. You are building financial resilience.'
        })
        score += 15

    # Rule 5 — spending well within profit
    if profit > 0 and spending <= profit * 0.6:
        insights.append({
            'type': 'success',
            'icon': '💪',
            'text': f'Your personal spending is only {(spending/profit*100):.0f}% of your business profit — great discipline.'
        })
        score += 10

    # Rule 6 — top expense category info
    if biz['expense_cats']:
        top_cat = max(biz['expense_cats'], key=biz['expense_cats'].get)
        top_val = biz['expense_cats'][top_cat]
        pct     = (top_val / biz['total_expenses'] * 100) if biz['total_expenses'] > 0 else 0
        insights.append({
            'type': 'info',
            'icon': '📊',
            'text': f'Your largest business expense category is "{top_cat}" at {currency} {top_val:,.2f} ({pct:.0f}% of total expenses).'
        })

    # Rule 7 — no data at all
    if biz['record_count'] == 0 and per['record_count'] == 0:
        insights.append({
            'type': 'info',
            'icon': '👋',
            'text': 'No records found for this period. Add some transactions to see your financial insights.'
        })
        score = 0

    score = max(0, min(100, score))

    if score >= 80:
        label = 'Excellent'
    elif score >= 60:
        label = 'Good'
    elif score >= 40:
        label = 'Fair'
    else:
        label = 'Needs Attention'

    return {
        'business':     biz,
        'personal':     per,
        'insights':     insights,
        'health_score': score,
        'health_label': label,
        'period':       period,
    }
