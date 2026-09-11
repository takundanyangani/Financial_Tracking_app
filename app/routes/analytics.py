import re

from flask import Blueprint, render_template, request, send_file, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from io import BytesIO
from app.services.analytics_engine import get_cross_analysis, get_monthly_comparison
from app.services.ml_engine import get_ml_summary
from app.services.pdf_service import generate_report_pdf, PDF_AVAILABLE

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')

PERIOD_OPTIONS = [
    ('all',     'All Time'),
    ('week',    'Last 7 Days'),
    ('month',   'This Month'),
    ('quarter', 'Last 90 Days'),
    ('year',    'This Year'),
]


@analytics_bp.route('/dashboard')
@login_required
def dashboard():
    period = request.args.get('period', 'month')
    data   = get_cross_analysis(current_user.id, period=period, currency=current_user.currency)
    return render_template(
        'dashboard/home.html',
        data=data,
        period_options=PERIOD_OPTIONS,
        current_period=period,
    )


@analytics_bp.route('/report')
@login_required
def report():
    period     = request.args.get('period', 'all')
    cross_data = get_cross_analysis(current_user.id, period=period, currency=current_user.currency)
    comparison = get_monthly_comparison(current_user.id)
    ml_data    = get_ml_summary(current_user.id)

    return render_template(
        'dashboard/analytics.html',
        data=cross_data,
        comparison=comparison,
        ml=ml_data,
        period_options=PERIOD_OPTIONS,
        current_period=period,
        pdf_available=PDF_AVAILABLE,
    )


@analytics_bp.route('/report/export-pdf')
@login_required
def export_pdf():
    if not PDF_AVAILABLE:
        flash('PDF export is unavailable. Run: pip install reportlab', 'danger')
        return redirect(url_for('analytics.report'))

    period     = request.args.get('period', 'all')
    cross_data = get_cross_analysis(current_user.id, period=period, currency=current_user.currency)
    biz_data   = cross_data['business']
    per_data   = cross_data['personal']

    try:
        pdf_bytes = generate_report_pdf(current_user, biz_data, per_data, cross_data, period)
    except Exception:
        current_app.logger.exception('PDF generation failed for user %s', current_user.id)
        flash('Sorry, the PDF report could not be generated. Please try again.', 'danger')
        return redirect(url_for('analytics.report'))

    safe_name = re.sub(r'[^A-Za-z0-9]+', '-', current_user.username).strip('-').lower() or 'report'
    safe_period = re.sub(r'[^A-Za-z0-9-]+', '', period) or 'all'
    return send_file(
        BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'fintrack-report-{safe_name}-{safe_period}.pdf',
    )


@analytics_bp.route('/ml')
@login_required
def ml_insights():
    ml_data = get_ml_summary(current_user.id)
    return render_template('dashboard/ml_insights.html', ml=ml_data)
