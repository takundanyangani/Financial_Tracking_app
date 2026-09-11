"""
pdf_service.py — PDF Report Generator for FinTrack ZW

Uses reportlab (pure Python, no external binaries needed).
Generates a professionally formatted financial report that the user can download.

Install: pip install reportlab
"""

from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    )
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False


# Brand colours matching the FinTrack ZW design system
GOLD    = colors.HexColor('#f0b429')
GREEN   = colors.HexColor('#10b981')
RED     = colors.HexColor('#ef4444')
DARK    = colors.HexColor('#111827')
LIGHT   = colors.HexColor('#f9fafb')
GREY    = colors.HexColor('#6b7280')


def generate_report_pdf(user, biz_data: dict, per_data: dict, cross_data: dict, period: str = 'all') -> bytes:
    """
    Builds a complete PDF financial report and returns it as bytes.

    Parameters
    ----------
    user       : User model instance
    biz_data   : result of get_business_summary()
    per_data   : result of get_personal_summary()
    cross_data : result of get_cross_analysis()
    period     : the date period string (for display)

    Returns
    -------
    bytes  — the raw PDF content, ready to send via Flask's send_file()
    """
    if not PDF_AVAILABLE:
        raise RuntimeError('reportlab is not installed. Run: pip install reportlab')

    buffer = BytesIO()
    doc    = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm,   bottomMargin=2*cm,
        title=f'FinTrack ZW Report — {user.username}',
    )

    styles  = getSampleStyleSheet()
    story   = []

    # ── Custom styles ──────────────────────────────────────────────────────
    title_style = ParagraphStyle(
        'FTTitle',
        parent=styles['Heading1'],
        textColor=GOLD,
        fontSize=22,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        'FTSubtitle',
        parent=styles['Normal'],
        textColor=GREY,
        fontSize=10,
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        'FTSection',
        parent=styles['Heading2'],
        textColor=DARK,
        fontSize=13,
        spaceBefore=14,
        spaceAfter=6,
        borderPad=4,
    )
    body_style = ParagraphStyle(
        'FTBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
    )
    insight_style = ParagraphStyle(
        'FTInsight',
        parent=styles['Normal'],
        fontSize=9,
        leading=13,
        leftIndent=12,
    )

    currency = user.currency

    def money(v):
        return f'{currency} {v:,.2f}'

    period_label = {
        'all': 'All Time', 'week': 'Last 7 Days',
        'month': 'This Month', 'quarter': 'Last 90 Days', 'year': 'This Year',
    }.get(period, period)

    # ── Header ─────────────────────────────────────────────────────────────
    story.append(Paragraph('FinTrack ZW', title_style))
    # Paragraph text is markup, so user-supplied values must be escaped (a "<" in a name would break the PDF).
    story.append(Paragraph(
        f'Financial Report for <b>{escape(user.username)}</b> &nbsp;|&nbsp; Period: {escape(period_label)} &nbsp;|&nbsp; Generated: {datetime.now().strftime("%d %b %Y %H:%M")}',
        subtitle_style
    ))
    story.append(HRFlowable(width='100%', thickness=1, color=GOLD))
    story.append(Spacer(1, 0.4*cm))

    # ── Health Score ───────────────────────────────────────────────────────
    score = cross_data['health_score']
    label = cross_data['health_label']
    score_color = GREEN if score >= 60 else (GOLD if score >= 40 else RED)

    story.append(Paragraph('Financial Health Score', section_style))
    score_table = Table(
        [[f'{score} / 100', label]],
        colWidths=[5*cm, 10*cm]
    )
    score_table.setStyle(TableStyle([
        ('TEXTCOLOR',  (0,0), (0,0), score_color),
        ('FONTSIZE',   (0,0), (0,0), 28),
        ('FONTNAME',   (0,0), (0,0), 'Helvetica-Bold'),
        ('TEXTCOLOR',  (1,0), (1,0), GREY),
        ('FONTSIZE',   (1,0), (1,0), 14),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 0.3*cm))

    # ── Business Summary ───────────────────────────────────────────────────
    if user.mode in ('business', 'both'):
        story.append(Paragraph('Business Summary', section_style))
        biz_rows = [
            ['Metric', 'Amount'],
            ['Total Sales',    money(biz_data['total_sales'])],
            ['Total Expenses', money(biz_data['total_expenses'])],
            ['Net Profit',     money(biz_data['profit'])],
            ['Records',        str(biz_data['record_count'])],
        ]
        biz_table = Table(biz_rows, colWidths=[8*cm, 7*cm])
        biz_table.setStyle(_stat_table_style(GREEN))
        story.append(biz_table)

        # Expense breakdown
        if biz_data['expense_cats']:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph('Expense Breakdown by Category', section_style))
            cat_rows  = [['Category', 'Amount', '% of Expenses']]
            total_exp = biz_data['total_expenses'] or 1
            for cat, amt in sorted(biz_data['expense_cats'].items(), key=lambda x: x[1], reverse=True):
                cat_rows.append([cat, money(amt), f'{amt/total_exp*100:.1f}%'])
            cat_table = Table(cat_rows, colWidths=[8*cm, 4*cm, 4*cm])
            cat_table.setStyle(_stat_table_style(GOLD))
            story.append(cat_table)

    # ── Personal Summary ───────────────────────────────────────────────────
    if user.mode in ('personal', 'both'):
        story.append(Paragraph('Personal Finance Summary', section_style))
        per_rows = [
            ['Metric', 'Amount'],
            ['Total Income',    money(per_data['total_income'])],
            ['Total Spending',  money(per_data['total_spending'])],
            ['Net Savings',     money(per_data['savings'])],
            ['Savings Rate',    f'{per_data["savings_rate"]:.1f}%'],
            ['Records',         str(per_data['record_count'])],
        ]
        per_table = Table(per_rows, colWidths=[8*cm, 7*cm])
        per_table.setStyle(_stat_table_style(GREEN))
        story.append(per_table)

        if per_data['categories']:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph('Spending by Category', section_style))
            sp_rows  = [['Category', 'Amount', '% of Spending']]
            total_sp = per_data['total_spending'] or 1
            for cat, amt in sorted(per_data['categories'].items(), key=lambda x: x[1], reverse=True):
                sp_rows.append([cat, money(amt), f'{amt/total_sp*100:.1f}%'])
            sp_table = Table(sp_rows, colWidths=[8*cm, 4*cm, 4*cm])
            sp_table.setStyle(_stat_table_style(GOLD))
            story.append(sp_table)

    # ── Insights ───────────────────────────────────────────────────────────
    if cross_data['insights']:
        story.append(Paragraph('Financial Insights', section_style))
        # The emoji icons are left out: the built-in PDF fonts can't draw them and show empty boxes instead.
        for ins in cross_data['insights']:
            story.append(Paragraph(f'•&nbsp; {escape(ins["text"])}', insight_style))
            story.append(Spacer(1, 0.15*cm))

    # ── Footer ─────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width='100%', thickness=0.5, color=GREY))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        'Generated by FinTrack ZW — Data-Driven Financial Tracking for Zimbabwe',
        ParagraphStyle('footer', parent=styles['Normal'], textColor=GREY, fontSize=8, alignment=TA_CENTER)
    ))

    doc.build(story)
    return buffer.getvalue()


def _stat_table_style(accent_color):
    return TableStyle([
        # Header row
        ('BACKGROUND',  (0,0), (-1,0), accent_color),
        ('TEXTCOLOR',   (0,0), (-1,0), colors.white),
        ('FONTNAME',    (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',    (0,0), (-1,0), 10),
        # Body rows
        ('FONTSIZE',    (0,1), (-1,-1), 9),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [LIGHT, colors.white]),
        ('GRID',        (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
        ('TOPPADDING',  (0,0), (-1,-1), 5),
        ('BOTTOMPADDING',(0,0),(-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
    ])
