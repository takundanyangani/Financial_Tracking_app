from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from app import db
from app.models.goal import Goal
from app.services.analytics_engine import get_business_summary, get_personal_summary
from app.validation import clean_text, parse_amount, parse_optional_date

goals_bp = Blueprint('goals', __name__, url_prefix='/goals')

GOAL_CATEGORIES = [
    ('savings',       'Personal Savings Target'),
    ('revenue',       'Monthly Revenue Target'),
    ('expense_limit', 'Expense Limit (stay under)'),
    ('profit',        'Monthly Profit Target'),
]
GOAL_CATEGORY_KEYS = {key for key, _ in GOAL_CATEGORIES}
GOAL_STATUSES = ('active', 'achieved', 'failed')


def _sync_goal_progress(goal: Goal, user_id: int):
    """
    Auto-update goal.current_amount from actual records.
    Only works for goals that map to a calculable value.
    """
    try:
        biz = get_business_summary(user_id, period='month')
        per = get_personal_summary(user_id, period='month')

        mapping = {
            'savings':       per['savings'],
            'revenue':       biz['total_sales'],
            'expense_limit': per['total_spending'],
            'profit':        biz['profit'],
        }
        goal.current_amount = mapping.get(goal.category, goal.current_amount)

        # Auto-mark achieved
        if goal.category == 'expense_limit':
            # For expense limits: achieved = spending UNDER the limit
            if goal.current_amount <= goal.target_amount:
                goal.status = 'achieved'
        else:
            if goal.current_amount >= goal.target_amount:
                goal.status = 'achieved'

        if goal.is_overdue and goal.status == 'active':
            goal.status = 'failed'

    except Exception:
        # Progress sync is a convenience; keep the page working but record what went wrong.
        current_app.logger.exception('Could not sync progress for goal %s', goal.id)


def _read_goal_form(form):
    """Returns (values, None) or (None, error_message)."""
    title = clean_text(form.get('title'), 200)
    if not title:
        return None, 'Goal title is required.'
    category = form.get('category', '')
    if category not in GOAL_CATEGORY_KEYS:
        return None, 'Choose a valid goal category.'
    target_amount = parse_amount(form.get('target_amount'))
    if target_amount is None:
        return None, 'Enter a target amount greater than 0 with no more than 2 decimal places.'
    try:
        deadline = parse_optional_date(form.get('deadline'))
    except ValueError:
        return None, 'Enter a valid deadline date.'
    return {
        'title': title,
        'category': category,
        'target_amount': target_amount,
        'deadline': deadline,
        'notes': clean_text(form.get('notes'), 500),
    }, None


@goals_bp.route('/')
@login_required
def index():
    goals = Goal.query.filter_by(user_id=current_user.id).order_by(Goal.created_at.desc()).all()

    # Sync progress for all active goals
    for g in goals:
        if g.status == 'active':
            _sync_goal_progress(g, current_user.id)
    db.session.commit()

    active   = [g for g in goals if g.status == 'active']
    achieved = [g for g in goals if g.status == 'achieved']
    failed   = [g for g in goals if g.status == 'failed']

    return render_template(
        'dashboard/goals.html',
        active=active,
        achieved=achieved,
        failed=failed,
        goal_categories=GOAL_CATEGORIES,
    )


@goals_bp.route('/add', methods=['POST'])
@login_required
def add_goal():
    values, error = _read_goal_form(request.form)
    if error:
        flash(error, 'danger')
        return redirect(url_for('goals.index'))

    goal = Goal(user_id=current_user.id, **values)
    _sync_goal_progress(goal, current_user.id)
    db.session.add(goal)
    db.session.commit()
    flash(f'Goal "{goal.title}" created!', 'success')
    return redirect(url_for('goals.index'))


@goals_bp.route('/edit/<int:goal_id>', methods=['GET', 'POST'])
@login_required
def edit_goal(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        values, error = _read_goal_form(request.form)
        status = request.form.get('status', goal.status)
        if error is None and status not in GOAL_STATUSES:
            error = 'Choose a valid status.'
        if error:
            flash(error, 'danger')
        else:
            for field, value in values.items():
                setattr(goal, field, value)
            goal.status = status
            db.session.commit()
            flash('Goal updated.', 'success')
            return redirect(url_for('goals.index'))

    return render_template(
        'dashboard/edit_goal.html',
        goal=goal,
        goal_categories=GOAL_CATEGORIES,
    )


@goals_bp.route('/delete/<int:goal_id>', methods=['POST'])
@login_required
def delete_goal(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()
    db.session.delete(goal)
    db.session.commit()
    flash('Goal deleted.', 'info')
    return redirect(url_for('goals.index'))
