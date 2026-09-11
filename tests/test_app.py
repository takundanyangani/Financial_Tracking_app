import html
import json
import re
from datetime import date, timedelta

from app import db
from app.models.business import BusinessRecord
from app.models.goal import Goal
from app.models.personal import PersonalRecord
from app.models.user import User
from app.security import LOGIN_ATTEMPTS
from app.services.news_service import _clean_articles

PASSWORD = 'correct-horse-battery'
DASHBOARD = '/analytics/dashboard'


# ─── Helpers ─────────────────────────────────────────────────────────────────

def register(client, username='tendai', email='tendai@example.com', password=PASSWORD, **extra):
    data = {'username': username, 'email': email, 'password': password, 'mode': 'both', 'currency': 'USD'}
    data.update(extra)
    return client.post('/register', data=data)


def login(client, identifier, password=PASSWORD, **extra):
    return client.post('/login', data={'identifier': identifier, 'password': password, **extra})


def text(response):
    return html.unescape(response.get_data(as_text=True))


def user_id(app, email='tendai@example.com'):
    with app.app_context():
        return User.query.filter_by(email=email).one().id


def add_records(app, records, email='tendai@example.com'):
    """records: (model, record_type, category, amount, date) tuples. Returns the new ids."""
    owner = user_id(app, email)
    with app.app_context():
        rows = [model(user_id=owner, record_type=kind, category=category, amount=amount, date=when)
                for model, kind, category, amount, when in records]
        db.session.add_all(rows)
        db.session.commit()
        return [row.id for row in rows]


def count(app, model):
    with app.app_context():
        return db.session.query(model).count()


def json_ld(body):
    return [json.loads(block) for block in
            re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)]


def months_ago(n):
    today = date.today().replace(day=15)
    month, year = today.month - n, today.year
    while month <= 0:
        month, year = month + 12, year - 1
    return today.replace(year=year, month=month)


# ─── Public pages, SEO and crawler files ─────────────────────────────────────

def test_public_pages_have_seo_basics(client):
    titles = set()
    for path in ('/', '/login', '/register', '/help/'):
        response = client.get(path)
        body = response.get_data(as_text=True)
        assert response.status_code == 200, path
        assert f'<link rel="canonical" href="http://localhost{path}">' in body, path
        assert '<meta name="robots" content="index, follow">' in body, path
        assert '<meta name="description" content="' in body, path
        assert '<meta property="og:image" content="http://localhost/static/og-image.png">' in body, path
        assert body.count('<h1') == 1, path
        title = re.search(r'<title>(.*?)</title>', body, re.S).group(1)
        assert 'Vite' not in title and 'React' not in title
        titles.add(title)
    assert len(titles) == 4


def test_structured_data(client):
    home_types = {node['@type'] for block in json_ld(client.get('/').get_data(as_text=True))
                  for node in block.get('@graph', [block])}
    assert {'WebSite', 'WebApplication', 'Person'} <= home_types

    crumbs = [b for b in json_ld(client.get('/login').get_data(as_text=True)) if b['@type'] == 'BreadcrumbList']
    assert [item['name'] for item in crumbs[0]['itemListElement']] == ['Home', 'Sign in']


def test_crawler_files_and_static_assets(client):
    robots = client.get('/robots.txt').get_data(as_text=True)
    assert 'Disallow: /business' in robots and 'Sitemap: http://localhost/sitemap.xml' in robots
    sitemap = client.get('/sitemap.xml')
    assert sitemap.mimetype == 'application/xml' and sitemap.get_data(as_text=True).count('<url>') == 4
    assert client.get('/llms.txt').get_data(as_text=True).startswith('# FinTrack ZW')
    for path in ('/favicon.ico', '/static/favicon.svg', '/static/apple-touch-icon.png', '/static/og-image.png',
                 '/static/site.webmanifest', '/static/css/app.css', '/static/css/public.css', '/static/js/app.js'):
        assert client.get(path).status_code == 200, path
    assert client.get('/static/js/app.js').mimetype == 'text/javascript'


def test_site_url_setting_is_used(app, client):
    app.config['SITE_URL'] = 'https://fintrack.example.com'
    assert '<link rel="canonical" href="https://fintrack.example.com/register">' in client.get('/register').get_data(as_text=True)
    assert '<loc>https://fintrack.example.com/help/</loc>' in client.get('/sitemap.xml').get_data(as_text=True)


def test_custom_404_page(client):
    response = client.get('/no-such-page')
    body = response.get_data(as_text=True)
    assert response.status_code == 404
    assert 'Page not found' in body
    assert 'content="noindex, nofollow"' in body
    assert 'rel="canonical"' not in body


def test_help_uses_public_layout_for_visitors_and_app_layout_for_users(client):
    assert 'class="public-shell"' in client.get('/help/').get_data(as_text=True)
    register(client)
    assert 'class="app-shell"' in client.get('/help/').get_data(as_text=True)


def test_security_headers_and_script_nonces(client):
    register(client)
    response = client.get(DASHBOARD)
    csp = response.headers['Content-Security-Policy']
    nonce = re.search(r"'nonce-([^']+)'", csp).group(1)
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert response.headers['X-Robots-Tag'] == 'noindex, nofollow'
    body = response.get_data(as_text=True)
    inline_scripts = re.findall(r'<script(?![^>]*\bsrc=)([^>]*)>', body)
    for attrs in inline_scripts:
        assert 'application/ld+json' in attrs or f'nonce="{nonce}"' in attrs
    assert ' onclick=' not in body and ' onchange=' not in body and ' onsubmit=' not in body


# ─── Accounts ────────────────────────────────────────────────────────────────

def test_register_validation(client):
    assert 'at least 8 characters' in text(register(client, password='short'))
    assert 'valid email' in text(register(client, email='not-an-email'))
    assert 'from the options' in text(register(client, mode='everything'))
    assert register(client).status_code == 302
    client.post('/logout')
    assert 'already taken' in text(register(client, email='other@example.com'))
    assert 'already registered' in text(register(client, username='someone-else'))


def test_login_works_with_username_or_email(client):
    assert 'name="identifier"' in client.get('/login').get_data(as_text=True)
    register(client)
    client.post('/logout')
    assert login(client, 'tendai').headers['Location'] == DASHBOARD
    client.post('/logout')
    assert login(client, 'TENDAI@example.com').headers['Location'] == DASHBOARD
    client.post('/logout')
    assert 'Invalid username/email or password' in text(login(client, 'tendai', 'wrong-password'))


def test_login_blocks_open_redirects(client):
    register(client)
    client.post('/logout')
    for target in ('https://evil.example', '//evil.example', '/\\evil.example'):
        assert login(client, 'tendai', next=target).headers['Location'] == DASHBOARD
        client.post('/logout')
    assert login(client, 'tendai', next='/goals/').headers['Location'] == '/goals/'


def test_login_is_rate_limited(client):
    register(client)
    client.post('/logout')
    for _ in range(LOGIN_ATTEMPTS):
        assert login(client, 'tendai', 'wrong-password').status_code == 200
    assert login(client, 'tendai').status_code == 429


def test_logout_requires_post(client):
    register(client)
    assert client.get('/logout').status_code == 405
    assert client.post('/logout').status_code == 302
    assert client.get(DASHBOARD).status_code == 302


def test_private_pages_require_login(client):
    for path in (DASHBOARD, '/analytics/report', '/analytics/ml', '/business/', '/personal/',
                 '/goals/', '/news/', '/settings'):
        response = client.get(path)
        assert response.status_code == 302, path
        assert response.headers['Location'].startswith('/login'), path


def test_csrf_protection(app, client):
    app.config['WTF_CSRF_ENABLED'] = True
    try:
        rejected = client.post('/login', data={'identifier': 'x', 'password': 'y'})
        assert rejected.status_code == 400 and 'Your form expired' in text(rejected)

        token = re.search(r'name="csrf_token" value="([^"]+)"', client.get('/register').get_data(as_text=True)).group(1)
        assert register(client, csrf_token=token).status_code == 302

        meta_token = re.search(r'<meta name="csrf-token" content="([^"]+)"', client.get(DASHBOARD).get_data(as_text=True)).group(1)
        saved = client.post('/settings/theme', data={'theme': 'light'}, headers={'X-CSRFToken': meta_token})
        assert saved.status_code == 200
    finally:
        app.config['WTF_CSRF_ENABLED'] = False


# ─── Records, goals and settings ─────────────────────────────────────────────

def test_other_users_cannot_touch_your_records(app, client, other_client):
    register(client)
    (record_id,) = add_records(app, [(BusinessRecord, 'sale', 'Product Sales', 50.0, date.today())])
    register(other_client, username='rudo', email='rudo@example.com')
    assert other_client.get(f'/business/edit/{record_id}').status_code == 404
    assert other_client.post(f'/business/delete/{record_id}').status_code == 404
    assert count(app, BusinessRecord) == 1


def test_record_form_rejects_unknown_types_and_categories(app, client):
    register(client)
    client.post('/business/add', data={'record_type': 'banana', 'category': 'Product Sales', 'amount': '10'})
    client.post('/business/add', data={'record_type': 'sale', 'category': 'Hacking', 'amount': '10'})
    client.post('/personal/add', data={'record_type': 'sale', 'category': 'Salary', 'amount': '10'})
    assert count(app, BusinessRecord) == 0 and count(app, PersonalRecord) == 0


def test_add_and_edit_records(app, client):
    register(client)
    response = client.post('/business/add', data={'record_type': 'sale', 'category': 'Product Sales',
                                                  'amount': '12.50', 'date': date.today().isoformat()})
    assert response.status_code == 302
    for bad in ('0', '-5', 'nan', 'inf', '12.345', 'abc'):
        client.post('/personal/add', data={'record_type': 'income', 'category': 'Salary', 'amount': bad})
    assert count(app, PersonalRecord) == 0
    with app.app_context():
        assert db.session.query(BusinessRecord).one().amount == 12.5

    # A category that has since been removed from the list can be kept when editing.
    (legacy_id,) = add_records(app, [(PersonalRecord, 'expense', 'Old Category', 5.0, date.today())])
    client.post(f'/personal/edit/{legacy_id}', data={'record_type': 'expense', 'category': 'Old Category',
                                                     'amount': '20', 'date': date.today().isoformat()})
    with app.app_context():
        assert db.session.get(PersonalRecord, legacy_id).amount == 20.0


def test_goal_form_validation(app, client):
    register(client)
    client.post('/goals/add', data={'title': 'Win big', 'category': 'lottery', 'target_amount': '100'})
    client.post('/goals/add', data={'title': '   ', 'category': 'savings', 'target_amount': '100'})
    assert count(app, Goal) == 0


def test_settings_only_accept_listed_options(app, client):
    register(client)
    form = {'action': 'profile', 'mode': 'both', 'currency': 'USD', 'country_code': 'zw', 'business_niche': ''}
    assert 'choose each setting' in text(client.post('/settings', data={**form, 'theme': 'neon'}, follow_redirects=True))
    client.post('/settings', data={**form, 'theme': 'light', 'location': '  Gweru,   Midlands '})
    with app.app_context():
        user = db.session.get(User, user_id(app))
        assert user.theme == 'light' and user.location == 'Gweru, Midlands'


def test_theme_toggle_endpoint(app, client):
    register(client)
    assert client.post('/settings/theme', data={'theme': 'dark'}).get_json() == {'ok': True, 'theme': 'dark'}
    assert client.post('/settings/theme', data={'theme': 'neon'}).status_code == 400


# ─── Dashboards, charts, reports ─────────────────────────────────────────────

def test_every_page_renders_with_data(app, client):
    register(client)
    records = []
    for n in range(4):
        when = months_ago(n)
        records += [(BusinessRecord, 'sale', 'Product Sales', 800 + n * 50, when),
                    (BusinessRecord, 'expense', 'Rent', 300, when),
                    (PersonalRecord, 'income', 'Salary', 600, when),
                    (PersonalRecord, 'expense', 'Food & Groceries', 250 + n * 10, when)]
    add_records(app, records)
    for path in (DASHBOARD, '/analytics/report', '/analytics/ml', '/business/', '/personal/',
                 '/goals/', '/news/', '/settings', '/help/'):
        response = client.get(path)
        assert response.status_code == 200, path
        assert text(response).count('<h1') == 1, path
    body = client.get('/business/').get_data(as_text=True)
    assert 'chart.umd.js' in body and 'integrity="sha256-' in body
    assert 'id="revForecastChart"' in client.get('/analytics/ml').get_data(as_text=True)


def test_chart_library_only_loads_when_a_chart_is_shown(client):
    register(client)
    assert 'chart.umd.js' not in client.get('/business/').get_data(as_text=True)
    assert 'chart.umd.js' not in client.get('/goals/').get_data(as_text=True)
    assert 'chart.umd.js' in client.get(DASHBOARD).get_data(as_text=True)


def test_insights_use_the_users_currency(app, client):
    register(client, currency='ZAR')
    add_records(app, [(BusinessRecord, 'sale', 'Product Sales', 100.0, date.today()),
                      (PersonalRecord, 'expense', 'Rent / Housing', 500.0, date.today())])
    body = text(client.get(DASHBOARD))
    assert 'Your personal spending (ZAR 500.00) exceeds your business profit (ZAR 100.00)' in body


def test_pdf_export(app, client):
    register(client, username='Tendai <b>Moyo</b>')
    add_records(app, [(BusinessRecord, 'expense', 'Rent', 80.0, date.today() - timedelta(days=1))])
    response = client.get('/analytics/report/export-pdf')
    assert response.status_code == 200
    assert response.mimetype == 'application/pdf' and response.data.startswith(b'%PDF')
    assert 'fintrack-report-tendai-b-moyo-b-all.pdf' in response.headers['Content-Disposition']


def test_news_articles_are_sanitised():
    cleaned = _clean_articles([{'title': 'Budget update', 'url': 'javascript:alert(1)',
                                'urlToImage': 'http://example.com/photo.jpg', 'source': None, 'publishedAt': None}])
    assert cleaned == [{'title': 'Budget update', 'description': '', 'url': '#', 'source': 'Unknown',
                        'published_at': '', 'image': ''}]
