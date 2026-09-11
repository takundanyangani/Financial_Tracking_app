"""robots.txt, sitemap.xml, llms.txt and favicon.ico — files crawlers and browsers ask for by name."""
from xml.sax.saxutils import escape as xml_escape

from flask import Blueprint, Response, current_app, render_template, send_from_directory, url_for
from app.security import PRIVATE_PREFIXES
from app.seo import absolute_url

crawlers_bp = Blueprint('crawlers', __name__)

SITEMAP_ENDPOINTS = ('public.index', 'auth.register', 'auth.login', 'help.index')


@crawlers_bp.route('/robots.txt')
def robots_txt():
    lines = ['User-agent: *', 'Allow: /']
    lines += [f'Disallow: {prefix}' for prefix in PRIVATE_PREFIXES]
    lines += ['', f"Sitemap: {absolute_url(url_for('crawlers.sitemap_xml'))}", '']
    return Response('\n'.join(lines), mimetype='text/plain')


@crawlers_bp.route('/sitemap.xml')
def sitemap_xml():
    urls = ''.join(
        f'  <url><loc>{xml_escape(absolute_url(url_for(endpoint)))}</loc></url>\n'
        for endpoint in SITEMAP_ENDPOINTS
    )
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           f'{urls}</urlset>\n')
    return Response(xml, mimetype='application/xml')


@crawlers_bp.route('/llms.txt')
def llms_txt():
    return Response(render_template('llms.txt', urls={
        'home': absolute_url(url_for('public.index')),
        'register': absolute_url(url_for('auth.register')),
        'login': absolute_url(url_for('auth.login')),
        'help': absolute_url(url_for('help.index')),
    }), mimetype='text/plain')


@crawlers_bp.route('/favicon.ico')
def favicon():
    return send_from_directory(current_app.static_folder, 'favicon.ico', mimetype='image/vnd.microsoft.icon')
