from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models.user import User

auth_bp = Blueprint('auth', __name__)

COUNTRY_CODES = [
    ('zw', 'Zimbabwe'), ('za', 'South Africa'), ('zm', 'Zambia'),
    ('bw', 'Botswana'), ('mw', 'Malawi'), ('mz', 'Mozambique'),
    ('tz', 'Tanzania'), ('ke', 'Kenya'), ('ug', 'Uganda'),
    ('ng', 'Nigeria'), ('gh', 'Ghana'), ('us', 'United States'),
    ('gb', 'United Kingdom'), ('au', 'Australia'), ('ca', 'Canada'),
    ('in', 'India'), ('other', 'Other'),
]

BUSINESS_NICHES = [
    '', 'Agriculture', 'Construction', 'Education', 'Finance',
    'Food & Hospitality', 'Health', 'Manufacturing', 'Mining',
    'Retail', 'Tech', 'Tourism', 'Transport', 'Other',
]


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('analytics.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        mode     = request.form.get('mode', 'both')
        currency = request.form.get('currency', 'USD')

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')

        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('auth/register.html')

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')

        user = User(username=username, email=email, mode=mode, currency=currency)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash(f'Welcome to FinTrack ZW, {username}!', 'success')
        return redirect(url_for('analytics.dashboard'))

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('analytics.dashboard'))

    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password   = request.form.get('password', '')
        remember   = bool(request.form.get('remember'))

        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier.lower())
        ).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('analytics.dashboard'))

        flash('Invalid username/email or password.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        action = request.form.get('action', 'profile')

        if action == 'profile':
            current_user.mode          = request.form.get('mode', current_user.mode)
            current_user.currency      = request.form.get('currency', current_user.currency)
            current_user.theme         = request.form.get('theme', current_user.theme)
            current_user.nationality   = request.form.get('nationality', current_user.nationality)
            current_user.location      = request.form.get('location', current_user.location).strip()
            current_user.country_code  = request.form.get('country_code', current_user.country_code)
            current_user.business_niche= request.form.get('business_niche', current_user.business_niche)
            db.session.commit()
            flash('Settings saved successfully.', 'success')

        elif action == 'password':
            current_password = request.form.get('current_password', '')
            new_password     = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not current_user.check_password(current_password):
                flash('Current password is incorrect.', 'danger')
            elif len(new_password) < 6:
                flash('New password must be at least 6 characters.', 'danger')
            elif new_password != confirm_password:
                flash('New passwords do not match.', 'danger')
            else:
                current_user.set_password(new_password)
                db.session.commit()
                flash('Password changed successfully.', 'success')

        return redirect(url_for('auth.settings'))

    return render_template(
        'auth/settings.html',
        country_codes=COUNTRY_CODES,
        business_niches=BUSINESS_NICHES,
    )
