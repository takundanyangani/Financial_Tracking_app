from datetime import date

import pytest
from werkzeug.datastructures import MultiDict

from app.validation import MAX_AMOUNT, clean_text, parse_amount, parse_optional_date, validate_record_form

CATEGORIES = {'sale': ['Product Sales'], 'expense': ['Rent']}


@pytest.mark.parametrize('raw, expected', [
    ('12.50', 12.5),
    ('0.01', 0.01),
    ('1000', 1000.0),
    (' 7.5 ', 7.5),
    (str(MAX_AMOUNT), float(MAX_AMOUNT)),
])
def test_valid_amounts(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize('raw', [
    '', None, 'abc', '0', '0.00', '-5', 'nan', 'NaN', 'inf', '-inf', '1e999', '12.345', str(MAX_AMOUNT + 1),
])
def test_invalid_amounts(raw):
    assert parse_amount(raw) is None


def test_parse_optional_date():
    assert parse_optional_date('') is None
    assert parse_optional_date('2026-09-11') == date(2026, 9, 11)
    for bad in ('11/09/2026', '9999-01-01', 'soon'):
        with pytest.raises(ValueError):
            parse_optional_date(bad)


def test_clean_text_collapses_whitespace_and_truncates():
    assert clean_text('  a   b \n c ', 200) == 'a b c'
    assert clean_text('x' * 300, 200) == 'x' * 200


def test_validate_record_form_checks_type_and_category_first():
    assert validate_record_form(MultiDict({'record_type': 'loan'}), CATEGORIES)[1] == 'Choose a valid record type.'
    form = MultiDict({'record_type': 'sale', 'category': 'Rent'})
    assert validate_record_form(form, CATEGORIES)[1] == 'Choose a valid category.'
