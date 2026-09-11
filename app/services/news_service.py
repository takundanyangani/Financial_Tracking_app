"""
news_service.py — Personalised Financial News for FinTrack ZW

Uses NewsAPI.org (free tier: 100 requests/day).
Get your free key at: https://newsapi.org/register

News is personalised by:
  1. User's country  → top financial headlines for their country
  2. User's location → local business news
  3. Business niche  → industry-specific news (if user owns a business)

Results are cached in-memory for 30 minutes to avoid burning the daily limit.
"""

import requests
import time
from flask import current_app

# Simple in-memory cache: { cache_key: (timestamp, data) }
_cache: dict = {}
CACHE_TTL = 30 * 60  # 30 minutes in seconds


def _get_api_key() -> str:
    return current_app.config.get('NEWS_API_KEY', '')


def _cached_fetch(cache_key: str, url: str, params: dict) -> dict | None:
    """Fetches from NewsAPI with in-memory caching."""
    now = time.time()

    if cache_key in _cache:
        ts, data = _cache[cache_key]
        if now - ts < CACHE_TTL:
            return data

    api_key = _get_api_key()
    if not api_key:
        return None

    try:
        params['apiKey'] = api_key
        resp = requests.get(url, params=params, timeout=8)
        if resp.status_code == 200:
            data = resp.json()
            _cache[cache_key] = (now, data)
            return data
    except requests.RequestException:
        pass

    return None


def _clean_articles(articles: list, limit: int = 8) -> list:
    """
    Strips articles to only the fields we need, removes duplicates by title,
    and filters out articles with '[Removed]' content (NewsAPI placeholder).
    """
    seen   = set()
    result = []
    for a in articles:
        title = (a.get('title') or '').strip()
        if not title or title == '[Removed]':
            continue
        if title in seen:
            continue
        seen.add(title)

        image = a.get('urlToImage') or ''
        url = a.get('url') or '#'
        result.append({
            'title':       title,
            'description': (a.get('description') or '')[:200],
            # Only http(s) links are kept, so a "javascript:" URL from the feed can never become a link.
            'url':         url if url.startswith(('https://', 'http://')) else '#',
            'source':      (a.get('source') or {}).get('name') or 'Unknown',
            'published_at':(a.get('publishedAt') or '')[:10],  # Just the date portion
            # HTTPS images only: avoids mixed-content warnings and matches the Content-Security-Policy.
            'image':       image if image.startswith('https://') else '',
        })
        if len(result) >= limit:
            break

    return result


# ── Country code map ──────────────────────────────────────────────────────────
# NewsAPI supports a fixed set of country codes for top headlines.
# Zimbabwe ('zw') is NOT supported by NewsAPI top-headlines, so we fall back to 'za' (South Africa)
# and supplement with keyword search.

COUNTRY_FALLBACKS = {
    'zw': 'za',  # Zimbabwe → South Africa (closest supported)
    'zm': 'za',  # Zambia   → South Africa
    'bw': 'za',  # Botswana → South Africa
    'mw': 'za',  # Malawi   → South Africa
    'mz': 'za',  # Mozambique → South Africa
}

SUPPORTED_COUNTRIES = {
    'ae','ar','at','au','be','bg','br','ca','ch','cn','co','cu','cz','de',
    'eg','fr','gb','gr','hk','hu','id','ie','il','in','it','jp','kr','lt',
    'lv','ma','mx','my','ng','nl','no','nz','ph','pl','pt','ro','rs','ru',
    'sa','se','sg','si','sk','th','tr','tw','ua','us','ve','za',
}


def _resolve_country(code: str) -> str:
    code = (code or 'za').lower()
    if code in SUPPORTED_COUNTRIES:
        return code
    return COUNTRY_FALLBACKS.get(code, 'za')


# ── Public API ────────────────────────────────────────────────────────────────

def get_country_financial_news(country_code: str, nationality: str = '') -> list:
    """
    Top financial/business headlines for the user's country.
    Falls back to keyword search for unsupported countries like Zimbabwe.
    """
    resolved = _resolve_country(country_code)
    cache_key = f'country_{resolved}'

    # Try top-headlines by country
    data = _cached_fetch(
        cache_key,
        'https://newsapi.org/v2/top-headlines',
        {'country': resolved, 'category': 'business', 'pageSize': 15}
    )

    articles = (data or {}).get('articles', [])

    # If original country is not directly supported (e.g. zw), supplement with
    # a keyword search for that country/nationality
    orig = (country_code or '').lower()
    if orig not in SUPPORTED_COUNTRIES and nationality:
        kw_data = _cached_fetch(
            f'kw_{nationality.lower().replace(" ", "_")}',
            'https://newsapi.org/v2/everything',
            {
                'q':        f'{nationality} economy business finance',
                'sortBy':   'publishedAt',
                'language': 'en',
                'pageSize': 10,
            }
        )
        articles += (kw_data or {}).get('articles', [])

    return _clean_articles(articles, limit=8)


def get_location_news(location: str) -> list:
    """
    Local business news for the user's city/region.
    Uses keyword search since NewsAPI doesn't support city-level filtering.
    """
    if not location or not location.strip():
        return []

    loc = location.strip()
    cache_key = f'loc_{loc.lower().replace(" ", "_")}'

    data = _cached_fetch(
        cache_key,
        'https://newsapi.org/v2/everything',
        {
            'q':        f'"{loc}" business economy',
            'sortBy':   'publishedAt',
            'language': 'en',
            'pageSize': 10,
        }
    )
    return _clean_articles((data or {}).get('articles', []), limit=6)


def get_niche_news(niche: str) -> list:
    """
    Industry-specific news for the user's business niche.
    e.g. niche='agriculture' → farming, crops, agribusiness news
    """
    if not niche or not niche.strip():
        return []

    n = niche.strip()
    cache_key = f'niche_{n.lower().replace(" ", "_")}'

    # Map common niches to richer search terms
    niche_terms = {
        'agriculture':  'agriculture farming crops Zimbabwe Africa',
        'retail':       'retail trade consumer Zimbabwe Africa',
        'food':         'food restaurant hospitality Zimbabwe Africa',
        'tech':         'technology startup digital Zimbabwe Africa',
        'transport':    'transport logistics Zimbabwe Africa',
        'construction': 'construction property real estate Zimbabwe Africa',
        'mining':       'mining Zimbabwe Africa minerals',
        'health':       'health medical Zimbabwe Africa',
        'education':    'education schools Zimbabwe Africa',
        'finance':      'banking finance Zimbabwe Africa',
        'manufacturing':'manufacturing industry Zimbabwe Africa',
        'tourism':      'tourism hospitality Zimbabwe Africa',
    }
    query = niche_terms.get(n.lower(), f'{n} business Zimbabwe Africa')

    data = _cached_fetch(
        cache_key,
        'https://newsapi.org/v2/everything',
        {
            'q':        query,
            'sortBy':   'publishedAt',
            'language': 'en',
            'pageSize': 10,
        }
    )
    return _clean_articles((data or {}).get('articles', []), limit=6)


def get_all_news(user) -> dict:
    """
    Master function — returns all news sections for a given user.
    Each section is a list of article dicts (may be empty if API key missing or no results).

    Returns:
        {
          country:  [...],   # top business news for user's country
          location: [...],   # local news for user's city/region
          niche:    [...],   # industry news (only if user has a business niche)
          has_api_key: bool, # False → show "configure API key" message in template
        }
    """
    has_key = bool(_get_api_key())

    if not has_key:
        return {
            'country':    [],
            'location':   [],
            'niche':      [],
            'has_api_key': False,
        }

    country_news  = get_country_financial_news(
        getattr(user, 'country_code', 'zw'),
        getattr(user, 'nationality', 'Zimbabwe')
    )
    location_news = get_location_news(getattr(user, 'location', ''))
    niche_news    = get_niche_news(getattr(user, 'business_niche', '')) \
                    if getattr(user, 'mode', 'personal') in ('business', 'both') else []

    return {
        'country':     country_news,
        'location':    location_news,
        'niche':       niche_news,
        'has_api_key': True,
    }
