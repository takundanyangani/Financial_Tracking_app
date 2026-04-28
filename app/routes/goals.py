from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date
from app import db
from app.models.goal import Goal
from app.services.analytics_engine import get_business_summary, get_personal_summary

goals_bp = Blueprint('goals', __name__, url_prefix='/goals')

GOAL_CATEGORIES = [
    ('savings',       'Personal Savings Target'),
    ('revenue',       'Monthly Revenue Target'),
    ('expense_limit', 'Expense Limit (stay under)'),
    ('profit',        'Monthly Profit Target'),
]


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
        pass  # Don't crash if analytics fail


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
    try:
        title         = request.form['title'].strip()
        category      = request.form['category']
        target_amount = float(request.form['target_amount'])
        notes         = request.form.get('notes', '').strip()
        deadline_str  = request.form.get('deadline', '')
        deadline      = date.fromisoformat(deadline_str) if deadline_str else None

        if not title:
            flash('Goal title is required.', 'danger')
            return redirect(url_for('goals.index'))

        if target_amount <= 0:
            flash('Target amount must be greater than zero.', 'danger')
            return redirect(url_for('goals.index'))

        goal = Goal(
            user_id=current_user.id,
            title=title,
            category=category,
            target_amount=target_amount,
            notes=notes,
            deadline=deadline,
        )
        _sync_goal_progress(goal, current_user.id)
        db.session.add(goal)
        db.session.commit()
        flash(f'Goal "{title}" created!', 'success')
    except (KeyError, ValueError) as e:
        flash(f'Invalid input: {e}', 'danger')

    return redirect(url_for('goals.index'))


@goals_bp.route('/edit/<int:goal_id>', methods=['GET', 'POST'])
@login_required
def edit_goal(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        try:
            goal.title         = request.form['title'].strip()
            goal.category      = request.form['category']
            goal.target_amount = float(request.form['target_amount'])
            goal.notes         = request.form.get('notes', '').strip()
            deadline_str       = request.form.get('deadline', '')
            goal.deadline      = date.fromisoformat(deadline_str) if deadline_str else None
            goal.status        = request.form.get('status', goal.status)
            db.session.commit()
            flash('Goal updated.', 'success')
            return redirect(url_for('goals.index'))
        except (KeyError, ValueError) as e:
            flash(f'Invalid input: {e}', 'danger')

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
