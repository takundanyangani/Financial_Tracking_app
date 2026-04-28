from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date
from app import db
from app.models.personal import PersonalRecord
from app.services.analytics_engine import get_personal_summary

personal_bp = Blueprint('personal', __name__, url_prefix='/personal')

INCOME_CATS  = ['Salary', 'Freelance', 'Business Profit', 'Remittance', 'Investment Returns', 'Side Hustle', 'Other Income']
EXPENSE_CATS = ['Food & Groceries', 'Rent / Housing', 'Transport', 'Utilities', 'Healthcare', 'Education', 'Clothing', 'Entertainment', 'Savings Transfer', 'Loan Repayment', 'Other Expense']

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
    )


@personal_bp.route('/add', methods=['POST'])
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
            return redirect(url_for('personal.index'))

        record = PersonalRecord(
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

    return redirect(url_for('personal.index'))


@personal_bp.route('/edit/<int:record_id>', methods=['GET', 'POST'])
@login_required
def edit_record(record_id):
    record = PersonalRecord.query.filter_by(id=record_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        try:
            record.record_type  = request.form['record_type']
            record.category     = request.form['category']
            record.amount       = float(request.form['amount'])
            record.description  = request.form.get('description', '').strip()
            record.date         = date.fromisoformat(request.form['date'])
            db.session.commit()
            flash('Record updated successfully.', 'success')
            return redirect(url_for('personal.index'))
        except (KeyError, ValueError) as e:
            flash(f'Invalid data: {e}', 'danger')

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
