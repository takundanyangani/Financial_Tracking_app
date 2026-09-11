"""
seo.py — values every template needs for search engines and social sharing:
canonical URLs, the share image, breadcrumbs and JSON-LD structured data.

Set SITE_URL (e.g. https://fintrack.example.com) in production so every absolute
URL uses your custom domain instead of whatever host the request came in on.
"""
from datetime import datetime, timezone

from flask import current_app, request, url_for

SITE_NAME = 'FinTrack ZW'
SITE_DESCRIPTION = ("Free financial tracking for Zimbabwe's informal businesses and households: record sales, "
                    "expenses, income and savings, then get automatic insights and a financial health score.")
AUTHOR_NAME = 'Takunda Nyangani'
AUTHOR_URL = 'https://github.com/takundanyangani'
REPO_URL = 'https://github.com/takundanyangani/Financial_Tracking_app'


def site_origin():
    return current_app.config['SITE_URL'] or request.host_url.rstrip('/')


def absolute_url(path):
    return site_origin() + path


def canonical_url():
    return site_origin() + request.script_root + request.path


def breadcrumb_jsonld(crumbs):
    """crumbs is a list of (name, path) pairs; the last one (the current page) may have path None."""
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': position, 'name': name,
             'item': absolute_url(path) if path else canonical_url()}
            for position, (name, path) in enumerate(crumbs, start=1)
        ],
    }


def home_structured_data():
    home = absolute_url(url_for('public.index'))
    return {
        '@context': 'https://schema.org',
        '@graph': [
            {
                '@type': 'WebSite',
                '@id': f'{home}#website',
                'url': home,
                'name': SITE_NAME,
                'description': SITE_DESCRIPTION,
                'inLanguage': 'en',
                'publisher': {'@id': f'{home}#author'},
            },
            {
                '@type': 'WebApplication',
                '@id': f'{home}#app',
                'name': SITE_NAME,
                'url': home,
                'description': SITE_DESCRIPTION,
                'applicationCategory': 'FinanceApplication',
                'operatingSystem': 'Any',
                'browserRequirements': 'Requires a modern web browser',
                'image': absolute_url(url_for('static', filename='og-image.png')),
                'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
                'featureList': [
                    'Business sales and expense tracking',
                    'Personal income and spending tracking',
                    'Cross-analysis of business profit and personal spending',
                    'Financial health score and automatic insights',
                    'Goals, forecasts and PDF reports',
                ],
                'author': {'@id': f'{home}#author'},
            },
            {'@type': 'Person', '@id': f'{home}#author', 'name': AUTHOR_NAME, 'url': AUTHOR_URL},
        ],
    }


def register_seo_context(app):
    app.add_template_global(breadcrumb_jsonld)

    @app.context_processor
    def inject_seo_values():
        return {
            'site_name': SITE_NAME,
            'canonical_url': canonical_url(),
            'og_image_url': absolute_url(url_for('static', filename='og-image.png')),
            'author_name': AUTHOR_NAME,
            'author_url': AUTHOR_URL,
            'repo_url': REPO_URL,
            'current_year': datetime.now(timezone.utc).year,
        }
