import mimetypes
import os
import secrets

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix
from app.config import config

# Windows can map .js/.css to the wrong MIME type via the registry, which breaks them under "nosniff".
for _mime, _ext in (('text/javascript', '.js'), ('text/css', '.css'), ('image/svg+xml', '.svg'),
                    ('application/manifest+json', '.webmanifest')):
    mimetypes.add_type(_mime, _ext)

db           = SQLAlchemy()
login_manager= LoginManager()
migrate      = Migrate()
csrf         = CSRFProtect()


def create_app(config_name=None):
    """Build the app. The config comes from FLASK_CONFIG (development | production | testing), default production."""
    config_name = config_name or os.environ.get('FLASK_CONFIG', 'production')
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    if not app.config['SECRET_KEY']:
        if not app.debug:
            raise RuntimeError(
                'SECRET_KEY is not set. Copy .env.example to .env and set SECRET_KEY to a long random value, '
                'for example the output of: python -c "import secrets; print(secrets.token_hex(32))"'
            )
        app.config['SECRET_KEY'] = secrets.token_hex(32)
        app.logger.warning('SECRET_KEY is not set; using a temporary key, so everyone is logged out on restart.')

    if app.config['TRUST_PROXY']:
        # Behind Render/Railway/Nginx: trust X-Forwarded-* so HTTPS and visitor IPs are detected correctly.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    login_manager.login_view       = 'auth.login'
    login_manager.login_message    = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    # Register all blueprints
    from app.routes.public    import public_bp
    from app.routes.crawlers  import crawlers_bp
    from app.routes.auth      import auth_bp
    from app.routes.business  import business_bp
    from app.routes.personal  import personal_bp
    from app.routes.analytics import analytics_bp
    from app.routes.goals     import goals_bp
    from app.routes.news      import news_bp
    from app.routes.help      import help_bp
    from app.routes.errors    import register_error_handlers

    for blueprint in (public_bp, crawlers_bp, auth_bp, business_bp, personal_bp,
                      analytics_bp, goals_bp, news_bp, help_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    from app.security import register_security
    from app.seo import register_seo_context
    register_security(app)
    register_seo_context(app)

    with app.app_context():
        from app import models  # noqa: F401 — every table must be known before create_all()
        db.create_all()

    return app
