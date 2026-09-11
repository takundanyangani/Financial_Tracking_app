"""
validation.py — input checks shared by the Business, Personal and Goals forms.

Every value that reaches the database goes through these helpers, so a hand-crafted
POST request can't store a negative amount, an unknown category or a date in year 9999.
"""
import math
from datetime import date
from decimal import Decimal, InvalidOperation

MAX_AMOUNT = 1_000_000_000  # far beyond any single transaction an informal business records
EARLIEST_DATE = date(1990, 1, 1)
LATEST_DATE = date(2100, 12, 31)


def parse_amount(raw):
    """
    Convert the text from an amount field (e.g. "12.50") into a float, or return None if invalid.

    Rules: must be a real number (not "nan" or "inf"), greater than 0, at most MAX_AMOUNT,
    and have no more than 2 decimal places. The result is what gets stored, so return it
    already rounded to cents, e.g. parse_amount(" 1,250.5 ") -> 1250.5 or None — your call
    whether thousands separators like "1,250" are accepted.
    """

    raw = (raw or '').strip().replace(',', '') 

    try:
      value = Decimal(raw)
    except InvalidOperation:
      return None
        
    # Step 3 — reject non-finite numbers, non-positive numbers, and amounts over MAX_AMOUNT
    if not value.is_finite() or value <= 0 or value > MAX_AMOUNT:
        return None
        
    # Step 4 — reject more than 2 decimal places and return as a float
    quantized = value.quantize(Decimal('0.01'))
    if quantized != value:
        return None
        
    return float(value)


def parse_optional_date(raw):
    """'' -> None; 'YYYY-MM-DD' within a sensible range -> date; anything else raises ValueError."""
    raw = (raw or '').strip()
    if not raw:
        return None
    parsed = date.fromisoformat(raw)
    if not EARLIEST_DATE <= parsed <= LATEST_DATE:
        raise ValueError('date out of range')
    return parsed


def clean_text(raw, max_length):
    """Collapse whitespace and cut to the column's maximum length."""
    return ' '.join((raw or '').split())[:max_length]


def validate_record_form(form, categories_by_type, current_category=None):
    """
    Check an add/edit record form. categories_by_type maps each record type to its category list,
    e.g. {'sale': [...], 'expense': [...]}. current_category lets an edit keep a category that
    has since been removed from the list.

    Returns (values, None) on success or (None, error_message).
    """
    record_type = form.get('record_type', '')
    if record_type not in categories_by_type:
        return None, 'Choose a valid record type.'

    category = form.get('category', '')
    if category not in categories_by_type[record_type] and category != current_category:
        return None, 'Choose a valid category.'

    amount = parse_amount(form.get('amount'))
    if amount is None:
        return None, 'Enter an amount greater than 0 with no more than 2 decimal places.'

    try:
        record_date = parse_optional_date(form.get('date')) or date.today()
    except ValueError:
        return None, 'Enter a valid date.'

    return {
        'record_type': record_type,
        'category': category,
        'amount': amount,
        'date': record_date,
        'description': clean_text(form.get('description'), 200),
    }, None
