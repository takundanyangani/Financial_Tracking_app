from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.services.news_service import get_all_news

news_bp = Blueprint('news', __name__, url_prefix='/news')


@news_bp.route('/')
@login_required
def index():
    news = get_all_news(current_user)
    return render_template('dashboard/news.html', news=news)
