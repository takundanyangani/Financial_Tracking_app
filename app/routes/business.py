from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date
from app import db
from app.models.business import BusinessRecord
from app.services.analytics_engine import get_business_summary
from app.validation import validate_record_form

business_bp = Blueprint('business', __name__, url_prefix='/business')

SALE_CATS    = ['Product Sales', 'Service Revenue', 'Consulting', 'Commission', 'Rental Income', 'Other Income']
EXPENSE_CATS = ['Rent', 'Stock / Inventory', 'Salaries', 'Transport', 'Utilities', 'Marketing', 'Equipment', 'Taxes', 'Loan Repayment', 'Other Expense']
CATEGORIES   = {'sale': SALE_CATS, 'expense': EXPENSE_CATS}

PERIOD_OPTIONS = [
    ('all',     'All Time'),
    ('week',    'Last 7 Days'),
    ('month',   'This Month'),
    ('quarter', 'Last 90 Days'),
    ('year',    'This Year'),
]


@business_bp.route('/')
@login_required
def index():
    period  = request.args.get('period', 'all')
    summary = get_business_summary(current_user.id, period=period)
    return render_template(
        'dashboard/business.html',
        summary=summary,
        sale_cats=SALE_CATS,
        expense_cats=EXPENSE_CATS,
        period_options=PERIOD_OPTIONS,
        current_period=period,
        today=date.today().isoformat(),
    )


@business_bp.route('/add', methods=['POST'])
@login_required
def add_record():
    values, error = validate_record_form(request.form, CATEGORIES)
    if error:
        flash(error, 'danger')
        return redirect(url_for('business.index'))

    db.session.add(BusinessRecord(user_id=current_user.id, **values))
    db.session.commit()
    flash(f'{values["record_type"].title()} of {current_user.currency} {values["amount"]:,.2f} added.', 'success')
    return redirect(url_for('business.index'))


@business_bp.route('/edit/<int:record_id>', methods=['GET', 'POST'])
@login_required
def edit_record(record_id):
    record = BusinessRecord.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        values, error = validate_record_form(request.form, CATEGORIES, current_category=record.category)
        if error:
            flash(error, 'danger')
        else:
            for field, value in values.items():
                setattr(record, field, value)
            db.session.commit()
            flash('Record updated successfully.', 'success')
            return redirect(url_for('business.index'))

    return render_template(
        'dashboard/edit_record.html',
        record=record,
        record_module='business',
        sale_cats=SALE_CATS,
        expense_cats=EXPENSE_CATS,
    )


@business_bp.route('/delete/<int:record_id>', methods=['POST'])
@login_required
def delete_record(record_id):
    record = BusinessRecord.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()
    db.session.delete(record)
    db.session.commit()
    flash('Record deleted.', 'info')
    return redirect(url_for('business.index'))
