from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date
from app import db
from app.models.personal import PersonalRecord
from app.services.analytics_engine import get_personal_summary
from app.validation import validate_record_form

personal_bp = Blueprint('personal', __name__, url_prefix='/personal')

INCOME_CATS  = ['Salary', 'Freelance', 'Business Profit', 'Remittance', 'Investment Returns', 'Side Hustle', 'Other Income']
EXPENSE_CATS = ['Food & Groceries', 'Rent / Housing', 'Transport', 'Utilities', 'Healthcare', 'Education', 'Clothing', 'Entertainment', 'Savings Transfer', 'Loan Repayment', 'Other Expense']
CATEGORIES   = {'income': INCOME_CATS, 'expense': EXPENSE_CATS}

PERIOD_OPTIONS = [
    ('all',     'All Time'),
    ('week',    'Last 7 Days'),
    ('month',   'This Month'),
    ('quarter', 'Last 90 Days'),
    ('year',    'This Year'),
]


@personal_bp.route('/')
@login_required
def index():
    period  = request.args.get('period', 'all')
    summary = get_personal_summary(current_user.id, period=period)
    return render_template(
        'dashboard/personal.html',
        summary=summary,
        income_cats=INCOME_CATS,
        expense_cats=EXPENSE_CATS,
        period_options=PERIOD_OPTIONS,
        current_period=period,
        today=date.today().isoformat(),
    )


@personal_bp.route('/add', methods=['POST'])
@login_required
def add_record():
    values, error = validate_record_form(request.form, CATEGORIES)
    if error:
        flash(error, 'danger')
        return redirect(url_for('personal.index'))

    db.session.add(PersonalRecord(user_id=current_user.id, **values))
    db.session.commit()
    flash(f'{values["record_type"].title()} of {current_user.currency} {values["amount"]:,.2f} added.', 'success')
    return redirect(url_for('personal.index'))


@personal_bp.route('/edit/<int:record_id>', methods=['GET', 'POST'])
@login_required
def edit_record(record_id):
    record = PersonalRecord.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        values, error = validate_record_form(request.form, CATEGORIES, current_category=record.category)
        if error:
            flash(error, 'danger')
        else:
            for field, value in values.items():
                setattr(record, field, value)
            db.session.commit()
            flash('Record updated successfully.', 'success')
            return redirect(url_for('personal.index'))

    return render_template(
        'dashboard/edit_record.html',
        record=record,
        record_module='personal',
        income_cats=INCOME_CATS,
        expense_cats=EXPENSE_CATS,
    )


@personal_bp.route('/delete/<int:record_id>', methods=['POST'])
@login_required
def delete_record(record_id):
    record = PersonalRecord.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()
    db.session.delete(record)
    db.session.commit()
    flash('Record deleted.', 'info')
    return redirect(url_for('personal.index'))
