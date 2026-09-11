import re

from flask import Blueprint, render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.user import User
from app.security import (LOGIN_ATTEMPTS, LOGIN_WINDOW_SECONDS, is_rate_limited,
                          record_failed_attempt, safe_next_url)
from app.validation import clean_text

auth_bp = Blueprint('auth', __name__)

MIN_PASSWORD_LENGTH = 8
EMAIL_PATTERN = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

MODES  = ('business', 'personal', 'both')
THEMES = ('dark', 'light', 'system')
CURRENCIES = [('USD', 'US Dollar'), ('ZWG', 'Zimbabwe Gold'), ('ZAR', 'South African Rand')]
CURRENCY_CODES = {code for code, _ in CURRENCIES}

COUNTRY_CODES = [
    ('zw', 'Zimbabwe'), ('za', 'South Africa'), ('zm', 'Zambia'),
    ('bw', 'Botswana'), ('mw', 'Malawi'), ('mz', 'Mozambique'),
    ('tz', 'Tanzania'), ('ke', 'Kenya'), ('ug', 'Uganda'),
    ('ng', 'Nigeria'), ('gh', 'Ghana'), ('us', 'United States'),
    ('gb', 'United Kingdom'), ('au', 'Australia'), ('ca', 'Canada'),
    ('in', 'India'), ('other', 'Other'),
]
COUNTRY_CODE_VALUES = {code for code, _ in COUNTRY_CODES}

BUSINESS_NICHES = [
    '', 'Agriculture', 'Construction', 'Education', 'Finance',
    'Food & Hospitality', 'Health', 'Manufacturing', 'Mining',
    'Retail', 'Tech', 'Tourism', 'Transport', 'Other',
]


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    next_url = safe_next_url(request.values.get('next'))
    if current_user.is_authenticated:
        return redirect(next_url or url_for('analytics.dashboard'))

    form = {'username': '', 'email': '', 'mode': 'both', 'currency': 'USD'}
    if request.method == 'POST':
        form = {
            'username': clean_text(request.form.get('username'), 80),
            'email':    request.form.get('email', '').strip().lower(),
            'mode':     request.form.get('mode', 'both'),
            'currency': request.form.get('currency', 'USD'),
        }
        password = request.form.get('password', '')

        error = None
        if len(form['username']) < 2:
            error = 'Please enter a username of at least 2 characters.'
        elif len(form['email']) > 120 or not EMAIL_PATTERN.match(form['email']):
            error = 'Please enter a valid email address.'
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = f'Passwords need at least {MIN_PASSWORD_LENGTH} characters.'
        elif form['mode'] not in MODES or form['currency'] not in CURRENCY_CODES:
            error = 'Please choose a tracking mode and currency from the options.'
        elif User.query.filter_by(username=form['username']).first():
            error = 'That username is already taken.'
        elif User.query.filter_by(email=form['email']).first():
            error = 'That email is already registered. Try signing in instead.'

        if error is None:
            user = User(username=form['username'], email=form['email'], mode=form['mode'], currency=form['currency'])
            user.set_password(password)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:  # someone registered the same name/email a moment ago
                db.session.rollback()
                error = 'That username or email is already registered.'
            else:
                session.clear()
                login_user(user)
                flash(f'Welcome to FinTrack ZW, {user.username}!', 'success')
                return redirect(next_url or url_for('analytics.dashboard'))
        flash(error, 'danger')

    return render_template('auth/register.html', form=form, currencies=CURRENCIES,
                           next_url=next_url, min_password_length=MIN_PASSWORD_LENGTH)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    next_url = safe_next_url(request.values.get('next'))
    if current_user.is_authenticated:
        return redirect(next_url or url_for('analytics.dashboard'))

    identifier = ''
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        if is_rate_limited('login', LOGIN_ATTEMPTS, LOGIN_WINDOW_SECONDS):
            flash('Too many failed sign-in attempts. Please wait a few minutes and try again.', 'danger')
            return render_template('auth/login.html', identifier=identifier, next_url=next_url), 429

        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier.lower())
        ).first()

        if user and user.check_password(request.form.get('password', '')):
            session.clear()  # start a fresh session at sign-in
            login_user(user, remember=bool(request.form.get('remember')))
            return redirect(next_url or url_for('analytics.dashboard'))

        record_failed_attempt('login')
        flash('Invalid username/email or password.', 'danger')

    return render_template('auth/login.html', identifier=identifier, next_url=next_url)


@auth_bp.route('/logout', methods=['POST'])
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
            choices = {
                'mode':           request.form.get('mode', current_user.mode),
                'currency':       request.form.get('currency', current_user.currency),
                'theme':          request.form.get('theme', current_user.theme),
                'country_code':   request.form.get('country_code', current_user.country_code),
                'business_niche': request.form.get('business_niche', current_user.business_niche),
            }
            if (choices['mode'] not in MODES or choices['currency'] not in CURRENCY_CODES
                    or choices['theme'] not in THEMES or choices['country_code'] not in COUNTRY_CODE_VALUES
                    or choices['business_niche'] not in BUSINESS_NICHES):
                flash('Please choose each setting from its list of options.', 'danger')
            else:
                for field, value in choices.items():
                    setattr(current_user, field, value)
                current_user.nationality = clean_text(request.form.get('nationality', current_user.nationality), 80)
                current_user.location    = clean_text(request.form.get('location', current_user.location), 120)
                db.session.commit()
                flash('Settings saved successfully.', 'success')

        elif action == 'password':
            current_password = request.form.get('current_password', '')
            new_password     = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not current_user.check_password(current_password):
                flash('Current password is incorrect.', 'danger')
            elif len(new_password) < MIN_PASSWORD_LENGTH:
                flash(f'New password must be at least {MIN_PASSWORD_LENGTH} characters.', 'danger')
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
        currencies=CURRENCIES,
        min_password_length=MIN_PASSWORD_LENGTH,
    )


@auth_bp.route('/settings/theme', methods=['POST'])
@login_required
def save_theme():
    """Saves only the theme, for the quick toggle in the top bar."""
    theme = request.form.get('theme', '')
    if theme not in THEMES:
        return jsonify(ok=False, error='Unknown theme.'), 400
    current_user.theme = theme
    db.session.commit()
    return jsonify(ok=True, theme=theme)
