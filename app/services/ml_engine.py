"""
ml_engine.py — Phase 4 Machine Learning for FinTrack ZW

Three capabilities:
1. Revenue / profit forecasting  (linear regression, next 3 months)
2. Anomaly detection             (z-score — flags unusually large transactions)
3. Spending trend analysis       (moving average — is spending going up or down?)

All functions degrade gracefully when data is insufficient (returns an
'insufficient_data' flag so the template can show a friendly message instead
of crashing).

Dependencies: numpy, scikit-learn  (add to requirements.txt)
"""

from datetime import date, timedelta
from collections import defaultdict

try:
    import numpy as np
    from sklearn.linear_model import LinearRegression
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False

from app.models.business import BusinessRecord
from app.models.personal import PersonalRecord


# ── Helpers ──────────────────────────────────────────────────────────────────

def _monthly_series(records, value_type: str, months: int = 12) -> list:
    """
    Builds a list of (month_index, total_amount) pairs covering the last N months.
    month_index is 0 for the oldest month, increasing toward the present.
    value_type: 'sale' | 'expense' | 'income'
    """
    today  = date.today()
    totals = {}

    for i in range(months - 1, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        key = (y, m)
        totals[key] = 0.0

    for r in records:
        if r.record_type == value_type:
            key = (r.date.year, r.date.month)
            if key in totals:
                totals[key] += r.amount

    # Convert to sorted list of values
    sorted_keys = sorted(totals.keys())
    return [totals[k] for k in sorted_keys], [
        date(k[0], k[1], 1).strftime('%b %Y') for k in sorted_keys
    ]


def _month_labels_future(n: int) -> list:
    """Returns labels like ['Jun 2025', 'Jul 2025', ...] for the next N months."""
    today  = date.today()
    labels = []
    for i in range(1, n + 1):
        m = today.month + i
        y = today.year
        while m > 12:
            m -= 12
            y += 1
        labels.append(date(y, m, 1).strftime('%b %Y'))
    return labels


# ── 1. Revenue / Profit Forecasting ─────────────────────────────────────────

def forecast_revenue(user_id: int, months_ahead: int = 3) -> dict:
    """
    Uses linear regression on the last 12 months of sales data
    to predict the next `months_ahead` months of revenue.

    Returns:
        {
          sufficient_data: bool,
          historical_labels: [...],
          historical_values: [...],
          forecast_labels:   [...],
          forecast_values:   [...],   # rounded floats
          trend: 'up' | 'down' | 'flat',
          trend_pct: float,           # % change per month on average
          r2_score: float,            # model fit quality 0–1
        }
    """
    if not ML_AVAILABLE:
        return {'sufficient_data': False, 'reason': 'ML libraries not installed'}

    records = BusinessRecord.query.filter_by(user_id=user_id).all()
    values, labels = _monthly_series(records, 'sale', months=12)

    # Need at least 3 months of non-zero data
    nonzero = [v for v in values if v > 0]
    if len(nonzero) < 3:
        return {'sufficient_data': False, 'reason': 'Need at least 3 months of sales data to forecast.'}

    X = np.array(range(len(values))).reshape(-1, 1)
    y = np.array(values)

    model = LinearRegression()
    model.fit(X, y)

    r2 = float(model.score(X, y))

    # Predict future months
    future_X  = np.array(range(len(values), len(values) + months_ahead)).reshape(-1, 1)
    forecast  = [max(0.0, round(v, 2)) for v in model.predict(future_X)]
    f_labels  = _month_labels_future(months_ahead)

    # Trend direction
    slope = float(model.coef_[0])
    if slope > 5:
        trend = 'up'
    elif slope < -5:
        trend = 'down'
    else:
        trend = 'flat'

    avg_revenue = float(np.mean(y)) if float(np.mean(y)) > 0 else 1
    trend_pct   = round((slope / avg_revenue) * 100, 1)

    return {
        'sufficient_data':   True,
        'historical_labels': labels,
        'historical_values': [round(v, 2) for v in values],
        'forecast_labels':   f_labels,
        'forecast_values':   forecast,
        'trend':             trend,
        'trend_pct':         trend_pct,
        'r2_score':          round(r2, 2),
    }


def forecast_profit(user_id: int, months_ahead: int = 3) -> dict:
    """Same as forecast_revenue but for net profit (sales minus expenses)."""
    if not ML_AVAILABLE:
        return {'sufficient_data': False, 'reason': 'ML libraries not installed'}

    records = BusinessRecord.query.filter_by(user_id=user_id).all()
    sales,    labels = _monthly_series(records, 'sale',    months=12)
    expenses, _      = _monthly_series(records, 'expense', months=12)
    profits          = [s - e for s, e in zip(sales, expenses)]

    nonzero = [v for v in profits if v != 0]
    if len(nonzero) < 3:
        return {'sufficient_data': False, 'reason': 'Need at least 3 months of profit data to forecast.'}

    X = np.array(range(len(profits))).reshape(-1, 1)
    y = np.array(profits)

    model = LinearRegression()
    model.fit(X, y)

    future_X = np.array(range(len(profits), len(profits) + months_ahead)).reshape(-1, 1)
    forecast = [round(v, 2) for v in model.predict(future_X)]
    f_labels = _month_labels_future(months_ahead)

    slope    = float(model.coef_[0])
    avg      = float(np.mean(y)) if float(np.mean(y)) != 0 else 1
    trend    = 'up' if slope > 5 else ('down' if slope < -5 else 'flat')
    t_pct    = round((slope / abs(avg)) * 100, 1)

    return {
        'sufficient_data':   True,
        'historical_labels': labels,
        'historical_values': [round(v, 2) for v in profits],
        'forecast_labels':   f_labels,
        'forecast_values':   forecast,
        'trend':             trend,
        'trend_pct':         t_pct,
        'r2_score':          round(float(model.score(X, y)), 2),
    }


# ── 2. Anomaly Detection ──────────────────────────────────────────────────────

def detect_anomalies(user_id: int, z_threshold: float = 2.0) -> dict:
    """
    Flags transactions whose amount is more than `z_threshold` standard
    deviations above the mean for their record_type.

    A z-score of 2 means the value is in the top ~2.5% — unusually high.

    Returns:
        {
          sufficient_data: bool,
          business_anomalies: [BusinessRecord, ...],
          personal_anomalies: [PersonalRecord, ...],
          summary: str,
        }
    """
    if not ML_AVAILABLE:
        return {'sufficient_data': False, 'reason': 'ML libraries not installed'}

    biz_records = BusinessRecord.query.filter_by(user_id=user_id).all()
    per_records = PersonalRecord.query.filter_by(user_id=user_id).all()

    def flag_anomalies(records):
        if len(records) < 5:
            return []
        amounts = np.array([r.amount for r in records])
        mean    = np.mean(amounts)
        std     = np.std(amounts)
        if std == 0:
            return []
        z_scores = (amounts - mean) / std
        return [r for r, z in zip(records, z_scores) if z > z_threshold]

    biz_anom = flag_anomalies(biz_records)
    per_anom = flag_anomalies(per_records)
    total    = len(biz_anom) + len(per_anom)

    return {
        'sufficient_data':    True,
        'business_anomalies': sorted(biz_anom, key=lambda r: r.amount, reverse=True)[:10],
        'personal_anomalies': sorted(per_anom, key=lambda r: r.amount, reverse=True)[:10],
        'total_flagged':      total,
        'summary': (
            f'{total} unusually large transaction(s) detected across your records.'
            if total > 0
            else 'No anomalous transactions detected — your spending patterns look consistent.'
        ),
    }


# ── 3. Spending Trend Analysis ────────────────────────────────────────────────

def analyse_spending_trend(user_id: int) -> dict:
    """
    Computes a 3-month moving average of personal spending
    and determines whether it is trending up, down, or flat.

    Returns:
        {
          sufficient_data: bool,
          labels: [...],
          raw_spending: [...],
          moving_avg: [...],      # 3-month MA (None for first 2 points)
          trend: 'up'|'down'|'flat',
          message: str,
        }
    """
    if not ML_AVAILABLE:
        return {'sufficient_data': False, 'reason': 'ML libraries not installed'}

    records          = PersonalRecord.query.filter_by(user_id=user_id).all()
    spending, labels = _monthly_series(records, 'expense', months=9)

    nonzero = [v for v in spending if v > 0]
    if len(nonzero) < 3:
        return {'sufficient_data': False, 'reason': 'Need at least 3 months of spending data.'}

    arr = np.array(spending, dtype=float)

    # 3-month moving average
    ma = []
    for i in range(len(arr)):
        if i < 2:
            ma.append(None)
        else:
            ma.append(round(float(np.mean(arr[i-2:i+1])), 2))

    # Trend: compare last MA value to the one 3 months before it
    valid_ma = [v for v in ma if v is not None]
    if len(valid_ma) >= 2:
        delta = valid_ma[-1] - valid_ma[0]
        avg   = float(np.mean(arr)) or 1
        # The page shows a matching icon next to each message, so the text has none.
        if delta > avg * 0.05:
            trend   = 'up'
            message = 'Your personal spending has been rising over recent months. Consider reviewing your budget.'
        elif delta < -avg * 0.05:
            trend   = 'down'
            message = 'Great work — your personal spending has been declining over recent months.'
        else:
            trend   = 'flat'
            message = 'Your spending is relatively stable month to month.'
    else:
        trend   = 'flat'
        message = 'Not enough data for a trend conclusion yet.'

    return {
        'sufficient_data': True,
        'labels':          labels,
        'raw_spending':    [round(v, 2) for v in spending],
        'moving_avg':      ma,
        'trend':           trend,
        'message':         message,
    }


# ── Combined ML Summary ───────────────────────────────────────────────────────

def get_ml_summary(user_id: int) -> dict:
    """
    Returns all ML analyses in one call.
    Each sub-result has a 'sufficient_data' flag — templates check this
    before rendering charts.
    """
    return {
        'revenue_forecast':  forecast_revenue(user_id),
        'profit_forecast':   forecast_profit(user_id),
        'anomalies':         detect_anomalies(user_id),
        'spending_trend':    analyse_spending_trend(user_id),
    }
