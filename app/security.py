"""
security.py — request-level protections for FinTrack ZW.

- safe_next_url(): only allow post-login redirects to paths on this site
- is_rate_limited() / record_failed_attempt(): slow down password guessing
- csp_nonce(): per-request nonce so the few inline <script> blocks can run under a strict CSP
- register_security(): adds security headers to every response
"""
import secrets
import time
from collections import defaultdict, deque
from urllib.parse import urlsplit

from flask import g, request

# Failed login attempts allowed per IP address inside the window.
LOGIN_ATTEMPTS = 10
LOGIN_WINDOW_SECONDS = 15 * 60

# Pages that belong to a signed-in user; kept out of search engines.
PRIVATE_PREFIXES = ('/analytics', '/business', '/personal', '/goals', '/news', '/settings', '/logout')

_failed_attempts = defaultdict(deque)


def safe_next_url(target):
    """Return target only if it is a path on this site (blocks open-redirect phishing links)."""
    if not target or not target.startswith('/') or target.startswith('//') or '\\' in target:
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def _attempt_key(bucket):
    return bucket, request.remote_addr or 'unknown'


def is_rate_limited(bucket, limit, window_seconds):
    attempts = _failed_attempts[_attempt_key(bucket)]
    cutoff = time.monotonic() - window_seconds
    while attempts and attempts[0] < cutoff:
        attempts.popleft()
    return len(attempts) >= limit


def record_failed_attempt(bucket):
    _failed_attempts[_attempt_key(bucket)].append(time.monotonic())


def reset_rate_limits():
    _failed_attempts.clear()


def csp_nonce():
    if 'csp_nonce' not in g:
        g.csp_nonce = secrets.token_urlsafe(16)
    return g.csp_nonce


def _content_security_policy(nonce):
    return '; '.join((
        "default-src 'self'",
        f"script-src 'self' 'nonce-{nonce}' https://cdn.jsdelivr.net",
        # Templates still use style="" attributes, which CSP can't allow by nonce.
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
        "font-src 'self' https://fonts.gstatic.com",
        "img-src 'self' data: https:",  # news thumbnails come from many HTTPS hosts
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ))


def register_security(app):
    app.add_template_global(csp_nonce)

    @app.after_request
    def add_security_headers(response):
        headers = response.headers
        headers.setdefault('X-Content-Type-Options', 'nosniff')
        headers.setdefault('X-Frame-Options', 'DENY')
        headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        headers.setdefault('Content-Security-Policy', _content_security_policy(csp_nonce()))
        if request.path.startswith(PRIVATE_PREFIXES):
            headers.setdefault('X-Robots-Tag', 'noindex, nofollow')
            if response.mimetype == 'text/html':
                headers.setdefault('Cache-Control', 'private, no-store')
        if app.config['SESSION_COOKIE_SECURE']:
            headers.setdefault('Strict-Transport-Security', 'max-age=31536000')
        return response
