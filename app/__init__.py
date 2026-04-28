from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from app.config import config

db           = SQLAlchemy()
login_manager= LoginManager()
migrate      = Migrate()


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    login_manager.login_view       = 'auth.login'
    login_manager.login_message    = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    # Register all blueprints
    from app.routes.auth     import auth_bp
    from app.routes.business import business_bp
    from app.routes.personal import personal_bp
    from app.routes.analytics import analytics_bp
    from app.routes.goals    import goals_bp
    from app.routes.news     import news_bp
    from app.routes.help     import help_bp
    from app.routes.errors   import register_error_handlers

    app.register_blueprint(auth_bp)
    app.register_blueprint(business_bp)
    app.register_blueprint(personal_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(news_bp)
    app.register_blueprint(help_bp)
    register_error_handlers(app)

    # Root redirect
    from flask import redirect, url_for
    @app.route('/')
    def index():
        return redirect(url_for('analytics.dashboard'))

    return app
