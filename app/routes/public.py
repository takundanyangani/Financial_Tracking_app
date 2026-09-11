from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user
from app.seo import home_structured_data

public_bp = Blueprint('public', __name__)


@public_bp.route('/')
def index():
    """Public landing page; signed-in users go straight to their dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for('analytics.dashboard'))
    return render_template('public/index.html', structured_data=home_structured_data())
