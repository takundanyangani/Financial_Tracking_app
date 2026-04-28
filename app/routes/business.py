from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date
from app import db
from app.models.business import BusinessRecord
from app.services.analytics_engine import get_business_summary

business_bp = Blueprint('business', __name__, url_prefix='/business')

SALE_CATS    = ['Product Sales', 'Service Revenue', 'Consulting', 'Commission', 'Rental Income', 'Other Income']
EXPENSE_CATS = ['Rent', 'Stock / Inventory', 'Salaries', 'Transport', 'Utilities', 'Marketing', 'Equipment', 'Taxes', 'Loan Repayment', 'Other Expense']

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
    )


@business_bp.route('/add', methods=['POST'])
@login_required
def add_record():
    try:
        record_type = request.form['record_type']
        category    = request.form['category']
        amount      = float(request.form['amount'])
        description = request.form.get('description', '').strip()
        record_date = date.fromisoformat(request.form.get('date') or str(date.today()))

        if amount <= 0:
            flash('Amount must be greater than zero.', 'danger')
            return redirect(url_for('business.index'))

        record = BusinessRecord(
            user_id=current_user.id,
            record_type=record_type,
            category=category,
            amount=amount,
            description=description,
            date=record_date,
        )
        db.session.add(record)
        db.session.commit()
        flash(f'{record_type.title()} of {current_user.currency} {amount:,.2f} added.', 'success')
    except (KeyError, ValueError) as e:
        flash(f'Invalid data: {e}', 'danger')

    return redirect(url_for('business.index'))


@business_bp.route('/edit/<int:record_id>', methods=['GET', 'POST'])
@login_required
def edit_record(record_id):
    record = BusinessRecord.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        try:
            record.record_type  = request.form['record_type']
            record.category     = request.form['category']
            record.amount       = float(request.form['amount'])
            record.description  = request.form.get('description', '').strip()
            record.date         = date.fromisoformat(request.form['date'])
            db.session.commit()
            flash('Record updated successfully.', 'success')
            return redirect(url_for('business.index'))
        except (KeyError, ValueError) as e:
            flash(f'Invalid data: {e}', 'danger')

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
